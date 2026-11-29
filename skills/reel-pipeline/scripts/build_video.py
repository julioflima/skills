#!/usr/bin/env python3
"""Monta vd-exemplo-01 a partir dos clipes ja renderizados em 1080x1920 por prep.py.
Como cada cena ja e 9:16 nativa, tudo entra em escala 1.0: nao ha como deformar
a imagem nem sobrar fundo. So o tempo e a velocidade ficam no CapCut."""
import copy, importlib.util, json, os, subprocess, sys

KIT = os.path.expanduser('<capcut-kit>')
spec = importlib.util.spec_from_file_location('bridge', KIT + '/capcut-bridge.py')
bridge = importlib.util.module_from_spec(spec); spec.loader.exec_module(bridge)

PREP = os.path.expanduser('~/Documents/media/prep')
DRAFT, CW, CH, US = 'vd-exemplo-01', 1080, 1920, 1_000_000
TRANS_US = 400_000
NAVY = '#0A3D6B'

# (t_ini, t_fim, cena) — a velocidade sai da razao entre o clipe pronto e o alvo
SCENES = [
    ( 0.00,  4.30, 's01a'),   # abre com a pessoa trabalhando
    ( 4.30,  8.60, 's01b'),   # a foto do banheiro que ela mandou
    ( 8.60, 11.10, 's02'),    # o depois
    (11.10, 14.40, 's03'),    # vidro embacado
    (14.40, 17.40, 's04'),    # a pia
    (17.40, 19.60, 's05'),    # chegou a equipe
    (19.60, 23.40, 's06'),    # tres horas depois
    (23.40, 27.30, 's07'),    # deep clean
    (27.30, 29.90, 's08'),    # smell and feel
    (29.90, 36.40, 's09'),    # a revelacao
    (36.40, 37.80, 's10'),    # that's what we do
    (37.80, 42.00, 's11'),    # a casa inteira
    (42.00, 46.80, 's12'),    # clique no link
    (46.80, 50.10, 's13'),    # 30% off
    (50.10, 53.90, 's14'),    # move fast + marca
]


def probe_dur(p):
    return float(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
         '-of', 'csv=p=0', p]).decode())


def build(d, folder):
    mats = d['materials']
    d['canvas_config'] = {'ratio': '9:16', 'width': CW, 'height': CH, 'background': None}
    other = json.load(open(os.path.expanduser(
        '~/Movies/CapCut/User Data/Projects/com.lveditor.draft/0902/draft_info.json')))
    mix = other['materials']['transitions'][0]

    names = {m['id']: m.get('material_name', '') for m in mats['videos']}
    for t in [t for t in d['tracks'] if t['type'] == 'video' and t.get('flag') == 2]:
        if not any('endcard' in names.get(s['material_id'], '')
                   or 'bottom' in names.get(s['material_id'], '') for s in t['segments']):
            d['tracks'].remove(t)

    segs = []
    for i, (t0, t1, name) in enumerate(SCENES):
        path = bridge.local_media(folder, os.path.join(PREP, name + '.mp4'))
        w, h, dur, ha = bridge.probe(path)
        m = bridge.video_material(bridge.uid(), path, w, h, dur, ha)
        mats['videos'].append(m)

        tgt = int(round((t1 - t0) * US))
        src_dur = min(dur, int(round(tgt * (dur / tgt))))
        speed = round(src_dur / tgt, 6)
        refs = bridge.segment_extras(mats)
        mats['speeds'][-1]['speed'] = speed
        mats['canvases'][-1]['color'] = NAVY
        s = bridge.segment(m['id'], 0, src_dur, int(round(t0 * US)), refs)
        s['target_timerange']['duration'] = tgt
        s['speed'] = speed
        s['volume'] = 0.0
        s['last_nonzero_volume'] = 0.0
        # 9:16 nativo: escala 1.0, sem deslocamento, sem keyframe de geometria
        s['clip']['scale'] = {'x': 1.0, 'y': 1.0}
        s['uniform_scale'] = {'on': True, 'value': 1.0}
        s['clip']['transform'] = {'x': 0.0, 'y': 0.0}
        if i < len(SCENES) - 1:
            tm = copy.deepcopy(mix); tm['id'] = bridge.uid(); tm['duration'] = TRANS_US
            mats['transitions'].append(tm)
            s['extra_material_refs'].append(tm['id'])
        segs.append(s)

    vt = next((t for t in d['tracks'] if t['type'] == 'video' and t.get('flag') == 0), None)
    if vt is None:
        vt = {'id': bridge.uid(), 'type': 'video', 'segments': [], 'flag': 0,
              'attribute': 0, 'name': '', 'is_default_name': True}
        d['tracks'].insert(0, vt)
    vt['segments'] = segs
    used = {s['material_id'] for t in d['tracks'] for s in t['segments']}
    mats['videos'] = [m for m in mats['videos'] if m['id'] in used]


if __name__ == '__main__':
    for t0, t1, name in SCENES:
        p = os.path.join(PREP, name + '.mp4')
        if not os.path.exists(p): sys.exit('faltando ' + p)
        dur = probe_dur(p)
        print('%6.2f-%6.2f (%.2fs)  %-6s pronto %.2fs  vel %.2fx' % (
            t0, t1, t1 - t0, name, dur, dur / (t1 - t0)))
    if '--apply' not in sys.argv:
        print('\n(dry run — use --apply)'); sys.exit(0)
    bridge.edit_draft(DRAFT, build, reopen=False)
    print('ok — trilha de video escrita')
