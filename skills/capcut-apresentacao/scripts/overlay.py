"""Presenter circle clip for the kept timeline (one continuous video, BG colour outside the circle).
Live crop where validated; ONE good frame frozen where the camera fails; another person's photo
while they talk.

  python overlay.py --video REC --slots slots.json --keep keep.json \
      --hero 2.0:2380,96,556,556 [--other-spans low_voice_spans.json --other-photo person.jpg] \
      [--hide 678:692 --hide 1000:1044] [--min-score 0.3] --out presenter.mp4
--hero t:x,y,w,h   frame (source time + crop) shown whenever the live crop is not usable — pick a
                   neutral/smiling one by eye; "last good frame" catches grimaces and wrong screens.
--hide a:b         force the hero frame there (private screens, the person walking away...).
"""
import argparse, json, os, shutil, subprocess, tempfile
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
for k in ('--video', '--slots', '--keep', '--hero', '--out'):
    ap.add_argument(k, required=True)
ap.add_argument('--other-spans'); ap.add_argument('--other-photo')
ap.add_argument('--hide', action='append', default=[])
ap.add_argument('--min-score', type=float, default=0.3)
ap.add_argument('--px', type=int, default=480)
ap.add_argument('--fps', type=int, default=30)
ap.add_argument('--bg', default='11,11,11'); ap.add_argument('--ring', default='201,163,92')
a = ap.parse_args()
PX, FPS = a.px, a.fps
BG, RING = tuple(int(v) for v in a.bg.split(',')), tuple(int(v) for v in a.ring.split(','))
ht, hb = a.hero.split(':'); HERO = (float(ht), [int(v) for v in hb.split(',')])
HIDE = [tuple(float(v) for v in h.split(':')) for h in a.hide]
OTHER = json.load(open(a.other_spans)) if a.other_spans else []
KEEP = json.load(open(a.keep))
D = tempfile.mkdtemp(prefix='presenter_')

ring = Image.new('RGBA', (PX, PX), BG + (255,))
hole = Image.new('L', (PX * 4, PX * 4), 255)
ImageDraw.Draw(hole).ellipse((0, 0, PX * 4 - 1, PX * 4 - 1), fill=0)
ring.putalpha(hole.resize((PX, PX), Image.LANCZOS))
r = Image.new('RGBA', (PX * 4, PX * 4), (0, 0, 0, 0))
ImageDraw.Draw(r).ellipse((4, 4, PX * 4 - 5, PX * 4 - 5), outline=RING + (255,), width=36)
ring.alpha_composite(r.resize((PX, PX), Image.LANCZOS)); ring.save(D + '/ring.png')
x, y, w, h = HERO[1]
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(HERO[0]), '-i', a.video, '-frames:v', '1',
                '-vf', f'crop={w}:{h}:{x}:{y},scale={PX}:{PX}', D + '/hero.png'], check=True)
if a.other_photo:
    o = Image.open(a.other_photo).convert('RGB'); s = min(o.size)
    o.crop(((o.width - s) // 2, (o.height - s) // 2, (o.width + s) // 2, (o.height + s) // 2)).resize((PX, PX)).save(D + '/other.png')

state = []
for s0, s1, box, sc in json.load(open(a.slots)):
    if any(p <= s0 < q for p, q in OTHER) and a.other_photo:
        st = ('still', D + '/other.png')
    elif any(p <= s0 < q for p, q in HIDE) or not box or sc <= a.min_score:
        st = ('still', D + '/hero.png')
    else:
        st = ('live', tuple(box))
    if state and state[-1][2:] == list(st) and abs(state[-1][1] - s0) < 1e-6:
        state[-1][1] = s1
    else:
        state.append([s0, s1, *st])


def tl(t):
    off = 0.0
    for p, q in KEEP:
        if p <= t <= q + 1e-6:
            return off + t - p
        off += q - p
    raise ValueError(t)


parts = []
for i, (s0, s1, kind, p) in enumerate(state):
    n = round(tl(s1) * FPS) - round(tl(s0) * FPS)
    if n <= 0:
        continue
    out = f'{D}/p{i:04d}.mp4'
    if kind == 'live':
        x, y, w, h = p
        cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', f'{s0:.3f}', '-i', a.video, '-i', D + '/ring.png', '-filter_complex',
               f'[0:v]fps={FPS},crop={w}:{h}:{x}:{y},scale={PX}:{PX}[f];[f][1:v]overlay=0:0,format=yuv420p']
    else:
        cmd = ['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', p, '-i', D + '/ring.png', '-filter_complex',
               f'[0:v]fps={FPS},scale={PX}:{PX}[f];[f][1:v]overlay=0:0,format=yuv420p']
    subprocess.run(cmd + ['-frames:v', str(n), '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'fast', out], check=True)
    parts.append(out)
# concat FILTER (re-encode): the concat demuxer with -c copy produced a file that stopped decoding midway
args = [v for p in parts for v in ('-i', p)]
fc = ''.join(f'[{i}:v]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=0,setpts=N/{FPS}/TB[v]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-filter_complex', fc, '-map', '[v]', '-r', str(FPS),
                '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', '-g', '60', D + '/all.mp4'], check=True)
shutil.copy(D + '/all.mp4', a.out)       # copy (not move) keeps the inode a CapCut hardlink points at
print(len(parts), 'parts ->', a.out)
