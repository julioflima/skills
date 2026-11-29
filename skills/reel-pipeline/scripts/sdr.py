#!/usr/bin/env python3
"""Converte as fontes de HDR HLG (BT.2020, 10 bits) para SDR BT.709 usando o
avconvert do macOS, que gerencia cor de verdade. O ffmpeg desta maquina nao tem
zscale nem libplacebo, entao nao consegue mapear a curva HLG — sem esta etapa a
imagem sai lavada e com banding, que e o que estava acontecendo."""
import json, os, subprocess, sys

MEDIA = os.path.expanduser('~/Documents/media')
OUT = os.path.join(MEDIA, 'sdr')
FONTES = [
    'vd-cleaning/IMG_0510.MOV', 'vd-cleaning/IMG_0511.MOV',
    'vd-cleaning/IMG_0513.MOV', 'vd-cleaning/IMG_0514.MOV',
    'vd-clean-fan/IMG_0491.MOV', 'vd-clean-fan/IMG_0506.MOV',
    'vd-clean-fan/IMG_0508.MOV', 'vd-bath/bath-mud.MOV',
]


def info(p):
    s = json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
         'stream=width,height,color_transfer,color_primaries:stream_side_data=rotation',
         '-of', 'json', p]))['streams'][0]
    r = next((int(sd['rotation']) for sd in s.get('side_data_list', []) if 'rotation' in sd), 0)
    w, h = int(s['width']), int(s['height'])
    if abs(r) % 180 == 90:
        w, h = h, w
    return w, h, s.get('color_transfer'), s.get('color_primaries')


def main():
    os.makedirs(OUT, exist_ok=True)
    for rel in FONTES:
        src = os.path.join(MEDIA, rel)
        if not os.path.exists(src):
            print('faltando', rel); continue
        w, h, trc, prim = info(src)
        # preset maior para fonte deitada: o recorte 9:16 usa so ~31% da largura,
        # entao partir de 1080p deixaria a cena com menos pixels que o canvas
        preset = 'Preset3840x2160' if w > h else 'Preset1920x1080'
        dst = os.path.join(OUT, os.path.basename(rel).rsplit('.', 1)[0] + '.mov')
        if not os.path.exists(dst):
            subprocess.run(['avconvert', '--preset', preset, '--source', src,
                            '--output', dst], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        nw, nh, ntrc, nprim = info(dst)
        ok = ntrc in (None, 'bt709') and nprim in (None, 'bt709')
        print('%s %-16s %4dx%-4d %s/%s  ->  %4dx%-4d %s/%s' % (
            'OK ' if ok else 'ERRO', os.path.basename(rel), w, h, trc, prim,
            nw, nh, ntrc, nprim))


if __name__ == '__main__':
    main()
