"""Who is talking: median pitch per caption -> spans of the low (typically male) voice.

  python speakers.py --audio rec.wav --subs subs.tsv --out low_voice_spans.json [--max-hz 150]
rec.wav: mono 16 kHz of the recording.  subs.tsv: start<TAB>end<TAB>text (export the CapCut captions).
Prints each span with its text so you can confirm by reading before using it.
"""
import argparse, json, wave
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--audio', required=True)
ap.add_argument('--subs', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--max-hz', type=float, default=150)
ap.add_argument('--min-span', type=float, default=1.5)
a = ap.parse_args()
w = wave.open(a.audio); SR = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def f0(seg):
    out, n, hop = [], int(.04 * SR), int(.01 * SR)
    lo, hi = int(SR / 400), int(SR / 70)
    for i in range(0, len(seg) - n, hop):
        fr = seg[i:i + n] - seg[i:i + n].mean()
        if np.sqrt((fr ** 2).mean()) < .01:
            continue
        ac = np.correlate(fr, fr, 'full')[n - 1:]
        if ac[0] <= 0:
            continue
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] / ac[0] > .45:
            out.append(SR / lag)
    return float(np.median(out)) if len(out) >= 5 else None


rows = []
for line in open(a.subs):
    s, e, t = line.rstrip('\n').split('\t'); s, e = float(s), float(e)
    rows.append((s, e, f0(x[int(s * SR):int(e * SR)]), t))
low = [bool(p and p < a.max_hz) for _, _, p, _ in rows]
for i in range(1, len(rows) - 1):                 # in-between pitch flanked by two low lines
    p = rows[i][2]
    if not low[i] and p and p < a.max_hz + 22 and low[i - 1] and low[i + 1] and rows[i + 1][0] - rows[i - 1][1] < 6:
        low[i] = True
spans = []
for (s, e, p, t), m in zip(rows, low):
    if m:
        if spans and s - spans[-1][1] < 2:
            spans[-1][1] = e
        else:
            spans.append([s, e])
spans = [sp for sp in spans if sp[1] - sp[0] >= a.min_span]
json.dump(spans, open(a.out, 'w'))
for s, e in spans:
    print(f'{s:7.1f}-{e:7.1f}', ' / '.join(t for p, q, _, t in rows if s <= p < e)[:110])
