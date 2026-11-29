#!/usr/bin/env python3
"""Ferramentas de medicao. Toda decisao de corte, cor e brilho deve sair daqui,
nao de impressao visual — foi medindo que apareceram os problemas reais do job
(HDR mal convertido, brilho pulsando entre cenas, export em 8K).

Uso:
  measure.py color   <arquivo...>          # espaco de cor, HDR, rotacao, fps
  measure.py light   <arquivo...>          # luma media/mediana e saturacao
  measure.py band    <arquivo> [y] [alt]   # luma media de uma faixa horizontal
  measure.py silence <audio> [db] [dur]    # fronteiras de fala
  measure.py black   <arquivo>             # trechos inuteis (celular no bolso)
  measure.py flicker <arquivo>             # pulso de brilho quadro a quadro
  measure.py export  <arquivo>             # specs do arquivo exportado
"""
import json, subprocess, sys

def _probe(path, entries):
    return json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
         entries, '-of', 'json', path]))


def display_size(path):
    """Dimensao de EXIBICAO. O stream vem deitado quando ha rotacao nos metadados,
    e o editor usa a dimensao girada — usar a do stream desalinha todo o recorte."""
    s = _probe(path, 'stream=width,height:stream_side_data=rotation')['streams'][0]
    r = next((int(sd['rotation']) for sd in s.get('side_data_list', [])
              if 'rotation' in sd), 0)
    w, h = int(s['width']), int(s['height'])
    return (h, w, r) if abs(r) % 180 == 90 else (w, h, r)


def cmd_color(paths):
    print('%-28s %-11s %-9s %-14s %-9s %s' % (
        'arquivo', 'exibicao', 'rotacao', 'transferencia', 'primarias', 'aviso'))
    for p in paths:
        s = _probe(p, 'stream=width,height,pix_fmt,color_transfer,color_primaries,'
                      'avg_frame_rate:stream_side_data=rotation')['streams'][0]
        w, h, r = display_size(p)
        trc = s.get('color_transfer'); prim = s.get('color_primaries')
        hdr = trc in ('arib-std-b67', 'smpte2084') or prim == 'bt2020'
        print('%-28s %-11s %-9s %-14s %-9s %s' % (
            p.split('/')[-1][:28], f'{w}x{h}', f'{r}', trc, prim,
            'HDR — converter antes de editar' if hdr else ''))


def _rgb_frames(path, n=None, fps=3, w=54, h=96):
    import numpy as np
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={w}:{h}']
    if n:
        cmd += ['-frames:v', str(n)]
    raw = subprocess.run(cmd + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    k = len(raw) // (w * h * 3)
    if not k:
        return None
    return np.frombuffer(raw[:k * w * h * 3], 'u1').reshape(k, h, w, 3).astype(float)


def cmd_light(paths):
    import numpy as np
    print('%-24s %6s %6s %6s  %s' % ('arquivo', 'media', 'mediana', 'satur', 'aviso'))
    meds = []
    for p in paths:
        a = _rgb_frames(p)
        if a is None:
            print(p, 'sem quadros'); continue
        l = a.mean(3); mx = a.max(3); mn = a.min(3)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean()
        meds.append(l.mean())
        # saturacao baixa pode ser HDR mal convertido OU um assunto legitimamente
        # sem cor (azulejo branco, teto). Confirme com `measure.py color` antes de agir.
        aviso = 'satur baixa — checar `color`' if sat < 0.18 else ''
        print('%-24s %6.1f %6.1f %6.3f  %s' % (
            p.split('/')[-1][:24], l.mean(), np.median(l), sat, aviso))
    if len(meds) > 1:
        amp = max(meds) - min(meds)
        print('\namplitude entre arquivos: %.1f  %s' % (
            amp, '— acima de ~40 o video pulsa nos cortes' if amp > 40 else '(ok)'))


def cmd_band(path, y=1700, alt=200):
    """Luma de uma faixa horizontal. Use antes de decidir a cor de um texto ou logo:
    branco so se le sobre fundo abaixo de ~150."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf',
                          f'crop=iw:{alt}:0:{y},fps=2,scale=48:9,format=gray',
                          '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, 'u1').astype(float)
    m = a.mean()
    print('faixa y=%d alt=%d  luma media %.1f  max %.1f' % (y, alt, m, a.max()))
    print('  -> texto branco %s | texto navy %s' % (
        'NAO se le' if m > 150 else 'se le', 'se le' if m > 150 else 'NAO se le'))


def cmd_silence(path, db=-45, dur=0.15):
    """Fronteiras de fala. Cortar por aqui, nunca pelas legendas automaticas:
    elas sao aproximadas e erram ate 300 ms."""
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af',
                          f'silencedetect=noise={db}dB:d={dur},ametadata=print:file=-',
                          '-f', 'null', '/dev/null'],
                         capture_output=True, text=True).stderr
    ini = fim = None
    print('fala de -> ate (segundos)')
    prev_end = 0.0
    for line in out.splitlines():
        if 'silence_start' in line:
            ini = float(line.split('=')[-1])
            print('  %8.3f %8.3f' % (prev_end, ini))
        elif 'silence_end' in line:
            prev_end = float(line.split('=')[-1].split('|')[0])


def cmd_black(path, limiar=25):
    """Acha onde o clipe vira preto — celular no bolso, tampa, etc."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf',
                          'fps=1,scale=32:57,format=gray', '-f', 'rawvideo', '-'],
                         capture_output=True).stdout
    a = np.frombuffer(raw, 'u1').reshape(-1, 57, 32).mean(axis=(1, 2))
    util = [i for i, v in enumerate(a) if v > limiar]
    if not util:
        print('clipe inteiro escuro'); return
    print('duracao %ds | ultimo segundo util: %ds' % (len(a), max(util)))
    if max(util) < len(a) - 2:
        print('  -> use apenas 0..%ds; o resto e preto' % max(util))


