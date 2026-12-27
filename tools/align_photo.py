#!/usr/bin/env python3
"""
align_photo.py - puts a hand-held photo of the driver board under the traced copper.

Takes photos/driver_board_top_cleaned.jpg (the maintainer's photo of the component side) and writes
docs/net_highlight/driver_board_parts.jpg, a background of the page docs/module_nets.html, in the
coordinates of the KiCad board (PX pixels per mm, the rectangle VIEW). Where the board lies on the
KiCad sheet does not matter: everything is counted from the upper left corner of its outline.

1. Perspective: from the four mounting holes, read off the photo by Claude.
2. Lens: a smooth correction (second order plus one radial term), fitted so that the bright front
   tracks in the photo fall on the F.Cu tracks of the board. The holes hold the corners, where there
   are few tracks; their places are read off the reference image on User.2, which the maintainer
   aligned in KiCad (the holes drawn in KiCad are up to 1.3 mm beside those).

The page only needs a background, no measuring picture: parts stand above the board and lean
outwards. Nothing in the KiCad project is changed. Needs numpy and Pillow.

Usage:  python3 tools/align_photo.py [--check overlay.jpg]

Written by Claude (Anthropic).
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net_highlight import REPO, arc_points, load   # noqa: E402

BOARD = "kicad/driver_board/driver_board.kicad_pcb"
PHOTO = "photos/driver_board_top_cleaned.jpg"
OUT = "docs/net_highlight/driver_board_parts.jpg"
# Places on the board are in mm, as read off when the outline had its upper left corner at CORNER.
CORNER = (0.8915, 1.437365)
VIEW = (0.0, 0.5, 154.0, 154.0)     # x, y, width, height; net_highlight.py has the same rectangle, counted from the corner
PX = 14                             # pixels per mm
# mounting holes H1, H2, H4, H3: place in the photo (pixels) and on the board (mm, from User.2)
HOLES_PHOTO = [(223.0, 2607.7), (168.3, 161.3), (2600.7, 133.7), (2648.3, 2537.3)]
HOLES_BOARD = [(6.49, 5.63), (148.12, 5.29), (148.43, 150.00), (6.52, 149.60)]


def homography(src, dst):
    a, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    return np.linalg.solve(np.array(a, float), np.array(b, float))


def project(h, p):
    w = h[6] * p[:, 0] + h[7] * p[:, 1] + 1
    return np.stack([(h[0] * p[:, 0] + h[1] * p[:, 1] + h[2]) / w, (h[3] * p[:, 0] + h[4] * p[:, 1] + h[5]) / w], 1)


def terms(p):
    """Rows of the linear model for dx and dy: 6 + 6 second order terms, one common radial term."""
    x, y = (p[:, 0] - 77) / 77, (p[:, 1] - 77) / 77
    z, r = np.zeros_like(x), x * x + y * y
    q = [z + 1, x, y, x * x, x * y, y * y]
    return np.stack(q + [z] * 6 + [r * x], 1), np.stack([z] * 6 + q + [r * y], 1)


def shift(p, c):
    a, b = terms(p)
    return np.stack([a @ c, b @ c], 1)


def front_points(nets, step=0.25):
    """Points along the front tracks (wide ones left out: they have no clear middle)."""
    out = []
    for e in nets.values():
        for kind, a, m, b, w, lay in e["raw"]["tracks"]:
            if lay != "F.Cu" or w > 1.0:
                continue
            q = arc_points(a, m, b, 8) if kind == "arc" else [a, b]
            for (x0, y0), (x1, y1) in zip(q, q[1:]):
                n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
                out += [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n) for t in range(n)]
    return np.array(out)


def fit(gray, h, pts):
    """Correction in mm, found in three passes with a smaller and smaller search."""
    size = gray.shape
    rng = np.random.default_rng(1)
    holes, coef = np.array(HOLES_BOARD), np.zeros(13)
    for reach, step, cell in ((1.4, 0.14, 20), (0.5, 0.07, 18), (0.3, 0.05, 18)):
        base, seen = pts + shift(pts, coef), []
        s = np.arange(-reach, reach + 0.01, step)
        dx, dy = (g.ravel() for g in np.meshgrid(s, s))
        for cx in np.arange(8, 150, cell / 2):
            for cy in np.arange(8, 150, cell / 2):
                near = np.flatnonzero((abs(pts[:, 0] - cx) < cell / 2) & (abs(pts[:, 1] - cy) < cell / 2))
                if len(near) < 120:
                    continue
                q = base[rng.choice(near, min(len(near), 300), False)]
                xy = np.stack([(q[:, :1] + dx).ravel(), (q[:, 1:] + dy).ravel()], 1)
                uv = project(h, xy).astype(int)
                v = gray[uv[:, 1].clip(0, size[0] - 1), uv[:, 0].clip(0, size[1] - 1)].reshape(len(q), -1).mean(0)
                i = v.argmax()
                if v[i] > 5 and max(abs(dx[i]), abs(dy[i])) < reach - step / 2:
                    seen.append((cx, cy, dx[i], dy[i]))
        o = np.array(seen)
        want = np.vstack([shift(o[:, :2], coef) + o[:, 2:], np.zeros((4, 2))])
        a, b = terms(np.vstack([o[:, :2], holes]))
        fixed = np.r_[np.zeros(len(o), bool), np.ones(4, bool)]
        w = np.where(fixed, 4.0, 1.0)
        for _ in range(20):          # places that found the wrong track lose their weight
            coef = np.linalg.lstsq(np.vstack([a * w[:, None], b * w[:, None]]), np.r_[want[:, 0] * w, want[:, 1] * w], rcond=None)[0]
            r = np.hypot(*(want - np.stack([a @ coef, b @ coef], 1)).T)
            w = np.where(fixed, 4.0, (r < 0.6) / np.sqrt(np.maximum(r, 0.05)))
        good = r[:-4][r[:-4] < 0.6]
        print(f"search {reach} mm: {len(good)} of {len(o)} places used, median error {np.median(good):.2f} mm, "
              f"at the holes {', '.join(f'{v:.2f}' for v in r[-4:])} mm")
    return coef


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", help="also write the picture with the front copper and the pads drawn on it")
    ap.add_argument("--quality", type=int, default=78)
    a = ap.parse_args()
    _root, _copper, nets, _pins, outline = load(os.path.join(REPO, BOARD))
    off = (CORNER[0] - outline[0], CORNER[1] - outline[1])      # from the KiCad sheet to the places above
    outline = [v + off[i % 2] for i, v in enumerate(outline)]
    photo = ImageOps.exif_transpose(Image.open(os.path.join(REPO, PHOTO))).convert("RGB")
    g = photo.convert("L")
    gray = np.clip(np.asarray(g, float) - np.asarray(g.filter(ImageFilter.GaussianBlur(14)), float), -30, 30)
    h = homography(HOLES_BOARD, HOLES_PHOTO)
    coef = fit(gray, h, front_points(nets) + off)

    w, ht = round(VIEW[2] * PX), round(VIEW[3] * PX)
    yy, xx = np.mgrid[0:ht, 0:w]
    mm = np.stack([(xx.ravel() + 0.5) / PX + VIEW[0], (yy.ravel() + 0.5) / PX + VIEW[1]], 1)
    uv = project(h, mm + shift(mm, coef))
    src = np.asarray(photo, np.float32)
    x, y = uv[:, 0].clip(0, photo.width - 1.01), uv[:, 1].clip(0, photo.height - 1.01)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    out = (src[y0, x0] * (1 - fx) + src[y0, x0 + 1] * fx) * (1 - fy) + (src[y0 + 1, x0] * (1 - fx) + src[y0 + 1, x0 + 1] * fx) * fy
    outside = (mm[:, 0] < outline[0]) | (mm[:, 0] > outline[2]) | (mm[:, 1] < outline[1]) | (mm[:, 1] > outline[3])
    out[outside] = (12, 13, 14)
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8).reshape(ht, w, 3))
    dst = os.path.join(REPO, OUT)
    im.save(dst, "JPEG", quality=a.quality, optimize=True, progressive=True)
    print(f"wrote {OUT} ({w}x{ht}, {os.path.getsize(dst) // 1024} kB)")

    if a.check:
        d = ImageDraw.Draw(im)
        at = lambda p: ((p[0] + off[0] - VIEW[0]) * PX, (p[1] + off[1] - VIEW[1]) * PX)   # noqa: E731
        for e in nets.values():
            for kind, p, m, q, _w, lay in e["raw"]["tracks"]:
                if lay == "F.Cu":
                    d.line([at(t) for t in (arc_points(p, m, q, 8) if kind == "arc" else [p, q])], fill=(255, 40, 40), width=2)
            for p in e["raw"]["pads"]:
                c, r = at(p.c), min(p.w, p.h) / 2 * PX
                d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(255, 230, 0), width=2)
        im.save(a.check, quality=88)
        print("wrote", a.check)


if __name__ == "__main__":
    main()
