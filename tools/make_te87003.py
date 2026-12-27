#!/usr/bin/env python3
"""Footprint and 3D model for the TE 87003 receptacle (MOD I, type B),
mounted reversed in a plated slot as a replacement for the 963846.

Dimensions from TE customer drawing 87003 rev. J (body, tails, beams),
slot width from the maintainer's estimate. Pad and slot sizes are
parameters below. Do not rerun over the footprint in umacore.pretty: it has
been edited in KiCad since, with other pad and slot sizes. The script stops
if the footprint exists; --overwrite replaces it.

The footprint uses the maintainer's 3D model TE_87003_Receptacle.stp
(VariCAD, source TE_87003_Receptacle.dwb). The model this script makes is an
earlier draft; it goes to its own file, so it cannot replace the other one.

Footprint only:   python3 tools/make_te87003.py
With STEP model:  uv run --no-project --python 3.12 --with cadquery \
                      python tools/make_te87003.py

Footprint axes: X = along the contact row (body 2.36 mm),
                Y = across the row (body 3.18 mm, pin's wide side).
The footprint is drawn on F as usual; on the driver board it is
flipped to B (opening towards the core board).
"""
import os, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, '..', 'kicad', 'driver_board')
NAME = 'TE_87003_Receptacle_MOD-I_PlatedSlot'
FP_PATH = os.path.join(KICAD, 'umacore.pretty', NAME + '.kicad_mod')
STEP_PATH = os.path.join(KICAD, 'umacore.3dshapes', 'TE_87003_Receptacle_draft.step')
MODEL_REF = '${KIPRJMOD}/../driver_board/umacore.3dshapes/TE_87003_Receptacle.stp'

# --- part (TE drawing 87003 rev. J) ---
BODY_X, BODY_Y = 2.36, 3.18   # cross-section, max values
BODY_H = 7.62                 # body length
T = 0.25                      # sheet thickness (estimated from section B-B)
TAIL_L, TAIL_W = 2.84, 1.02   # two tails on the walls at +-X
BEAM_W = 1.66                 # spring beam width (estimated from section B-B)
CONTACT_FROM_ENTRY = 5.33     # contact point, from the entry end
GAP = 0.25                    # beam gap at the contact, max

# --- board (estimate, to be checked on the test plate) ---
SLOT_X, SLOT_Y = 2.50, 1.00   # plated slot, finished size
PAD_X, PAD_Y = 2.90, 3.50   # pad on all layers; pitch 3.175 leaves 0.275 along X,
                              # 3.5 keeps 0.3 mm to the track next to A42
CRT_X, CRT_Y = 1.55, 2.00     # courtyard half sizes


def u():
    return str(uuid.uuid4())


