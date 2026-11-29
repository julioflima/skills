"""Check every 2s slot of the kept ranges: is the planned crop really the presenter? -> slots.json

  uv run --with "opencv-python-headless<5" --with "numpy<2.3" python validate.py \
      --thumbs THUMBS --ref THUMBS/t0650.jpg --ref-tile 555,23,194,143 \
      --intervals intervals.json --keep keep.json --out slots.json
keep.json: [[src_start, src_end], ...] — the parts of the recording that stay in the edit.
Look at the low-score slots yourself; gestures score ~0.45, wrong tiles/screens ~0–0.37.
"""
import argparse, json
import cv2

ap = argparse.ArgumentParser()
for k in ('--thumbs', '--ref', '--ref-tile', '--intervals', '--keep', '--out'):
    ap.add_argument(k, required=True)
ap.add_argument('--step', type=float, default=2.0)
ap.add_argument('--scale', type=float, default=4.0)
a = ap.parse_args()
x, y, w, h = [int(v) for v in a.ref_tile.split(',')]


def hist(img):
    hh = cv2.calcHist([cv2.cvtColor(img, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 16], [0, 180, 0, 256])
    return cv2.normalize(hh, hh).flatten()


REF = hist(cv2.imread(a.ref)[y:y + h, x:x + w])
iv = json.load(open(a.intervals))['presenter']
slots = []
for s0, s1 in json.load(open(a.keep)):
    t = s0
    while t < s1 - 1e-6:
        e = min(s1, t + a.step - t % a.step)
        box = next((v for p, q, v in iv if p <= t < q), None)
        sc = 0.0
        if box:
            img = cv2.imread(f'{a.thumbs}/t{int(t // a.step):04d}.jpg')
            X, Y, W, H = [int(c / a.scale) for c in box]
            crop = img[Y:Y + H, X:X + W]
            if crop.size:
                sc = float(cv2.compareHist(REF, hist(crop), cv2.HISTCMP_CORREL))
        slots.append([t, e, box, round(sc, 2)])
        t = e
json.dump(slots, open(a.out, 'w'))
low = [s for s in slots if s[3] < 0.5]
print(len(slots), 'slots;', len(low), 'below 0.5 — review these:', [round(s[0]) for s in low][:40])
