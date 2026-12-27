#!/usr/bin/env python3
"""schematic_svg.py - both schematics as SVG for the docs, whole and by block.

    python3 tools/schematic_svg.py            write docs/schematics/*.svg
    python3 tools/schematic_svg.py OUTDIR     write them somewhere else

kicad-cli exports the whole sheet, about 6 MB of single strokes. This script joins the
strokes of each text and symbol, cuts out the area it needs and writes one small file per
picture. A block is found by its heading: the frame in the schematic that has this text in
its upper left corner. So blocks may move and grow, but renaming a heading means changing
BLOCKS below.

The files are SCALE pixels per mm wide, large enough to read the net names. The docs show the
blocks in a box that scrolls sideways.

Written by Claude (Anthropic) for the maintainer.
"""
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCALE = 5       # pixels per mm in the written files
MARGIN = 2      # mm around a frame

# board: {heading of the block: (file name, text above which the picture ends or None)}
BLOCKS = {
    'driver_board': {
        'X lines': ('x_lines', None),
        'Cycle window and strobe enable': ('cycle_window', None),
        'Read': ('read', None),
        'Write': ('write', None),
        'End of the cycle': ('cycle_end', None),
    },
    'core_board': {
        'Data path: ten bits, one row per bit': ('data_path', 'BIT 2'),
        'Control logic (IC1 to IC5)': ('control_logic', None),
        'Supplies, filters and drive voltage': ('supplies', None),
    },
}
NUM = r'-?\d+(?:\.\d+)?'


def frames_and_texts(sch):
    """Rectangles (x0, y0, x1, y1) and texts {text: (x, y)} drawn on the sheet itself."""
    src = sch.read_text(encoding='utf-8')
    frames = []
    for m in re.finditer(r'\n\t\(rectangle\n(.*?)\n\t\)', src, re.S):
        xy = [float(v) for p in re.findall(rf'\((?:start|end) ({NUM}) ({NUM})\)', m[1]) for v in p]
        frames.append((min(xy[0::2]), min(xy[1::2]), max(xy[0::2]), max(xy[1::2])))
    texts = {}
    for m in re.finditer(rf'\n\t\(text "(.*?)"\n.*?\(at ({NUM}) ({NUM})', src, re.S):
        texts[m[1]] = (float(m[2]), float(m[3]))
    return frames, texts


def tag(e):
    return e.tag.split('}')[-1]


def bbox(e):
    """Bounding box of a drawn element (arcs by their end points)."""
    if tag(e) == 'rect':
        x, y, w, h = (float(e.get(k)) for k in ('x', 'y', 'width', 'height'))
        return x, y, x + w, y + h
    if tag(e) == 'circle':
        x, y, r = (float(e.get(k)) for k in ('cx', 'cy', 'r'))
        return x - r, y - r, x + r, y + r
    if tag(e) == 'text':
        x, y = float(e.get('x')), float(e.get('y'))
        return x, y, x, y
    xs, ys = [], []
    for cmd, args in re.findall(r'([MLA])([^MLAZ]*)', e.get('d')):
        v = [float(n) for n in re.findall(NUM, args)]
        xs.append(v[-2]), ys.append(v[-1])
    return min(xs), min(ys), max(xs), max(ys)


def short(text):
    """Two decimals (0.01 mm) are plenty, and no line breaks."""
    text = re.sub(r'-?\d+\.\d+', lambda m: f'{float(m[0]):.2f}'.rstrip('0').rstrip('.'), text)
    return re.sub(r'\s+', ' ', text).strip()


