# Core board

[← Overview](../README.md)

Written by Claude from the maintainer's photos, notes and part readings. Who did what: see [How this came about](../README.md#how-this-came-about).

<img src="../photos/module_overview.jpg" width="700" alt="Core plane with the shield removed">

*Core plane with the shield removed, diode matrices left and right.*

## Part numbers

| Item | Value |
|---|---|
| Top copper | 256-0230-00 REV (letter handwritten, possibly "W"), 184-0109-01 REV B (`photos/256-0230-00REV.jpg`) |
| Bottom copper | 184-0109-00 REV (B, D or 0, not clearly legible), 050-0320-00 REV 00F |
| Printed | 256-0230-00 REV 001 |

## Parts

Besides the core plane and the diode matrices the core board carries its own electronics, placed in KiCad (see [Tracing](#tracing)). The markings below were read off the parts by the maintainer, the assumed functions are Claude's reading. Of the resistors and capacitors only C3 and L2 are listed so far.

| Ref | Marking | Part | Assumed function |
|---|---|---|---|
| IC6, IC8, IC9, IC11, IC12 | SN7524N | 5 × dual sense amplifier | reading the cores |
| IC21–IC30 | SN75453BP on the one legible part, the rest hard to read | 10 × 8-pin, dual peripheral driver | probably the inhibit drivers |
| IC13, IC14, IC16, IC17 | SN74H74N | dual D flip-flop | probably the data register |
| IC18, IC19, IC20 | SN74H01N (IC18 not certain) | quad NAND, open collector | logic |
| IC2, IC7, IC10 | ITT 74H04N (IC2, IC10), TI SN74H04N (IC7) | hex inverter | logic |
| IC4 | SN7404N | hex inverter | logic |
| IC3 | SN74H10N (read as "SN74H010N", not certain) | triple 3-input NAND | logic |
| IC5 | SN74121N (as far as legible) | monoflop | timing, perhaps the sense strobe |
| IC1 | "9H00/74H00", second line "PC F 73" (*read* by the maintainer from the photo) | 74H00, quad NAND | logic |
| IC15 | TI SN74H74N | dual D flip-flop | probably the data register, with IC13, IC14, IC16, IC17 (*assumed*) |
| IC31 | "LM30?" plus "33…4", partly hidden behind a capacitor; 8-pin round metal can | LM30x, last digit not read | not known yet |
| — | 2N1132 | PNP transistor, round metal can | not known yet |
| Q3 | Motorola, "339" (rest of the marking not read), "4919"; plastic package smaller than TO-220, screwed down | power transistor | not known yet |
| RT1 | no marking found; silkscreen "RT1" | barrel-shaped body with radial leads, lead pitch about 2.5 mm (pitch *measured* by the maintainer), lying at the top edge of the core plane; two tinned tracks run from it to the right, towards IC31 (*read* by the maintainer) | presumably an NTC for temperature compensation (*assumed*) |
| C3 | "47 ±5%", second line partly hidden; dipped mica, 500 V (*read* by the maintainer) | mica capacitor, 47 pF ±5 % (pF from the usual mica marking, *assumed*) | not known yet |
| L2 | silkscreen "L2"; green cylindrical body without colour bands | presumably a 0 Ω link, judged by the shape (the maintainer's assumption, not measured) | link |
| J1–J20, Jx | — | via jumpers, ring 1.63 mm and drilled-out hole 0.8 mm (*measured* by the maintainer); in some the plating is drilled out, which separates the two sides (*read* by the maintainer): drilled J2, J4, J5, J7, J9, J11, J13, J15, J17, J19; plated J1, J3, J6, J8, J10, J12, J14, J16, J18, J20, Jx | presumably option links, set at the factory (*assumed*) |

## Connections

The core board carries the card-edge connector to the backplane. The driver board is connected through 73 stiff, hammer-head shaped pins staked into the core board (about 0.84 × 1.65 mm, pitch 3.175 mm, measured by the maintainer), which go into AMP MODU I spring contacts on the driver board. Pin and mounting hole positions: [driver board, connections to the core board](driver_board.md#connections-to-the-core-board).

## Core plane wire ends

Along the top edge of the core plane the silkscreen names the wire ends I0–I9 and S0–S9 (*read* by the maintainer). Each label stands under a pair of pads. The I pairs are round pads with a "+" printed over the right pad of each pair (*read* by the maintainer); the S pairs are pads at the resistor rows RN1–RN3. Claude's reading: I = inhibit, S = sense, each label one winding with its two ends (*assumed*).

Which label belongs to which pads was read by Claude from a screenshot of the scan with the labels. Pad positions are KiCad coordinates on the component side, y ≈ 110.8 mm.

| Labels, left to right | Pads | Source |
|---|---|---|
| I9, I8 | round pads at x 16.7 + 18.8, 20.8 + 22.5 | *assumed* |
| S9, S8, S7, S6 | RN3 pins 2+3, 4+5, 7+8, 9+10 | *assumed* |
| I7, I6, I5, I4 | round pads at x 56.0 + 58.0, 60.1 + 61.8, 63.8 + 65.8, 67.8 + 69.6 | *assumed* |
| S5, S4, S3, S2 | RN2 pins 2+3, 4+5, 7+8, 9+10 | *assumed* |
| I3, I2, I1, I0 | round pads at x 102.5 + 104.5, 106.5 + 108.3, 110.3 + 112.3, 114.3 + 116.0 | *assumed* |
| S1, S0 | RN1 pins 2+3, 4+5 | *assumed* |

In KiCad the solder pads of these wire ends are named after the labels: `WI0N`/`WI0P` … `WI9N`/`WI9P` for the I pairs with the nets `I0-`/`I0+` … `I9-`/`I9+` (`+` = right pad), and `WS0A`/`WS0B` … `WS9A`/`WS9B` with the nets `S0_A`/`S0_B` … (A = left pad). Each pad shares its net with the via or resistor pin it sits on. The other wire ends have names by position only, no nets yet: `WL1`–`WL32` next to the left diode matrix, `WR1`–`WR32` next to the right one, `WB1`–`WB8` at the bottom edge near A60, and `WV1`–`WV16` on the round pads at the right edge of the core plane (with the net of their via).

## Condition

Much better than the driver board, but several diodes in the diode matrices are visibly chipped and have to be replaced.

## Tracing

Both sides are scanned at 1200 dpi; the scans are kept locally, they are too large for the repository. The outline (152.71 × 152.54 mm, edge connector tab 123.4 × 10.15 mm) is *measured* by the maintainer. The board lay on its pins and parts on the scanner glass, which shrinks it across the scan line and leaves it slightly trapezoidal; `tools/rectify_scan.py` maps a scan to true scale from the four board corners.

The KiCad project is `kicad/core_board/`, drawn from the component side. Outline, connector pins A1–A73 and mounting holes H1–H4 are taken over from the driver board, transposed because the two boards sit back to back; the tab is centred on the outline (*assumed*). The rectified solder-side scan is embedded as reference image for [pcbscan](https://github.com/mad-sol-dev/pcbscan). The ICs are placed from the hole pattern in the scans; the maintainer corrected their positions and numbered them. Resistors and capacitors are placeholders placed from the scans, with positions and pitches still to be checked. The maintainer placed the diode matrices, IC31, footprints in TO-126 and TO-39 (presumably Q3 and the 2N1132, *assumed*; no references yet) and solder pads for the wire ends of the core plane. The board silkscreen names the left matrix CL-X00 and the right one CL-Y00 (*read* by the maintainer). The diode arrays in KiCad follow it: CL-X0–CL-X7 on the left, CL-X0 next to the core plane; CL-Y0–CL-Y3 in the upper and CL-Y4–CL-Y7 in the lower row on the right, each row counted from the core plane outwards. This numbering is Claude's choice, not printed on the board. RT1 is placed by Claude on the two leads visible in the solder-side scan, as a placeholder footprint with 2.5 mm pitch (*assumed*, position to be checked). Apart from a few contacts of the card-edge connector no tracks are traced, and almost no pad has a net yet.

As with the driver board, the schematic is to be drawn alongside the tracing, since unconnected pins show where tracks are still missing.

## Temperature compensation (assumed, not traced)

This section is Claude's reasoning from how such memories usually work. None of it is traced on this module yet.

The switching threshold of ferrite cores drops as they warm up. In a coincident-current memory the selected core gets the full current and has to switch, while every other core on the same X or Y line gets half the current and must not. If the stack warms up and the current stays the same, half-selected cores start to switch and data is lost; if it is cold, the full current may not be enough. So the drive current is usually reduced as the temperature rises.

The SN75325 on the driver board only switch; the current follows from the drive voltage VCC2 (A73) and the source resistor pairs R14–R21 on the driver board (*traced*, see [circuit](driver_board_circuit.md#drive-switches-sn75325)). To track the temperature, the drive voltage has to be regulated. The parts on the core board fit this:

- RT1, a barrel-shaped part with radial leads at the top edge of the core plane, presumably an NTC (resistance not measured).
- IC31 (LM30x), regulator or op-amp providing the set point.
- Q3, screwed down, as the pass transistor carrying the drive current.
- The 2N1132 possibly as a driver stage between IC31 and Q3.

This is the usual pattern for such memories, not something traced on this module. Checks that need no desoldering: measure RT1 at room temperature and while gently warming it; later, in operation, watch the drive voltage while warming RT1.

## Notes on the part list

The labels I0–I9 and S0–S9 point to 10 inhibit and 10 sense lines (*assumed*, see [core plane wire ends](#core-plane-wire-ends)). The five SN7524 give 10 sense channels, one per S line. The ten SN75453 give 20 driver channels, two per I line; why two is open. Ten bits fit the driver board, which decodes 10 address bits into 32 × 32 drive lines: 1024 words × 10 bit is the same 10 240 cores as the 512 × 20 counted on the photos, with two 32 × 16 blocks per bit (*assumed*). The organisation stays unverified.

Parts availability for this board: see [parts availability](parts_availability.md).
