#!/usr/bin/env python3
"""Recorta a locucao de vd-exemplo-01 em blocos por frase e reencaixa cada bloco
com sobreposicao, encurtando as pausas entre frases. Tambem desloca as legendas
pelo mesmo delta do bloco a que pertencem."""
import copy, json, os, subprocess, sys, uuid

DRAFT = os.path.expanduser('~/Movies/CapCut/User Data/Projects/com.lveditor.draft/vd-exemplo-01')
SRC_MP3 = os.path.expanduser('~/Downloads/ElevenLabs_locucao.mp3')
WAV = os.path.join(DRAFT, 'Resources', 'vo.wav')

HEAD, TAIL, GAP = 0.08, 0.30, 0.13   # s: respiro antes, cauda depois, gap entre falas

# (inicio_fala, fim_fala) por frase — do silencedetect a -45dB
SENTENCES = [
    (0.000,  8.505, "Last week ... 'I'm embarrassed to have people over.'"),
    (9.163, 11.523, "Look at the before and after of this bath."),
    (11.913, 15.033, "The shower glass was so cloudy it looked frosted."),
    (15.358, 18.212, "And the sink? Don't even get me started."),
    (19.268, 21.411, "We rolled in with the full crew."),
    (21.685, 25.319, "Three hours later, every inch looked brand new."),
    (25.565, 29.324, "Not a surface wipe-down - a real deep clean."),
    (29.574, 32.056, "The kind you can smell and feel."),
    (32.741, 39.050, "She walked in ... 'This doesn't even look like my bathroom.'"),
    (39.594, 40.886, "That's what we do."),
    (41.954, 46.073, "If your bathroom or your whole house needs that kind of reset."),
    (46.839, 51.436, "Click the link right now and get your estimate within 48 hours."),
    (52.189, 55.413, "First time with us? You save 30%."),
    (56.185, 59.705, "Move fast - this week's slots are almost gone."),
]
US = 1_000_000
uid = lambda: str(uuid.uuid4()).upper()


def plan(total):
    blocks, t = [], 0.0
    for i, (a, b, note) in enumerate(SENTENCES):
        prev_end = SENTENCES[i - 1][1] if i else 0.0
        nxt = SENTENCES[i + 1][0] if i + 1 < len(SENTENCES) else total
        src_a = max(a - HEAD, prev_end + 0.02, 0.0)
        src_b = min(b + TAIL, nxt - 0.02, total)
        blocks.append({'i': i, 'src_a': src_a, 'src_b': src_b, 'speech_a': a,
                       'speech_b': b, 't_speech': t, 'note': note})
        t += (b - a) + GAP
    for blk in blocks:                       # timeline start do segmento inteiro
        blk['t_a'] = blk['t_speech'] - (blk['speech_a'] - blk['src_a'])
    shift = -min(b['t_a'] for b in blocks)
    for blk in blocks:
        blk['t_a'] += shift
    return blocks


def build(d, folder, blocks):
    mats = d['materials']
    aud = mats['audios'][0]
    aud['path'], aud['name'] = WAV, 'vo.wav'
    aud['duration'] = int(round(WAV_DUR * US))

    old_track = next(t for t in d['tracks'] if t['type'] == 'audio')
    proto = copy.deepcopy(old_track['segments'][0])
    by_id = {m['id']: (k, m) for k, v in mats.items() if isinstance(v, list)
             for m in v if isinstance(m, dict) and 'id' in m}

    tracks = [old_track, {'id': uid(), 'type': 'audio', 'segments': [], 'flag': 0,
                          'attribute': 0, 'name': '', 'is_default_name': True}]
    old_track['segments'] = []
    d['tracks'].append(tracks[1])

    for blk in blocks:
        s = copy.deepcopy(proto)
        s['id'] = uid()
        refs = []
        for r in proto['extra_material_refs']:          # 1 jogo de extras por segmento
            k, m = by_id[r]
            c = copy.deepcopy(m); c['id'] = uid()
            mats[k].append(c); refs.append(c['id'])
        s['extra_material_refs'] = refs
        s['source_timerange'] = {'start': int(round(blk['src_a'] * US)),
                                 'duration': int(round((blk['src_b'] - blk['src_a']) * US))}
        s['target_timerange'] = {'start': int(round(blk['t_a'] * US)),
                                 'duration': int(round((blk['src_b'] - blk['src_a']) * US))}
        tracks[blk['i'] % 2]['segments'].append(s)

    # legendas: desloca cada uma pelo delta do bloco em que a fala esta
    bounds = []
    for i, blk in enumerate(blocks):
        lo = 0.0 if i == 0 else (blocks[i - 1]['speech_b'] + blk['speech_a']) / 2
        bounds.append(lo)
    ttrack = next(t for t in d['tracks'] if t['type'] == 'text')
    prev_end, moved = -1.0, []
    for s in sorted(ttrack['segments'], key=lambda s: s['target_timerange']['start']):
        st = s['target_timerange']['start'] / US
        i = max(j for j, lo in enumerate(bounds) if st >= lo)
        blk = blocks[i]
        new = st + (blk['t_speech'] - blk['speech_a'])
        if new < prev_end + 0.02:                        # texto nao pode sobrepor
            new = prev_end + 0.02
        s['target_timerange']['start'] = int(round(new * US))
        prev_end = new + s['target_timerange']['duration'] / US
        moved.append((st, new))
    return moved


if __name__ == '__main__':
    apply = '--apply' in sys.argv
    WAV_DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                                    'format=duration', '-of', 'csv=p=0', SRC_MP3],
                                   capture_output=True, text=True).stdout.strip())
    blocks = plan(WAV_DUR)
    print(f'{"#":>2} {"src":>15}  {"timeline":>15}  {"delta":>7}  frase')
    for b in blocks:
        print('%2d  %6.3f-%6.3f  %6.3f-%6.3f  %+6.3f  %s' % (
            b['i'] + 1, b['src_a'], b['src_b'], b['t_a'], b['t_a'] + b['src_b'] - b['src_a'],
            b['t_a'] - b['src_a'], b['note'][:52]))
    end = max(b['t_a'] + b['src_b'] - b['src_a'] for b in blocks)
    print(f'\naudio original: 0.000-{WAV_DUR:.3f}s  |  novo fim: {end:.3f}s  '
          f'(-{WAV_DUR - end:.3f}s)  |  overlap fisico: {HEAD + TAIL - GAP:.3f}s  gap de fala: {GAP:.3f}s')
    if not apply:
        print('\n(dry run — rode com --apply para gravar)')
        sys.exit(0)

    sys.path.insert(0, os.path.expanduser('<capcut-kit>'))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'bridge', os.path.expanduser('<capcut-kit>/capcut-bridge.py'))
    bridge = importlib.util.module_from_spec(spec); spec.loader.exec_module(bridge)

    os.makedirs(os.path.join(DRAFT, 'Resources'), exist_ok=True)
    if not os.path.exists(WAV):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC_MP3,
                        '-c:a', 'pcm_s16le', WAV], check=True)
    WAV_DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                                    'format=duration', '-of', 'csv=p=0', WAV],
                                   capture_output=True, text=True).stdout.strip())
    moved = bridge.edit_draft('vd-exemplo-01', lambda d, f: build(d, f, blocks), reopen=False)
    print('ok — draft reescrito')
