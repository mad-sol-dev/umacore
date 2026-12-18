#!/usr/bin/env python3
"""Rectify a flatbed scan of a board to true scale with a perspective transform.

Four corners of a rectangular reference (usually the main board outline) are given in
scan pixels; they are mapped onto a rectangle of the given size in millimetres. The
output keeps a margin around the rectangle and can extend above it (e.g. for an edge
connector tab).

Why a perspective transform and not a scale: a board lying above the glass (pins
underneath) is imaged smaller across the scan line than along it, and slightly
trapezoidal if it is not parallel to the glass.

Example (core board, solder side, scan 2026-12-18; corners found by Claude from the
board edges, outline measured by the maintainer):

    python3 rectify_scan.py core_board_bottom.png core_board_bottom_rect.png \
        --corners 96.04,691.76 6801.49,654.50 6835.13,7852.70 95.88,7883.56 \
        --size 152.71 152.54 --top 10.15 --margin 3 --dpi 1200
"""
import argparse

import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scan")
    ap.add_argument("out")
    ap.add_argument("--corners", nargs=4, required=True,
                    help="x,y in scan pixels: top-left top-right bottom-right bottom-left")
    ap.add_argument("--size", nargs=2, type=float, required=True, metavar=("W", "H"),
                    help="rectangle size in mm")
    ap.add_argument("--top", type=float, default=0.0, help="extra mm above the rectangle")
    ap.add_argument("--margin", type=float, default=3.0, help="margin in mm on all sides")
    ap.add_argument("--dpi", type=float, default=1200.0, help="output resolution")
    a = ap.parse_args()

    k = a.dpi / 25.4
    src = np.float32([[float(v) for v in c.split(",")] for c in a.corners])
    w, h = a.size
    x0, y0 = a.margin * k, (a.margin + a.top) * k
    dst = np.float32([[x0, y0], [x0 + w * k, y0], [x0 + w * k, y0 + h * k], [x0, y0 + h * k]])
    M = cv2.getPerspectiveTransform(src, dst)
    size = (int(round((w + 2 * a.margin) * k)), int(round((h + a.top + 2 * a.margin) * k)))
    img = cv2.imread(a.scan, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"cannot read {a.scan}")
    out = cv2.warpPerspective(img, M, size, flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    Image.fromarray(out[..., ::-1]).save(a.out, dpi=(a.dpi, a.dpi), compress_level=3)
    print(f"{a.out}: {size[0]} x {size[1]} px, {a.dpi:g} dpi")


if __name__ == "__main__":
    main()