def footprint():
    def line(x1, y1, x2, y2, layer, w):
        return (f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n'
                f'\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n'
                f'\t\t(layer "{layer}")\n\t\t(uuid "{u()}")\n\t)\n')

    def rect(hx, hy, layer, w):
        return (line(-hx, -hy, hx, -hy, layer, w) + line(hx, -hy, hx, hy, layer, w)
                + line(hx, hy, -hx, hy, layer, w) + line(-hx, hy, -hx, -hy, layer, w))

    def prop(name, val, y, layer, hide=False, size=1.0):
        h = '\t\t(hide yes)\n' if hide else ''
        return (f'\t(property "{name}" "{val}"\n\t\t(at 0 {y:g} 0)\n\t\t(layer "{layer}")\n{h}'
                f'\t\t(uuid "{u()}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n'
                f'\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n')

    descr = ('TE 87003 receptacle, MOD I, type B (customer drawing 87003 rev. J), '
             'mounted reversed in a plated slot, tails 2.84 x 1.02 mm. '
             f'Slot {SLOT_X:g} x {SLOT_Y:g} mm, pad {PAD_X:g} x {PAD_Y:g} mm, '
             'pitch 3.175 mm along X. Slot and pad sizes are estimates, '
             'not checked with parts yet. Place on B.')
    s = (f'(footprint "{NAME}"\n\t(version 20260206)\n\t(generator "make_te87003.py")\n'
         f'\t(layer "F.Cu")\n\t(descr "{descr}")\n\t(tags "AMP MODU MOD I receptacle 87003 slot")\n')
    s += prop('Reference', 'REF**', -2.8, 'F.SilkS', hide=True)
    s += prop('Value', 'TE 87003-2', 2.8, 'F.Fab', hide=True)
    s += prop('Datasheet', 'https://www.te.com/usa-en/product-87003-2.html', 0, 'F.Fab', hide=True)
    s += prop('Description', 'Receptacle MOD I type B, in plated slot', 0, 'F.Fab', hide=True)
    s += '\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers no)\n'
    s += rect(BODY_X / 2, BODY_Y / 2, 'F.Fab', 0.1)
    s += rect(CRT_X, CRT_Y, 'F.CrtYd', 0.05)
    s += (f'\t(fp_text user "${{REFERENCE}}"\n\t\t(at 0 0 90)\n\t\t(layer "F.Fab")\n'
          f'\t\t(uuid "{u()}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 0.5 0.5)\n'
          f'\t\t\t\t(thickness 0.08)\n\t\t\t)\n\t\t)\n\t)\n')
    s += (f'\t(pad "1" thru_hole roundrect\n\t\t(at 0 0)\n\t\t(size {PAD_X:g} {PAD_Y:g})\n'
          f'\t\t(drill oval {SLOT_X:g} {SLOT_Y:g})\n\t\t(layers "*.Cu" "*.Mask")\n'
          f'\t\t(remove_unused_layers no)\n\t\t(roundrect_rratio 0.1)\n\t\t(uuid "{u()}")\n\t)\n')
    s += '\t(embedded_fonts no)\n'
    s += (f'\t(model "{MODEL_REF}"\n\t\t(offset\n\t\t\t(xyz 0 0 -1.6)\n\t\t)\n'
          f'\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 -180 0)\n\t\t)\n\t)\n)\n')
    with open(FP_PATH, 'w') as f:
        f.write(s)
    print('footprint:', os.path.normpath(FP_PATH))


def model():
    import cadquery as cq
    ro, ri = 0.45, 0.45 - T
    # body: rounded rectangular tube, board surface at z=0, entry at the top
    body = (cq.Workplane('XY').rect(BODY_X, BODY_Y).extrude(BODY_H)
            .edges('|Z').fillet(ro))
    inner = (cq.Workplane('XY').rect(BODY_X - 2 * T, BODY_Y - 2 * T).extrude(BODY_H)
             .edges('|Z').fillet(ri))
    body = body.cut(inner)
    xw = BODY_X / 2            # outer face of the beam walls
    xi = xw - T                # inner face
    zc = BODY_H - CONTACT_FROM_ENTRY
    z_root, z_tip = BODY_H - 1.27, zc - 0.85
    for sx in (1, -1):
        # window in the wall the beam is stamped from
        win = (cq.Workplane('XY').box(T * 1.2, BEAM_W + 0.1, z_root - z_tip + 0.1)
               .translate((sx * (xi + T / 2), 0, (z_root + z_tip) / 2)))
        body = body.cut(win)
        # beam: from the wall at the root, inwards to the contact, lead-out at the tip
        pts = [(xi, z_root + 0.25), (GAP / 2, zc), (GAP / 2 + 0.28, z_tip),
               (GAP / 2 + 0.28 + 0.263, z_tip), (GAP / 2 + 0.26, zc), (xw, z_root + 0.25)]
        pts = [(sx * x, z) for x, z in pts]
        beam = cq.Workplane('XZ').polyline(pts).close().extrude(BEAM_W / 2, both=True)
        body = body.union(beam)
        # straight solder tail through the board
        tail = (cq.Workplane('XY').box(T, TAIL_W, TAIL_L)
                .translate((sx * (xi + T / 2), 0, -TAIL_L / 2)))
        body = body.union(tail)
    os.makedirs(os.path.dirname(STEP_PATH), exist_ok=True)
    assy = cq.Assembly()
    assy.add(body, name='TE_87003', color=cq.Color(0.82, 0.82, 0.84))
    assy.export(STEP_PATH)
    print('model:', os.path.normpath(STEP_PATH))


if __name__ == '__main__':
    if os.path.exists(FP_PATH) and '--overwrite' not in sys.argv:
        sys.exit(f'{os.path.normpath(FP_PATH)} exists and has been edited by hand in KiCad '
                 '(other pad and slot sizes). Nothing written. --overwrite replaces it.')
    footprint()
    try:
        import cadquery  # noqa: F401
    except ImportError:
        print('cadquery not found, STEP not written (see docstring)')
    else:
        model()
