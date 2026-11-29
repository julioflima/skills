"""Remove silences from a CapCut draft keeping EVERY track in sync (video, overlays, audio, captions).

  # 1) cuts in TIMELINE seconds, e.g. from silencedetect on the voice, keeping 0.2s each side:
  #    [[start, end], ...]  (only pauses >= ~0.6s; never inside music-only parts)
  uv run --with pyobjc-framework-ApplicationServices --with pyobjc-framework-Quartz \
      python remap_silences.py --draft NAME --cuts cuts.json
Media segments are split around each cut and shifted; captions keep their text and are shifted/
shortened. Run from the user's Terminal (CapCut must quit; see capcut-kit).
"""
import argparse, copy, importlib.util, json, os, shutil

ap = argparse.ArgumentParser()
ap.add_argument('--draft', required=True); ap.add_argument('--cuts', required=True)
ap.add_argument('--kit', default=os.path.expanduser('~/projects/capcut-kit/capcut-bridge.py'))
a = ap.parse_args()
spec = importlib.util.spec_from_file_location('bridge', a.kit)
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
CUTS = sorted((round(p * 1e6), round(q * 1e6)) for p, q in json.load(open(a.cuts)))


def mapt(t):
    return t - sum(min(q, t) - p for p, q in CUTS if p < t)


def pieces(s0, s1):
    out, cur = [], s0
    for p, q in CUTS:
        if q <= cur or p >= s1:
            continue
        if p > cur:
            out.append((cur, p))
        cur = max(cur, q)
    if cur < s1:
        out.append((cur, s1))
    return out


def mutate(d, folder):
    shutil.copy(folder / 'draft_info.json', folder / 'draft_info.before-silences.json')
    m = d['materials']
    photos = {x['id'] for x in m['videos'] if x['type'] == 'photo'}
    for t in d['tracks']:
        new = []
        for s in t['segments']:
            a0 = s['target_timerange']['start']; a1 = a0 + s['target_timerange']['duration']
            if t['type'] == 'text':
                n0, n1 = mapt(a0), mapt(a1)
                if n1 - n0 >= 150_000:
                    s['target_timerange'] = {'start': n0, 'duration': n1 - n0}
                    if s.get('source_timerange'):
                        s['source_timerange'] = {'start': 0, 'duration': n1 - n0}
                    new.append(s)
                continue
            src0 = (s.get('source_timerange') or {'start': 0})['start']
            for i, (x, y) in enumerate(pieces(a0, a1)):
                p = copy.deepcopy(s) if i else s
                if i:                                  # own copies of the per-segment helper materials
                    p['id'] = B.uid(); refs = []
                    for r in s['extra_material_refs']:
                        for items in m.values():
                            hit = next((z for z in items if isinstance(z, dict) and z.get('id') == r), None) if isinstance(items, list) else None
                            if hit:
                                n = dict(copy.deepcopy(hit), id=B.uid()); items.append(n); refs.append(n['id']); break
                    p['extra_material_refs'] = refs
                p['target_timerange'] = {'start': mapt(x), 'duration': y - x}
                p['source_timerange'] = {'start': 0 if s['material_id'] in photos else src0 + (x - a0), 'duration': y - x}
                new.append(p)
        t['segments'] = new
    print('removed', round(sum(q - p for p, q in CUTS) / 1e6, 1), 's in', len(CUTS), 'cuts')


B.edit_draft(a.draft, mutate, reopen=False)
