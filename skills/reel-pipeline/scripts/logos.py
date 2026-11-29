import numpy as np, subprocess
ID='~/clientes/acme-cleaning/identidade/'

def rgba(path,w=None,h=None):
    vf=['-vf',f'scale={w}:{h}'] if w else []
    raw=subprocess.run(['ffmpeg','-v','error','-i',path]+vf+['-f','rawvideo','-pix_fmt','rgba','-'],
                       capture_output=True,check=True).stdout
    if w is None:
        import json
        d=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v',
            '-show_entries','stream=width,height','-of','json',path]))['streams'][0]
        w,h=d['width'],d['height']
    return np.frombuffer(raw,np.uint8).reshape(h,w,4).astype(np.float32)

def bbox(a):
    ys,xs=np.nonzero(a[...,3]>2)
    return ys.min(),ys.max()+1,xs.min(),xs.max()+1

def put(dst,src,x,y):
    h,w,_=src.shape; a=src[...,3:]/255.0
    dst[y:y+h,x:x+w,:3]=src[...,:3]*a+dst[y:y+h,x:x+w,:3]*(1-a)
    dst[y:y+h,x:x+w,3:]=np.clip(src[...,3:]+dst[y:y+h,x:x+w,3:]*(1-a),0,255)

def save(a,path):
    h,w,_=a.shape
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}',
                    '-i','-','-frames:v','1',path],input=np.clip(a,0,255).astype(np.uint8).tobytes(),check=True)

def resize(a,w,h):
    save(a,'_tmp.png'); return rgba('_tmp.png',w,h)

lock=rgba(ID+'logo-branco.png')
sym  = lock[20:212]; sym = sym[:, bbox(sym)[2]:bbox(sym)[3]]      # simbolo branco
name = lock[418:483]; name = name[:, bbox(name)[2]:bbox(name)[3]] # ACME CLEANING
atl  = lock[506:538]; atl  = atl[:,  bbox(atl)[2]:bbox(atl)[3]]   # CIDADE . UF
# o ativo da marca traz essa linha a 85% de opacidade; sobre foto clara ela some.
# Levo para 100% — e a unica alavanca de legibilidade que nao adiciona fundo.
atl[..., 3] = np.clip(atl[..., 3] / 0.85, 0, 255)
print('simbolo',sym.shape,'nome',name.shape,'atlanta',atl.shape)

# lockup horizontal branco, no layout do logo-branco-horizontal.svg
SH=132
sym_s=resize(sym,round(sym.shape[1]*SH/sym.shape[0]),SH)
NW=560; name_s=resize(name,NW,round(name.shape[0]*NW/name.shape[1]))
AW=round(NW*0.53); atl_s=resize(atl,AW,round(atl.shape[0]*AW/atl.shape[1]))
gap=34
W=sym_s.shape[1]+gap+NW; H=SH
out=np.zeros((H,W,4),np.float32)
put(out,sym_s,0,0)
tx=sym_s.shape[1]+gap
put(out,name_s,tx,int(H*0.30))
put(out,atl_s,tx+2,int(H*0.30)+name_s.shape[0]+12)
save(out,'lockup-branco.png')
print('lockup-branco.png',out.shape)

# camadas do tamanho do canvas: entram no CapCut em escala 1.0, sem risco de deformar
for out_name, src, wpx, margin in [('simbolo-bottom.png', ID+'simbolo.png', 168, 74),
                                   ('lockup-bottom.png', 'lockup-branco.png', 660, 78)]:
    a = rgba(src)
    hpx = round(a.shape[0]*wpx/a.shape[1])
    a = resize(a, wpx, hpx)
    canvas = np.zeros((1920,1080,4), np.float32)
    put(canvas, a, (1080-wpx)//2, 1920-margin-hpx)
    save(canvas, out_name)
    print(out_name, wpx, 'x', hpx)
