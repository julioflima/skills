"""Per thumbnail of a call recording: where the presenter's tile is, and which slide is shared.

Thumbnails first:  ffmpeg -i REC -vf "fps=1/2,scale=iw/4:-1" -start_number 0 THUMBS/t%04d.jpg
Run:  uv run --with "opencv-python-headless<5" --with "numpy<2.3" python analyze.py \
        --thumbs THUMBS --slides SLIDES_DIR --ref THUMBS/t0650.jpg --ref-tile 555,23,194,143 \
        --share-crop 595,24,139,139 --out timeline.json
--ref / --ref-tile: a thumbnail in screen-share layout and the presenter's tile in it (thumb px).
--share-crop: the square to cut from that tile whenever the share layout is detected.
Output rows: {t, presenter: [x,y,w,h] in SOURCE px | null, score, slide: page-name | null, matches}
"""
import argparse, glob, json, os
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--thumbs', required=True)
ap.add_argument('--slides', required=True, help='folder of slide PNGs (one per page)')
ap.add_argument('--ref', required=True)
ap.add_argument('--ref-tile', required=True)
ap.add_argument('--share-crop', required=True)
ap.add_argument('--step', type=float, default=2.0, help='seconds between thumbnails')
ap.add_argument('--scale', type=float, default=4.0, help='source px / thumb px')
ap.add_argument('--bg', default='18,19,18', help='call app background RGB (tile gaps)')
ap.add_argument('--out', required=True)
a = ap.parse_args()
TILE = [int(v) for v in a.ref_tile.split(',')]
SHARE = [int(v) for v in a.share_crop.split(',')]
BG = np.array([int(v) for v in a.bg.split(',')][::-1], dtype=np.int16)   # BGR


def hist(img):
    h = cv2.calcHist([cv2.cvtColor(img, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 16], [0, 180, 0, 256])
    return cv2.normalize(h, h).flatten()


CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')


def faces(img):
    g = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    return CASCADE.detectMultiScale(g, 1.1, 5, minSize=(24, 24))


def around(img, f):
    x, y, w, h = f
    return img[max(0, int(y - .6 * h)):min(img.shape[0], int(y + 1.9 * h)),
               max(0, int(x - .8 * w)):min(img.shape[1], int(x + 1.8 * w))]


ref = cv2.imread(a.ref)
x, y, w, h = TILE
REF = hist(around(ref[:, x:], max(faces(ref[:, x:]), key=lambda f: f[2])))


def spans(img, axis, minlen):
    near = (np.abs(img.astype(np.int16) - BG).max(axis=2) < 14).mean(axis=axis) > 0.85
    out, s0 = [], None
    for i, g in enumerate(list(near) + [True]):
        if not g and s0 is None:
            s0 = i
        elif g and s0 is not None:
            if i - s0 > minlen:
                out.append((s0, i))
            s0 = None
    return out


def find_presenter(img):
    x, y, w, h = TILE
    sc = cv2.compareHist(REF, hist(img[y:y + h, x:x + w]), cv2.HISTCMP_CORREL)
    if sc > 0.6:
        return SHARE, sc
    best, score = None, 0.0
    for f in faces(img):
        s_ = cv2.compareHist(REF, hist(around(img, f)), cv2.HISTCMP_CORREL)
        if s_ > score:
            best, score = f, s_
    if best is None or score < 0.48:
        return None, score
    fx, fy, fw, fh = best
    cx, cy = fx + fw / 2, fy + fh / 2
    col = next(((p, q) for p, q in spans(img, 0, 60) if p <= cx < q), (0, img.shape[1]))
    row = next(((p, q) for p, q in spans(img[:, col[0]:col[1]], 1, 40) if p <= cy < q), (0, img.shape[0]))
    side = int(min(row[1] - row[0], col[1] - col[0], 3.0 * fw))
    X = int(min(max(col[0], cx - side / 2), col[1] - side))
    Y = int(min(max(row[0], cy - .42 * side), row[1] - side))
    return [X, Y, side, side], score


orb, bf = cv2.ORB_create(1500), cv2.BFMatcher(cv2.NORM_HAMMING)
PAGES = {}
for p in sorted(glob.glob(os.path.join(a.slides, '*.png'))):
    g = cv2.cvtColor(cv2.resize(cv2.imread(p), (560, 315)), cv2.COLOR_BGR2GRAY)
    PAGES[os.path.splitext(os.path.basename(p))[0]] = orb.detectAndCompute(g, None)[1]


def which_slide(img, box):
    right = box[0] if box else img.shape[1]
    if right < 0.6 * img.shape[1]:
        return None, 0
    kp, des = orb.detectAndCompute(cv2.cvtColor(img[:, :right - 4], cv2.COLOR_BGR2GRAY), None)
    if des is None or len(kp) < 40:
        return None, 0
    best, bn = None, 0
    for name, pd in PAGES.items():
        if pd is None:
            continue
        good = sum(1 for m in bf.knnMatch(des, pd, k=2) if len(m) == 2 and m[0].distance < .75 * m[1].distance)
        if good > bn:
            best, bn = name, good
    return best, bn


rows = []
for f in sorted(glob.glob(os.path.join(a.thumbs, 't*.jpg'))):
    i = int(os.path.basename(f)[1:5])
    img = cv2.imread(f)
    box, sc = find_presenter(img)
    sl, n = which_slide(img, box)
    rows.append({'t': i * a.step, 'presenter': [round(v * a.scale) for v in box] if box else None,
                 'score': round(float(sc), 2), 'slide': sl, 'matches': n})
json.dump(rows, open(a.out, 'w'))
print(len(rows), 'thumbnails analysed')
