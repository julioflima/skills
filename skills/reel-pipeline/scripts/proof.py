"""Preview: cenas do draft + a camada do Remotion + locucao e musica."""
import json, os, subprocess
D=os.path.expanduser('~/Movies/CapCut/User Data/Projects/com.lveditor.draft/vd-exemplo-01')
d=json.load(open(D+'/draft_info.json'))
CW,CH=1080,1920
v={m['id']:m for m in d['materials']['videos']}
a={m['id']:m for m in d['materials']['audios']}
real=lambda m:(D+'/'+m['path'].split('_##/',1)[1]) if '_##/' in m['path'] else m['path']
vt=next(t for t in d['tracks'] if t['type']=='video' and t.get('flag')==0)
segs=sorted(vt['segments'],key=lambda s:s['target_timerange']['start'])
ins,filt,labs=[],[],[]
for i,s in enumerate(segs):
    ins+=['-i',real(v[s['material_id']])]
    filt.append(f"[{i}:v]scale={CW}:{CH},setsar=1,setpts=PTS/{s['speed']},fps=30[v{i}]")
    labs.append(f'[v{i}]')
filt.append(''.join(labs)+f'concat=n={len(labs)}:v=1:a=0[vc]')
# duas camadas de sobreposicao: o grafico do Remotion e o logo em PNG por cima
cams=[]
for t in d['tracks']:
    if t['type']=='video' and t.get('flag')==2:
        for sg in t['segments']:
            cams.append((sg['render_index'], sg, real(v[sg['material_id']])))
cams.sort(key=lambda c: c[0])
cur='[vc]'; n=len(segs)
for j,(ri,sg,path) in enumerate(cams):
    t0=sg['target_timerange']['start']/1e6
    loop=['-loop','1','-t','53.9'] if path.lower().endswith('.png') else []
    ins+=loop+['-i',path]
    filt.append(f"[{n+j}:v]scale={CW}:{CH},setpts=PTS+{t0}/TB[c{j}]")
    filt.append(f"{cur}[c{j}]overlay=0:0:eof_action=pass[oc{j}]")
    cur=f'[oc{j}]'
filt.append(f"{cur}null[vo]")
n=len(segs)+len(cams)
mus=next((real(a[s['material_id']]) for t in d['tracks'] if t['type']=='audio'
          for s in t['segments'] if a[s['material_id']]['name']!='vo.wav'),None)
vol=next((s['volume'] for t in d['tracks'] if t['type']=='audio'
          for s in t['segments'] if a[s['material_id']]['name']!='vo.wav'),0.18)
src=next((s['source_timerange']['start']/1e6 for t in d['tracks'] if t['type']=='audio'
          for s in t['segments'] if a[s['material_id']]['name']!='vo.wav'),0)
ins+=['-i','preview-audio-retimado.mp3','-ss',f'{src:.3f}','-i',mus]
filt.append(f"[{n+1}:a]volume={vol},afade=t=in:st=0:d=1.2,afade=t=out:st=51.5:d=2.4[mu]")
filt.append(f"[{n}:a][mu]amix=inputs=2:normalize=0:duration=first[au]")
subprocess.run(['ffmpeg','-v','error','-y']+ins+['-filter_complex',';'.join(filt),
  '-map','[vo]','-map','[au]','-c:v','libx264','-preset','veryfast','-crf','26',
  '-pix_fmt','yuv420p','-c:a','aac','-shortest','preview-final.mp4'],check=True)
print('ok')
