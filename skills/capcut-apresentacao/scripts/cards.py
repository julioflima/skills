"""Topic cards for stretches without slides: photo on the right, title + bullets on the left,
one image per bullet state (bullet 1, then 1-2, then 1-2-3) so they appear as the subject comes up.

  python cards.py --spec cards.json --out-dir CARDS [--logo LOGO.png] [--font-dir DIR]
cards.json: [{"title": "...", "bullets": ["...", "..."], "photos": ["a.jpg", "b.jpg", ...]}, ...]
            (one photo per bullet state; reuse is allowed but avoid repeating across cards)
Writes CARDS/card{i}_{j}.jpg already framed by compose.frame(); you time them on the timeline
at the moments each bullet is spoken (word timestamps).
"""
import argparse, json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C

ap = argparse.ArgumentParser()
ap.add_argument('--spec', required=True); ap.add_argument('--out-dir', required=True)
ap.add_argument('--logo'); ap.add_argument('--font-dir', default=os.path.expanduser('~/projects/capcut-kit/assets/fonts'))
a = ap.parse_args()
C.LOGO = a.logo
F = a.font_dir.rstrip('/') + '/'
WHITE, PW = (255, 255, 255), 700


def photo_right(img):
    img = img.convert('RGB'); BW, BH = C.BW, C.BH; r = img.width / img.height
    cover = img.resize((BW, int(BW / r)) if r < BW / BH else (int(BH * r), BH), Image.LANCZOS)
    cover = cover.crop(((cover.width - BW) // 2, (cover.height - BH) // 2, (cover.width - BW) // 2 + BW, (cover.height - BH) // 2 + BH))
    out = Image.blend(cover.filter(ImageFilter.GaussianBlur(40)), Image.new('RGB', (BW, BH)), 0.45)
    fw = min(BW - PW, int(BH * r)); fh = int(fw / r)
    if fh > BH:
        fh = BH; fw = int(BH * r)
    out.paste(img.resize((fw, fh), Image.LANCZOS), (BW - fw - (BW - PW - fw) // 2, (BH - fh) // 2))
    return out


def card(photo, title, bullets):
    base = photo_right(Image.open(photo))
    ov = Image.new('RGBA', base.size, (0, 0, 0, 0))
    g = Image.new('L', (PW + 260, 1), 0)
    for x in range(PW + 260):
        g.putpixel((x, 0), int(235 * min(1, max(0, (PW + 260 - x) / 260))))
    ov.paste(Image.new('RGBA', (PW + 260, base.height), (8, 8, 8, 255)), (0, 0), g.resize((PW + 260, base.height)))
    d = ImageDraw.Draw(ov)
    ft, fb = ImageFont.truetype(F + 'Inter-Bold.otf', 54), ImageFont.truetype(F + 'Inter-Regular.otf', 36)

    def wrap(text, font, width):
        lines = ['']
        for w in text.split():
            t = (lines[-1] + ' ' + w).strip()
            if d.textlength(t, font=font) > width and lines[-1]:
                lines.append(w)
            else:
                lines[-1] = t
        return lines
    y = 120
    d.rectangle((70, y - 30, 150, y - 24), fill=C.ACCENT)
    for ln in wrap(title, ft, PW - 120):
        d.text((70, y), ln, font=ft, fill=C.ACCENT); y += 66
    y += 34
    for b in bullets:
        d.ellipse((72, y + 14, 88, y + 30), fill=C.ACCENT)
        for ln in wrap(b, fb, PW - 160):
            d.text((110, y), ln, font=fb, fill=WHITE); y += 48
        y += 22
    out = base.convert('RGBA'); out.alpha_composite(ov)
    return out.convert('RGB')


os.makedirs(a.out_dir, exist_ok=True)
for i, c in enumerate(json.load(open(a.spec))):
    for j in range(len(c['bullets'])):
        tmp = os.path.join(a.out_dir, f'_raw{i}_{j}.png')
        card(c['photos'][j % len(c['photos'])], c['title'], c['bullets'][:j + 1]).save(tmp)
        C.frame(tmp, os.path.join(a.out_dir, f'card{i}_{j}.jpg'))
        os.remove(tmp)
print('cards written to', a.out_dir)
