"""Estimate how many copies of a footprint fit on the bed (true shape, rotations allowed).

Rasterizes the XY projection, dilates it by half the spacing and runs a greedy
bottom-left packer with several rotation orders. It is an estimate: Bambu
Studio's own arrange can do a bit better or worse.

usage: pack_footprint.py FILE.3mf [--bed 256 256] [--spacing 2] [--res 0.5] [--png out.png]
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw

from mesh3mf import load_all


def footprint(v, t, res):
    x0, y0 = v[:, 0].min(), v[:, 1].min()
    w = int((v[:, 0].max() - x0) / res) + 2
    h = int((v[:, 1].max() - y0) / res) + 2
    img = Image.new("1", (w, h), 0)
    d = ImageDraw.Draw(img)
    for tri in t:
        d.polygon([((v[q, 0] - x0) / res, (v[q, 1] - y0) / res) for q in tri], fill=1)
    return np.array(img, bool)


def dilate(m, px):
    m = np.pad(m, px)
    for _ in range(px):
        b = m.copy()
        b[1:] |= m[:-1]; b[:-1] |= m[1:]; b[:, 1:] |= m[:, :-1]; b[:, :-1] |= m[:, 1:]
        m = b
    return m


def pack(shapes, order, bw, bh, step):
    bed = np.zeros((bh, bw), bool)
    n = 0
    for k in order:
        sh = shapes[k]
        h, w = sh.shape
        placed = False
        for y in range(0, bh - h + 1, step):
            for x in range(0, bw - w + 1, step):
                if not (bed[y:y + h, x:x + w] & sh).any():
                    bed[y:y + h, x:x + w] |= sh
                    n += 1
                    placed = True
                    break
            if placed:
                break
        if not placed:
            break
    return n, bed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--bed", type=float, nargs=2, default=[256, 256])
    ap.add_argument("--spacing", type=float, default=2.0)
    ap.add_argument("--res", type=float, default=0.5)
    ap.add_argument("--png")
    a = ap.parse_args()

    _, v, t = load_all(a.file)[0]
    m = dilate(footprint(v, t, a.res), max(1, round(a.spacing / 2 / a.res)))
    shapes = [np.rot90(m, k) for k in range(4)]
    bw, bh = int(a.bed[0] / a.res), int(a.bed[1] / a.res)
    print(f"footprint bbox: {np.ptp(v[:,0]):.1f} × {np.ptp(v[:,1]):.1f} mm, spacing {a.spacing} mm")
    best = (0, None, None)
    for label, order in [("0°", [0]), ("90°", [1]), ("0/180", [0, 2]), ("90/270", [1, 3]), ("all", [0, 1, 2, 3])]:
        n, bed = pack(shapes, (order * 64)[:64], bw, bh, 2)
        print(f"  rotations {label:7s}: {n}")
        if n > best[0]:
            best = (n, bed, label)
    print(f"best: {best[0]} copies ({best[2]})")
    if a.png:
        Image.fromarray((best[1] * 255).astype("uint8")).save(a.png)
        print(f"layout image: {a.png}")


if __name__ == "__main__":
    main()
