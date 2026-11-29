"""'Suspended' frame: a slide/photo floating as a rounded card with border and shadow, bottom band
left free for captions, bottom-right corner reserved for the presenter circle.

  python compose.py [--logo LOGO.png] SRC OUT [SRC OUT ...]
Import and call frame(src, out) / card(img) from other scripts. Tweak the constants for a brand.
"""
import argparse
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
BX, BY, BW, BH = 70, 40, 1440, 810        # floating card
RAD, BORDER = 26, 4
ACCENT = (201, 163, 92)                    # border colour
BG = (11, 11, 11)
GLOW = (110, 82, 36)
LOGO = None                                # set by --logo or by the caller


def background():
    im = Image.new('RGB', (W, H), BG)
    g = Image.new('L', (W, H), 0)
    ImageDraw.Draw(g).ellipse((-300, -500, 1500, 700), fill=55)
    im.paste(Image.new('RGB', (W, H), GLOW), (0, 0), g.filter(ImageFilter.GaussianBlur(220)))
    if LOGO:
        l = Image.open(LOGO).convert('RGBA'); l = l.resize((300, int(l.height * 300 / l.width)))
        im.paste(l, (1570, 60), l)
    return im


def card(img):
    """Fit a slide (16:9) or a photo (any ratio: blurred cover + contained) into BWxBH."""
    img = img.convert('RGB'); r = img.width / img.height
    if abs(r - BW / BH) < 0.02:
        return img.resize((BW, BH), Image.LANCZOS)
    cover = img.resize((BW, int(BW / r)) if r < BW / BH else (int(BH * r), BH), Image.LANCZOS)
    cover = cover.crop(((cover.width - BW) // 2, (cover.height - BH) // 2,
                        (cover.width - BW) // 2 + BW, (cover.height - BH) // 2 + BH))
    out = Image.blend(cover.filter(ImageFilter.GaussianBlur(40)), Image.new('RGB', (BW, BH)), 0.35)
    fit = img.resize((int(BH * r), BH) if r < BW / BH else (BW, int(BW / r)), Image.LANCZOS)
    out.paste(fit, ((BW - fit.width) // 2, (BH - fit.height) // 2))
    return out


def frame(src, out):
    im = background(); d = ImageDraw.Draw(im)
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((BX + 10, BY + 18, BX + BW + 10, BY + BH + 18), RAD, fill=160)
    im.paste(Image.new('RGB', (W, H)), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    d.rounded_rectangle((BX - BORDER, BY - BORDER, BX + BW + BORDER, BY + BH + BORDER), RAD + BORDER, fill=ACCENT)
    m = Image.new('L', (BW, BH), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, BW - 1, BH - 1), RAD, fill=255)
    im.paste(card(Image.open(src)), (BX, BY), m)
    im.save(out, quality=92)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--logo'); ap.add_argument('pairs', nargs='+')
    a = ap.parse_args(); LOGO = a.logo
    for s, o in zip(a.pairs[::2], a.pairs[1::2]):
        frame(s, o)
    print(len(a.pairs) // 2, 'frames')