def cmd_flicker(path):
    """Pulso de brilho quadro a quadro. Piscada gravada no arquivo aparece aqui;
    se aqui estiver estavel, a piscada que o cliente relata e do preview do editor."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf',
                          'scale=64:36,format=gray', '-frames:v', '600',
                          '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, 'u1').reshape(-1, 36, 64).mean(axis=(1, 2))
    d = np.abs(np.diff(a))
    print('quadros %d  desvio %.2f  salto medio %.3f  salto max %.2f' % (
        len(a), a.std(), d.mean(), d.max()))
    print('  -> %s' % ('PISCA: salto max acima de 3 niveis' if d.max() > 3
                       else 'estavel; procurar a piscada fora do arquivo'))


def cmd_export(path):
    d = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries',
         'stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,codec_type:'
         'format=duration,bit_rate,size', '-of', 'json', path]))
    f = d['format']
    mb = int(f['size']) / 1e6
    print('%.2fs  %.0f MB  %.1f Mbps' % (float(f['duration']), mb,
                                         int(f['bit_rate']) / 1e6))
    for s in d['streams']:
        if s['codec_type'] == 'video':
            fps = eval(s['r_frame_rate'])
            w, h = s['width'], s['height']
            print('video: %s %s %dx%d %g fps %s' % (
                s['codec_name'], s.get('profile'), w, h, fps, s['pix_fmt']))
            if w * h > 1080 * 1920 * 1.1:
                print('  -> RESOLUCAO ACIMA DE 1080x1920: e upscale, so incha o arquivo')
            if fps > 31:
                print('  -> ACIMA DE 30 fps sem necessidade')
            if s['codec_name'] != 'h264':
                print('  -> use H.264; HEVC 10 bits falha no upload')


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd, args = sys.argv[1], sys.argv[2:]
    fn = {'color': cmd_color, 'light': cmd_light}.get(cmd)
    if fn:
        fn(args)
    elif cmd == 'band':
        cmd_band(args[0], *(int(x) for x in args[1:]))
    elif cmd == 'silence':
        cmd_silence(args[0], *(float(x) for x in args[1:]))
    elif cmd == 'black':
        cmd_black(args[0])
    elif cmd == 'flicker':
        cmd_flicker(args[0])
    elif cmd == 'export':
        cmd_export(args[0])
    else:
        print(__doc__); sys.exit(1)
