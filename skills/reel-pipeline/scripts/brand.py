#!/usr/bin/env python3
"""Identidade Acme Cleaning em vd-exemplo-01: legendas ao centro com destaque Lima,
lockup branco no rodape na abertura e no fecho (com entrada em mola), e a musica
de fundo numa terceira trilha, baixa sob a locucao."""
import copy, importlib.util, json, os, shutil, subprocess, sys

KIT = os.path.expanduser('<capcut-kit>')
spec = importlib.util.spec_from_file_location('bridge', KIT + '/capcut-bridge.py')
bridge = importlib.util.module_from_spec(spec); spec.loader.exec_module(bridge)

ASSETS = os.environ['ASSETS']
MUSICA = os.path.expanduser(
    '~/Movies/CapCut/User Data/Cache/music/92c90b706488250bde56a75a17eb02e0.mp3')
US = 1_000_000
LIMA = [183 / 255, 224 / 255, 58 / 255]
AMARELO = (1.0, 0.9, 0.0)
LEGENDA_Y = 0.0

# camada grafica gerada pelo Remotion: logo persistente, rotulos BEFORE/AFTER,
# circulos sobre o encardido e os cartoes de numero. ProRes 4444, com alfa.
OVERLAY = os.path.expanduser(
    '<capcut-kit>/jobs/vd-exemplo-01/remotion/out/overlays.mov')
# O logo vai separado, como PNG sem perda, em trilha propria acima do Remotion:
# nao passa pela codificacao da camada grafica e da para trocar sem re-renderizar.
LOGO, LOGO_IN, LOGO_ANIM = 'lockup-bottom.png', 0.60, 0.58
FIM = 53.90
VOL_MUSICA = 0.18          # o guia da marca pede no maximo 20% sob a locucao
FADE_IN, FADE_OUT = 1.20, 2.40


def recolor(node):
    n = 0
    if isinstance(node, dict):
        for k, v in node.items():
            if (k == 'color' and isinstance(v, list) and len(v) == 3
                    and all(abs(a - b) < 0.02 for a, b in zip(v, AMARELO))):
                node[k] = list(LIMA); n += 1
            else:
                n += recolor(v)
    elif isinstance(node, list):
        for v in node:
            n += recolor(v)
    return n


def kf(seg, prop, at_rel, value, curve='Line'):
    src = seg['source_timerange']['start']
    for ptype in bridge.KF_TYPES[prop]:
        e = next((e for e in seg['common_keyframes'] if e['property_type'] == ptype), None)
        if e is None:
            e = {'id': bridge.uid(), 'material_id': '', 'property_type': ptype,
                 'keyframe_list': []}
            seg['common_keyframes'].append(e)
        e['keyframe_list'].append(
            {'id': bridge.uid(), 'curveType': curve,
             'time_offset': int(src + round(at_rel * US)),
             'left_control': {'x': 0.0, 'y': 0.0}, 'right_control': {'x': 0.0, 'y': 0.0},
             'values': [float(value)], 'string_value': '', 'graphID': ''})
        e['keyframe_list'].sort(key=lambda p: p['time_offset'])


