import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
NAVY = (0x0A, 0x3D, 0x6B); LIMA = (0xB7, 0xE0, 0x3A)
PAPEL = (0xF4, 0xF9, 0xFD); WHITE = (255, 255, 255)
FT = os.path.expanduser('<capcut-kit>/assets/fonts/')
MED = os.path.expanduser('~/Documents/media/vd-bath/')
black = lambda s: ImageFont.truetype(FT + 'Inter-Black.otf', s)
bold  = lambda s: ImageFont.truetype(FT + 'Inter-Bold.otf', s)

SPLIT, FOOT = 900, 1724          # divisa antes/depois e topo do rodape
PLATE = (764, 1046)              # manchete cavalga a divisa, dentro do quadrado do feed
GRID = ((H - W) // 2, (H - W) // 2 + W)   # 420..1500, o que o feed mostra em 1:1


def photo(name, h):
    """Mesma janela nas duas fotos, centrada onde a limpeza mais mudou (y=0.66)."""
    im = Image.open(MED + name).convert('RGB')
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    top = max(0, min(im.height - h, round(im.height * 0.66) - h // 2))
    return im.crop((0, top, W, top + h))


def track(d, xy, text, font, fill, sp):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + sp


def tw(d, text, font, sp):
    return sum(d.textlength(c, font=font) for c in text) + sp * (len(text) - 1)


img = Image.new('RGB', (W, H), NAVY)
img.paste(photo('bath-mud.jpeg', SPLIT), (0, 0))
img.paste(photo('bath-clean.jpeg', FOOT - SPLIT), (0, SPLIT))
d = ImageDraw.Draw(img)

# manchete sobre a divisa
d.rectangle([0, PLATE[0], W, PLATE[1]], fill=NAVY)
d.rectangle([0, PLATE[0] - 5, W, PLATE[0]], fill=PAPEL)
d.rectangle([0, PLATE[1], W, PLATE[1] + 5], fill=PAPEL)
f1, f2 = black(178), bold(46)
w1 = tw(d, '3 HOURS', f1, 2)
track(d, ((W - w1) / 2, PLATE[0] + 22), '3 HOURS', f1, LIMA, 2)   # unico elemento em lima
w2 = tw(d, 'SAME BATHROOM', f2, 12)
track(d, ((W - w2) / 2, PLATE[0] + 214), 'SAME BATHROOM', f2, WHITE, 12)

# etiquetas
fl = bold(38)
for label, y in [('BEFORE', 452), ('AFTER', PLATE[1] + 40)]:
    lw = tw(d, label, fl, 8)
    d.rectangle([44, y, 44 + lw + 56, y + 74], fill=NAVY)
    track(d, (72, y + 17), label, fl, WHITE, 8)

# rodape
d.rectangle([0, FOOT, W, H], fill=NAVY)
lock = Image.open('lockup-branco.png').convert('RGBA')
lw = 600; lock = lock.resize((lw, round(lock.height * lw / lock.width)), Image.LANCZOS)
img.paste(lock, ((W - lw) // 2, FOOT + (H - FOOT - lock.height) // 2), lock)

# grava onde o CapCut exporta (padrao do dialogo) e tambem junto do material
# o CapCut exporta em ~/Movies/CapCut/<nome do draft>/ — a capa vai junto do .mov
DRAFT = 'vd-exemplo-01'
DESTINOS = [os.path.expanduser(f'~/Movies/CapCut/{DRAFT}'),
            os.path.expanduser('~/Documents/media/capas')]
grid = img.crop((0, GRID[0], W, GRID[1]))
for dest in DESTINOS:
    os.makedirs(dest, exist_ok=True)
    img.save(os.path.join(dest, f'{DRAFT}-capa.png'))
    grid.save(os.path.join(dest, f'{DRAFT}-capa-1x1.png'))
    print('gravado em', dest)
print('capa 1080x1920 + recorte 1:1; manchete em y %d..%d, quadrado do feed %d..%d'
      % (PLATE[0], PLATE[1], *GRID))
