"""timeline.json (analyze.py) -> intervals.json: stable presenter crops + slide runs.

  python intervals.py --timeline timeline.json --end 2884.5 --out intervals.json \
      [--overrides overrides.json] [--min-matches 80] [--step 2]
overrides.json: [[start, end, [x,y,w,h] | null], ...] — hand fixes after looking at the frames
(null = never show the presenter there, e.g. someone sharing a private screen).
Slide runs shorter than 3 thumbnails are absorbed; short gaps inside a share keep the previous slide.
"""
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument('--timeline', required=True)
ap.add_argument('--end', type=float, required=True, help='recording length (s)')
ap.add_argument('--overrides')
ap.add_argument('--min-matches', type=int, default=80)
ap.add_argument('--step', type=float, default=2.0)
ap.add_argument('--out', required=True)
a = ap.parse_args()
rows = json.load(open(a.timeline))


def runs(values, same, min_len=3):
    out = []
    for i, v in enumerate(values):
        if out and same(out[-1][2], v):
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1, v])
    merged = []
    for r in out:
        if merged and r[1] - r[0] < min_len:
            merged[-1][1] = r[1]
        elif merged and same(merged[-1][2], r[2]):
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return [[a_ * a.step, min(a.end, b_ * a.step), v] for a_, b_, v in merged]


def same_box(p, q):
    if p is None or q is None:
        return p is None and q is None
    return all(abs(x - y) <= 24 for x, y in zip(p, q))


def square(box):
    x, y, w, h = box
    s = min(w, h) // 2 * 2
    return [x + (w - s) // 2, y, s, s]


pres = [[x, y, square(v) if v else None] for x, y, v in runs([r['presenter'] for r in rows], same_box)]
for i in range(1, len(pres)):                     # covers face for a moment: keep last crop
    if pres[i][2] is None and pres[i][1] - pres[i][0] < 40 and pres[i - 1][2]:
        pres[i][2] = pres[i - 1][2]

slides = runs([r['slide'] if r['matches'] >= a.min_matches else None for r in rows], lambda p, q: p == q)
for i in range(1, len(slides)):
    if slides[i][2] is None and slides[i][1] - slides[i][0] < 40 and slides[i - 1][2]:
        slides[i][2] = slides[i - 1][2]


def override(rows_, s, e, val):
    out = []
    for x, y, v in rows_:
        if y <= s or x >= e:
            out.append([x, y, v]); continue
        if x < s: out.append([x, s, v])
        if y > e: out.append([e, y, v])
    out.append([s, e, val])
    return sorted(out)


for s, e, v in (json.load(open(a.overrides)) if a.overrides else []):
    pres = override(pres, s, e, v)
json.dump({'presenter': pres, 'slides': slides}, open(a.out, 'w'))
print(len(pres), 'presenter runs;', len(slides), 'slide runs')
for x, y, v in slides:
    if v:
        print(f'{x:7.0f}-{y:7.0f} {v}')