def apply(d, folder):
    mats = d['materials']

    n = 0
    for m in mats['texts']:
        c = json.loads(m['content'])
        if recolor(c):
            m['content'] = json.dumps(c, ensure_ascii=False); n += 1
    moved = 0
    for t in d['tracks']:
        if t['type'] == 'text':
            for s in t['segments']:
                if abs(s['clip']['transform']['y'] - LEGENDA_Y) > 1e-6:
                    s['clip']['transform']['y'] = LEGENDA_Y; moved += 1
    print(f'  legendas: {n} recoloridas, {moved} movidas para o meio')

    # --- camada grafica do Remotion ---
    for t in [t for t in d['tracks'] if t['type'] == 'video' and t.get('flag') == 2]:
        d['tracks'].remove(t)
    dst = os.path.join(folder, 'Resources', 'overlays.mov')
    shutil.copy2(OVERLAY, dst)
    w, h, dur, _ = bridge.probe(dst)
    mid = bridge.uid()
    m = bridge.video_material(mid, dst, w, h, dur, False)
    mats['videos'].append(m)
    span = min(dur, int(round(FIM * US)))
    sg = bridge.segment(mid, 0, span, 0, bridge.segment_extras(mats))
    sg['render_index'] = sg['track_render_index'] = 1
    sg['volume'] = 0.0
    sg['clip']['scale'] = {'x': 1.0, 'y': 1.0}
    sg['uniform_scale'] = {'on': True, 'value': 1.0}
    d['tracks'].append({'id': bridge.uid(), 'type': 'video', 'segments': [sg], 'flag': 2,
                        'attribute': 0, 'name': '', 'is_default_name': True})
    print(f'  overlays.mov: {w}x{h}, {span/US:.2f}s com alfa (sem o logo)')

    # --- logo, trilha propria acima ---
    ldst = os.path.join(folder, 'Resources', LOGO)
    shutil.copy2(os.path.join(ASSETS, LOGO), ldst)
    lw, lh = [int(x) for x in subprocess.check_output(
        ['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
         'stream=width,height', '-of', 'csv=p=0:s=x', ldst]).decode().strip().split('x')]
    lmid = bridge.uid()
    lm = bridge.video_material(lmid, ldst, lw, lh, 10_800_000_000, False)
    lm['type'] = 'photo'
    mats['videos'].append(lm)
    ls = bridge.segment(lmid, 0, int(round((FIM - LOGO_IN) * US)),
                        int(round(LOGO_IN * US)), bridge.segment_extras(mats))
    ls['render_index'] = ls['track_render_index'] = 2
    ls['volume'] = 0.0
    ls['clip']['scale'] = {'x': 1.0, 'y': 1.0}
    ls['uniform_scale'] = {'on': True, 'value': 1.0}
    kf(ls, 'opacity', 0.00, 0.0)
    kf(ls, 'opacity', 0.26, 1.0)
    kf(ls, 'scale', 0.00, 0.82)
    kf(ls, 'scale', 0.34, 1.045)
    kf(ls, 'scale', LOGO_ANIM, 1.0)
    d['tracks'].append({'id': bridge.uid(), 'type': 'video', 'segments': [ls], 'flag': 2,
                        'attribute': 0, 'name': '', 'is_default_name': True})
    print(f'  {LOGO}: {lw}x{lh} PNG, {LOGO_IN:.2f}s -> {FIM:.2f}s, entrada em mola')

    # --- musica ---
    # A faixa e a que voce escolheu na biblioteca do CapCut ("Light and exciting
    # guitar BGM"): tem nome e licenca do app. Aqui so ajusto volume e fades.
    auds = {m['id']: m for m in mats['audios']}
    for t in list(d['tracks']):
        if t['type'] != 'audio':
            continue
        for sg in list(t['segments']):
            nome = (auds.get(sg['material_id']) or {}).get('name') or ''
            if nome == 'musica-fundo.wav':          # bed que eu tinha add: sai
                t['segments'].remove(sg)
        if not t['segments']:
            d['tracks'].remove(t)

    achou = False
    for t in d['tracks']:
        if t['type'] != 'audio':
            continue
        for sg in t['segments']:
            nome = (auds.get(sg['material_id']) or {}).get('name') or ''
            if nome in ('vo.wav', ''):
                continue
            sg['volume'] = VOL_MUSICA
            sg['last_nonzero_volume'] = VOL_MUSICA
            sg['common_keyframes'] = []
            dur = sg['target_timerange']['duration'] / US
            kf(sg, 'volume', 0.0, 0.0)
            kf(sg, 'volume', FADE_IN, VOL_MUSICA)
            kf(sg, 'volume', max(FADE_IN + 0.1, dur - FADE_OUT), VOL_MUSICA)
            kf(sg, 'volume', dur - 0.05, 0.0)
            print(f'  musica "{nome}": {VOL_MUSICA:.0%}, fade {FADE_IN}s / {FADE_OUT}s')
            achou = True
    if not achou:
        print('  AVISO: nenhuma trilha de musica encontrada — adicione uma pelo CapCut')


if __name__ == '__main__':
    if '--apply' not in sys.argv:
        print('dry run'); sys.exit(0)
    bridge.edit_draft('vd-exemplo-01', apply, reopen=False)
    print('ok')
