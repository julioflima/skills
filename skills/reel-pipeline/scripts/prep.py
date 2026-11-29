#!/usr/bin/env python3
"""Pre-renderiza cada cena em 1080x1920 reais, com recorte e panoramica embutidos.
A proporcao e sempre preservada: escala pela altura e recorta na largura, nunca estica.
Saida: ~/Documents/media/prep/<cena>.mp4, que entra no CapCut em escala 1.0."""
import os, subprocess, sys

MEDIA = os.path.expanduser('~/Documents/media')
OUT = os.path.join(MEDIA, 'prep')
CW, CH = 1080, 1920

# nome, arquivo, src_ini, src_fim, pan_ini, pan_fim, zoom, centro_vertical
# pan em 0..1 = posicao do centro do recorte na largura do frame ja escalado.
# None nos dois = clipe ja 9:16, so normaliza.
SCENES = [
    ('s01a', 'sdr/IMG_0513.mov',  0.50,  9.96, 0.58, 0.48, 1.00, 0.50),
    ('s01b', 'vd-bath/bath-mud.jpeg',          0.00,  4.30, 0.14, 0.86, 1.00, 0.50),
    ('s02',  'vd-bath/bath-clean.jpeg',        0.00,  2.50, 0.86, 0.14, 1.00, 0.50),
    ('s03',  'sdr/IMG_0491.mov',     14.25, 22.50, None, None, 1.00, 0.50),
    ('s04',  'sdr/IMG_0508.mov',     20.50, 26.50, None, None, 1.00, 0.62),
    ('s05',  'sdr/IMG_0491.mov',      0.00,  5.50, None, None, 1.00, 0.50),
    ('s06',  'sdr/IMG_0508.mov',      0.00,  9.50, None, None, 1.00, 0.62),
    ('s07',  'sdr/IMG_0514.mov',  0.20,  6.60, 0.36, 0.28, 1.00, 0.50),
    ('s08',  'sdr/IMG_0506.mov',      0.00,  6.50, None, None, 1.00, 0.50),
    ('s09',  'vd-bath/bath-clean.jpeg',        0.00,  6.50, 0.14, 0.86, 1.00, 0.50),
    ('s10',  'sdr/IMG_0511.mov',  0.20,  3.00, 0.54, 0.58, 1.00, 0.50),
    ('s11',  'sdr/IMG_0508.mov',      9.50, 20.00, None, None, 1.00, 0.62),
    ('s12',  'sdr/IMG_0510.mov',  0.20, 10.76, 0.56, 0.50, 1.00, 0.50),
    ('s13',  'sdr/IMG_0491.mov',      5.50, 13.75, None, None, 1.00, 0.55),
    ('s14',  'sdr/IMG_0506.mov',      6.50, 11.79, None, None, 1.00, 0.50),
]

ALVO = 142          # mediana de luma que queremos em toda cena
G_MIN, G_MAX = 0.86, 1.52   # limites do gama: acima disso o ruido aparece


def gama_para_alvo(src, a, b, still=False):
    """Mede a mediana de luma do trecho e devolve o gama que a leva ao ALVO.
    Normalizar cena a cena tira o pulso de brilho nos cortes — a variacao
    medida entre as cenas era de 91 a 178, quase o dobro."""
    import math
    janela = ([] if still else ['-ss', f'{a:.3f}', '-t', f'{b-a:.3f}'])
    vf = 'scale=48:85,format=gray' if still else 'fps=3,scale=48:85,format=gray'
    raw = subprocess.run(['ffmpeg', '-v', 'error'] + janela + ['-i', src, '-vf', vf,
                          '-frames:v', '1' if still else '9999',
                          '-f', 'rawvideo', '-'], capture_output=True).stdout
    if not raw:
        return 1.0, 0.0
    vals = sorted(raw)
    med = vals[len(vals) // 2]
    if med <= 2:
        return 1.0, float(med)
    g = math.log(med / 255) / math.log(ALVO / 255)
    return max(G_MIN, min(G_MAX, g)), float(med)


def display_size(p):
    import json
    d = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
         'stream=width,height:stream_side_data=rotation', '-of', 'json', p]))['streams'][0]
    r = next((int(sd['rotation']) for sd in d.get('side_data_list', []) if 'rotation' in sd), 0)
    w, h = int(d['width']), int(d['height'])
    return (h, w) if abs(r) % 180 == 90 else (w, h)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, rel, a, b, p0, p1, zoom, vc in SCENES:
        src = os.path.join(MEDIA, rel)
        w, h = display_size(src)          # ja com a rotacao aplicada
        dur = b - a
        sw = round(CH * zoom * w / h)     # escala pela ALTURA, proporcao intacta
        sh = round(CH * zoom)
        if sw < CW:                       # fonte mais estreita: escala pela largura
            sw, sh = round(CW * zoom), round(CW * zoom * h / w)
        span = max(0, sw - CW)
        if p0 is None or span == 0:
            x = f'{span/2:.1f}'
        else:
            x = f"'clip(({p0}+({p1}-{p0})*t/{dur:.3f})*{sw}-{CW/2},0,{span})'"
        yoff = min(max(0.0, vc * sh - CH / 2), max(0, sh - CH))
        still = src.lower().endswith(('.jpeg', '.jpg', '.png'))
        g, med = gama_para_alvo(src, a, b, still)
        # saturacao sobe um pouco junto: clarear por gama tende a lavar a cor
        sat = 1.0 + min(0.14, max(0.0, (g - 1) * 0.30))
        vf = (f'scale={sw}:{sh}:flags=lanczos,setsar=1,'
              f'crop={CW}:{CH}:{x}:{yoff:.1f},'
              f'eq=gamma={g:.3f}:saturation={sat:.3f}')
        pre = ['-loop', '1'] if still else ['-ss', f'{a:.3f}']
        dst = os.path.join(OUT, name + '.mp4')
        cmd = (['ffmpeg', '-v', 'error', '-y'] + pre + ['-t', f'{dur:.3f}',
               '-i', src] + ['-vf', vf, '-an', '-r', '30', '-c:v', 'libx264',
               '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-colorspace', 'bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', dst])
        subprocess.run(cmd, check=True)
        ow, oh = display_size(dst)
        flag = 'OK ' if (ow, oh) == (CW, CH) else 'ERRO'
        print(f'{flag} {name}  {os.path.basename(rel):16s} {a:5.2f}-{b:5.2f}  '
              f'{w}x{h} -> {ow}x{oh}  mediana {med:.0f} -> alvo {ALVO} '
              f'(gama {g:.2f}, sat {sat:.2f})')


if __name__ == '__main__':
    main()