def write(root, area, title, out):
    x0, y0, x1, y1 = area
    styles = {}

    def cls(style):
        style = short(style).replace('; ', ';').replace(': ', ':').rstrip(';')
        return styles.setdefault(style, f's{len(styles)}')

    def inside(e):
        a, b, c, d = bbox(e)
        return c >= x0 and a <= x1 and d >= y0 and b <= y1

    def walk(e):
        parts, strokes = [], []

        def flush():
            if strokes:
                d, last = '', None
                for start, end in strokes:      # a stroke that goes on from the last one needs no new M
                    d += f'L{end}' if start == last else f'M{start}L{end}'
                    last = end
                parts.append(f'<path d="{d}"/>')
                strokes.clear()
        for c in e:
            t = tag(c)
            if t in ('title', 'desc'):
                continue
            if t == 'g':
                body = walk(c)
                if body:
                    flush()
                    if c.get('style'):
                        parts.append(f'<g class="{cls(c.get("style"))}">{body}</g>')
                    elif c.get('transform') and not c.get('transform').startswith('translate(0 0)'):
                        parts.append(f'<g transform="{short(c.get("transform"))}">{body}</g>')
                    else:
                        parts.append(body)
                continue
            if t == 'rect' and float(c.get('width')) >= full_width - 1:
                continue            # background of the sheet, drawn again below
            if not inside(c):
                continue
            if t == 'path' and not c.get('style') and re.fullmatch(r'\s*M[^MLAZ]*L[^MLAZ]*', c.get('d')):
                strokes.append([p.strip() for p in short(c.get('d')).lstrip('M').split('L')])
                continue
            flush()
            attrs = ''.join(
                f' class="{cls(v)}"' if k == 'style' else f' {k}="{short(v)}"' for k, v in c.attrib.items())
            text = (c.text or '').replace('&', '&amp;').replace('<', '&lt;') if t == 'text' else ''
            parts.append(f'<{t}{attrs}>{text}</{t}>' if text else f'<{t}{attrs}/>')
        flush()
        return '\n'.join(parts)

    full_width = float(root.get('viewBox').split()[2])
    body = walk(root)
    css = '\n'.join(f'.{name}{{{style}}}' for style, name in styles.items())
    w, h = x1 - x0, y1 - y0
    out.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * SCALE:.0f}" height="{h * SCALE:.0f}" '
        f'viewBox="{x0:.2f} {y0:.2f} {w:.2f} {h:.2f}">\n<title>{title}</title>\n<style>\n{css}\n</style>\n'
        f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{w:.2f}" height="{h:.2f}" fill="#F5F4EF"/>\n{body}\n</svg>\n',
        encoding='utf-8')
    print(f'{out.name}: {w * SCALE:.0f} x {h * SCALE:.0f} px, {out.stat().st_size // 1024} KB')


def main():
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'docs' / 'schematics'
    outdir.mkdir(parents=True, exist_ok=True)
    for board, blocks in BLOCKS.items():
        sch = ROOT / 'kicad' / board / f'{board}.kicad_sch'
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['kicad-cli', 'sch', 'export', 'svg', '--exclude-drawing-sheet', '-o', tmp, str(sch)],
                           check=True, stdout=subprocess.DEVNULL)
            root = ET.parse(Path(tmp) / f'{board}.svg').getroot()
        frames, texts = frames_and_texts(sch)
        name = board.replace('_', ' ')
        whole = (min(f[0] for f in frames) - MARGIN, min(f[1] for f in frames) - MARGIN,
                 max(f[2] for f in frames) + MARGIN, max(f[3] for f in frames) + MARGIN)
        write(root, whole, f'UMACORE {name}, schematic', outdir / f'{board}.svg')
        for heading, (slug, until) in blocks.items():
            if heading not in texts or (until and until not in texts):
                sys.exit(f'{sch.name}: heading "{heading}" or text "{until}" not found, see BLOCKS')
            x, y = texts[heading]
            hit = [f for f in frames if f[0] <= x <= f[0] + 10 and f[1] <= y <= f[1] + 10]
            if len(hit) != 1:
                sys.exit(f'{sch.name}: no single frame around the heading "{heading}"')
            a, b, c, d = hit[0]
            if until:
                d = texts[until][1] - 12 - MARGIN     # clear of the part names of that row
            write(root, (a - MARGIN, b - MARGIN, c + MARGIN, d + MARGIN),
                  f'UMACORE {name}, {heading}', outdir / f'{board}_{slug}.svg')


if __name__ == '__main__':
    main()
