# Core board

[← Overview](../README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read* and *assumed* stand for: [markers](README.md#markers).

<img src="../photos/module_overview.jpg" width="700" alt="Core plane with the shield removed">

*Core plane with the shield removed, diode matrices left and right.*

## Part numbers

| Item | Value |
|---|---|
| Top copper | 256-0230-00 REV (letter handwritten, possibly "W"), 184-0109-01 REV B (`photos/256-0230-00REV.jpg`) |
| Bottom copper | 184-0109-00 REV (B, D or 0, not clearly legible), 050-0320-00 REV 00F |
| Printed | 256-0230-00 REV 001 |

## Parts

Besides the core plane and the diode matrices the core board carries its own electronics, placed in KiCad (see [Tracing](#tracing)). The markings below were read off the parts by the maintainer, the assumed functions are Claude's reading. The values of the resistors and capacitors are entered in the KiCad board, most read off the parts, some measured by the maintainer; which ones were measured is not recorded. To understand the circuit, the part type and its rough size are enough for now; the values that set times or currents get checked separately.

| Ref | Marking | Part | Assumed function |
|---|---|---|---|
| IC6, IC8, IC9, IC11, IC12 | SN7524N | 5 × dual sense amplifier | reading the cores |
| IC21–IC30 | SN75453BP on the one legible part, the rest hard to read | 10 × 8-pin, dual peripheral driver | probably the inhibit drivers, see [core plane wire ends](#core-plane-wire-ends) |
| IC13, IC14, IC16, IC17 | SN74H74N | dual D flip-flop | probably the data register |
| IC18, IC19, IC20 | SN74H01N (IC18 not certain) | quad NAND, open collector | logic |
| IC2, IC7, IC10 | ITT 74H04N (IC2, IC10), TI SN74H04N (IC7) | hex inverter | logic |
| IC4 | SN7404N | hex inverter | logic |
| IC3 | SN74H10N (read as "SN74H010N", not certain) | triple 3-input NAND | logic |
| IC5 | SN74121N (as far as legible) | monoflop | timing, perhaps the sense strobe |
| IC1 | "9H00/74H00", second line "PC F 73" (*read* by the maintainer from the photo) | 74H00, quad NAND | logic |
| IC15 | TI SN74H74N | dual D flip-flop | probably the data register, with IC13, IC14, IC16, IC17 (*assumed*) |
| IC31 | LM300; 8-pin round metal can, partly hidden behind a capacitor | LM300 voltage regulator | set point of the drive voltage (*assumed*, see [temperature compensation](#temperature-compensation-assumed-not-traced)) |
| Q1 | 2N1132 | PNP transistor, TO-39 metal can | not known yet |
| Q2 | Motorola 2N4919, also "339" (rest of that line not read); TO-126, screwed down | power transistor | not known yet |
| CR2 | 1N4003 | rectifier diode | not known yet |
| RT1 | no marking found; silkscreen "RT1" | barrel-shaped body with radial leads, lead pitch about 2.5 mm (pitch *measured* by the maintainer), lying at the top edge of the core plane; two tinned tracks run from it to the right, towards IC31 (*read* by the maintainer) | presumably an NTC for temperature compensation (*assumed*) |
| C3 | "47 ±5%", second line partly hidden; dipped mica, 500 V (*read* by the maintainer) | mica capacitor, 47 pF ±5 % (pF from the usual mica marking, *assumed*) | not known yet |
| L2 | silkscreen "L2"; green cylindrical body without colour bands | presumably a 0 Ω link, judged by the shape (the maintainer's assumption, not measured) | link |
| J1–J20, Jx | — | via jumpers, ring 1.63 mm and drilled-out hole 0.8 mm (*measured* by the maintainer); in some the plating is drilled out, which separates the two sides (*read* by the maintainer): drilled J2, J4, J5, J7, J9, J11, J13, J15, J17, J19; plated J1, J3, J6, J8, J10, J12, J14, J16, J18, J20, Jx | presumably option links, set at the factory (*assumed*) |

## Connections

The core board carries the card-edge connector to the backplane. The driver board is connected through 73 stiff, hammer-head shaped pins staked into the core board (about 0.84 × 1.65 mm, pitch 3.175 mm, measured by the maintainer), which go into AMP MODU I spring contacts on the driver board. Pin and mounting hole positions: [driver board, connections to the core board](driver_board.md#connections-to-the-core-board).

## Core plane wire ends

Along the top edge of the core plane the silkscreen names the wire ends I0–I9 and S0–S9 (*read* by the maintainer). Each label stands under a pair of pads. The I pairs are round pads with a "+" printed over the right pad of each pair (*read* by the maintainer); the S pairs are pads at the resistor rows RN1–RN3. I = inhibit, S = sense, each label one winding with its two ends (*assumed*).

The copper in the solder-side scan supports this (*assumed*, Claude's reading of the scan, 24 December 2026; not drawn in KiCad yet):

- All ten S pairs run from RN1–RN3 straight to pins 2/3 and 6/7 of the five SN7524, the differential inputs (TI Memory Interface Data Book 1977, p. 42): RN1 to IC6, RN2 to IC8 and IC9, RN3 to IC11 and IC12.
- The I pads run in bundles up to the SN75453 row. Four tracks can be followed from driver outputs (pins 3 and 5) into the bundles; the others were not followed one by one.

The I pairs being twisted had first suggested sense lines, but that was only a guess (the maintainer).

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

## Core plane wiring

The maintainer is mapping which wire runs from which pad to which, with continuity measurements and photos. Directions here are in the KiCad view of the component side: card-edge connector at the bottom, CL-X00 on the left, CL-Y00 on the right, I9 top left. Wire ends are counted from the top, like the KiCad pads `WL1`–`WL32` and `WR1`–`WR32`; that the maintainer's measurement sheet counts the same way is *assumed*. The maintainer's measurement sheets, as far as they are filled in, are in [`docs/data/`](data/) as CSV; an empty cell means not measured. Resistances are raw meter readings, one way from a wire end to its connector contact unless stated: not corrected for the test leads, which read 0.28 Ω, and with some uncertainty from the probe contact on the partly oxidised tinned pads (*measured* by the maintainer).

The wires differ in colour: black, copper and green (*read* by the maintainer). Four kinds so far:

### Black wires: CL-X00 to A44–A51

| Item | Finding | Source |
|---|---|---|
| Path | contact A44–A51 → board track → collector pad `WB1`–`WB8` at the bottom edge → four black wires per pad → up and down through the mat columns in a zigzag → out at the top of the last column, down in the channel between the two combs on the left → CL-X00 wire ends | *read* by the maintainer from photos |
| Contact to collector pad | A51 → `WB1`: 0.255 Ω, no more than the test leads, so the track adds next to nothing | *measured* by the maintainer |
| Contact to collector pad, other end | A44 → `WB8` | *read* by the maintainer |
| Contacts in between | A45 → `WB7` … A50 → `WB2`, in order | *assumed* |
| Wire ends per contact, odd | `WL1`, `WL3` on A44; `WL5`, `WL7` on A45; … `WL29`, `WL31` on A51 | *measured* by the maintainer |
| Four wires per collector pad | four black wires leave each `WB` pad | *read* by the maintainer |
| Columns per collector pad | the 16 columns of the left strip of pair 5 go to `WB1`–`WB4`, those of the right strip to `WB5`–`WB8`, four neighbouring columns each | *assumed* (Claude, photos) |
| Four neighbouring wire ends per contact | `WL1`–`WL4` on A44 … `WL29`–`WL32` on A51; follows from the line above and the odd ends, the even ends are not measured yet | *assumed* |
| Resistance | 2.16–2.44 Ω; `WL2`–`WL8` read 2.16–2.28 Ω, `WL25`–`WL32` 2.24–2.36 Ω | *measured* by the maintainer |
| Higher at the bottom | the wires leave the plane at the top left and run down to their ends, so the lower ends have the longer wire | *assumed* |
| Driver board side | A44–A51 are LINE1_7 … LINE1_0 ([circuit](driver_board_circuit.md#net-names)) | *traced* |
| Collector pad and driver line | `WB`*n* carries LINE1_(*n*−1), from the two lines above | *assumed* |

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/top_comb.jpg"><img src="../photos/core_plane/top_comb.jpg" width="300"></a><br><sub>Top comb: the black wires of each strip bend up into the comb</sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/wb_pads.jpg"><img src="../photos/core_plane/wb_pads.jpg" width="260"></a><br><sub>Bottom of pair 5: four black wires per collector pad <code>WB1</code>–<code>WB8</code>, next to A60</sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/top_left_corner.jpg"><img src="../photos/core_plane/top_left_corner.jpg" width="220"></a><br><sub>Top left corner: the black wires leave pair 1 at the top and fan out down the channel; the twisted I9/I8 pair comes in from the left</sub></td>
</tr></table>

### Copper wires: CL-Y00 to A52–A59

| Item | Finding | Source |
|---|---|---|
| At the right edge | two copper wires go from neighbouring CL-Y00 fingers into the plane, two come out to a round pad `WV1`–`WV16`; this repeats 16 times | *read* by the maintainer |
| The same edge in the close-up photos | from the top: rows 1–2 to `WV1`, rows 3–4 to `WR1`, `WR2`, rows 5–6 to `WV2`, and so on over the full height | *assumed* (Claude) |
| Inside the plane, the maintainer's reading | first read as out along one core row and back along the row two further on (counted from the bottom: wire end 1 out on row 1, back on row 3). The maintainer now agrees that the wires come back mirrored in the other half and is unsure of the exact path | *read* by the maintainer |
| Which round pad, by logic | the wire from `WR`(2*k*−1) or `WR`(2*k*), on rows 4*k*−1 and 4*k* from the top, can only end on `WV`*k* or `WV`(17−*k*), the two round pads of its measured contact. `WV`*k* lies in the same half, `WV`(17−*k*) in the other. A wire that stays in one half would cross a black wire twice in a field of that half and never in the other half ([model of the plane](#model-of-the-plane)); so it ends on `WV`(17−*k*): `WR1`, `WR2` (rows 3, 4) → `WV16` (rows 61, 62); `WR3`, `WR4` → `WV15`; … `WR15`, `WR16` → `WV9`; `WR17`, `WR18` → `WV8`; … `WR31`, `WR32` (rows 63, 64) → `WV1` (rows 1, 2). The wire runs from the half of its finger through the copper bundle left of the inner left comb into the other half | *assumed* (Claude) |
| In the photos taken from the left | between the left strip and the inner left comb every row wire runs straight into the comb, with no loop from one row to another. Behind the comb the copper bundle is a band of parallel wires; it runs on past the bar between the halves, where no rows end, and thins out towards both ends of the comb. So the wires turn into the other half, not back into their own; this does not rest on the one-bit-per-field argument | *assumed* (Claude, the maintainer's photos taken from the left, 23 December 2026) |
| Order within a finger pair | nested: `WR1` out on row 3, back on row 62, `WR2` on rows 4 and 61, in general row *r* ↔ row 65 − *r*; or the two wires cross in the bundle. Both end on the same pad, so no resistance reading tells them apart, and the photos from the left do not show it; the order decides only which core of the other half a finger reaches, not the electrics. Nested is the simpler | *assumed* (Claude) |
| Round pad to contact | round pads → "chandelier" on the solder side → 8 vias on the horizontal centre line of the plane → tracks to A52–A59. In KiCad these are sketched with graphic lines only, not as tracks | *read* by the maintainer |
| Chandelier | nested arcs join `WV`*k* and `WV`(17 − *k*) at one via each: `WV1` + `WV16` outermost … `WV8` + `WV9` innermost | *assumed* (Claude, solder-side scan) |
| Round pads per contact | `WV1` + `WV16` on A59, `WV2` + `WV15` on A58, … `WV8` + `WV9` on A52 | *read* by the maintainer (measurement sheet) |
| Wire ends per contact | `WR`*n* and `WR`(33 − *n*) share a contact: `WR1`, `WR2`, `WR31`, `WR32` on A59 … `WR15`–`WR18` on A52; every end measured, see the table below | *measured* by the maintainer |
| Resistance, one way | 1.775–2.17 Ω, see the table below. Replaces an earlier reading of 1.28–1.35 Ω at `WR1`, `WR2`, `WR31`, `WR32`, whose second probe point is not recorded | *measured* by the maintainer |
| Finger to finger | `WR1`–`WR2` 3.605 Ω, `WR3`–`WR4` 3.55 Ω, `WR29`–`WR30` 3.598 Ω, `WR31`–`WR32` 3.661 Ω; through the chandelier `WR1`–`WR32` 3.695 Ω, `WR2`–`WR31` 3.655 Ω, `WR3`–`WR30` 3.605 Ω, `WR4`–`WR29` about 3.8 Ω | *measured* by the maintainer |
| Contact offset at A58 | for pairs with an end on A58 the sum of the two one-way readings lies about 0.7 Ω above the finger-to-finger reading, for the others 0.4–0.5 Ω; so the one-way readings at A58 carry about 0.15 Ω extra, likely at the probe on the contact | *assumed* |
| Driver board side | A52–A59 are LINE2_7 … LINE2_0 | *traced* |

| Contact | Wire ends | One way (Ω) | Source |
|---|---|---|---|
| A59 | `WR1`, `WR2`, `WR31`, `WR32` | 2.03, 2.00, 2.13, 2.05 | *measured* by the maintainer |
| A58 | `WR3`, `WR4`, `WR29`, `WR30` | 2.14, 2.135, 2.15, 2.17 | *measured* by the maintainer |
| A57 | `WR5`, `WR6`, `WR27`, `WR28` | 1.895, 1.91, 1.92, 1.945 | *measured* by the maintainer |
| A56 | `WR7`, `WR8`, `WR25`, `WR26` | 1.852, 1.84, 1.908, 1.915 | *measured* by the maintainer |
| A55 | `WR9`, `WR10`, `WR23`, `WR24` | 1.842, 1.795, 1.825, 1.821 | *measured* by the maintainer |
| A54 | `WR11`, `WR12`, `WR21`, `WR22` | 1.782, 1.775, 1.81, 1.789 | *measured* by the maintainer |
| A53 | `WR13`, `WR14`, `WR19`, `WR20` | 1.78, 1.86, 1.893, 1.967 | *measured* by the maintainer |
| A52 | `WR15`, `WR16`, `WR17`, `WR18` | 1.935, 1.856, 1.896, 1.837 | *measured* by the maintainer |

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/right_edge.jpg"><img src="../photos/core_plane/right_edge.jpg" width="220"></a><br><sub>Right edge: two rows to a round pad <code>WV</code>, two rows to two fingers <code>WR</code></sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/left_edge_bundle.jpg"><img src="../photos/core_plane/left_edge_bundle.jpg" width="330"></a><br><sub>Left edge seen from the left (plane at the top): each row wire runs straight into the inner comb, behind it the copper band, below the black X bundle; the band runs on past the bar between the halves (light gap)</sub></td>
<td align="center" valign="top"><a href="../scans/core_board_bottom_chandelier.jpg"><img src="../scans/core_board_bottom_chandelier.jpg" width="220"></a><br><sub>Solder side, seen from below: the chandelier joins <code>WV</code><i>k</i> and <code>WV</code>(17 − <i>k</i>) at one via each</sub></td>
</tr></table>

Wire length (*assumed*): on the mirrored path the wires on A59 run almost the full height of the plane in the bundle and those on A52 hardly at all; with a turn inside one half all wires would have the same length. From the finger-to-finger readings one wire is about 1.66 Ω, so the longest bundle run should add about 0.3 Ω over the shortest. The one-way readings at A59 and A58 lie about 0.2 Ω above those at A54 and A55, as the mirrored path expects, but A52 and A53 read as high as A56, and the offset at A58 shows how much one probe contact can add. The readings lean towards the mirrored path without settling it.

### Twisted copper pairs from I9 and I8

| Item | Finding | Source |
|---|---|---|
| Path | from the I9 and I8 pads a twisted copper pair runs along the top edge to the top left corner of the plane | *read* by the maintainer |
| Inside the plane | one wire crosses down over the row ends and enters the cores in the middle of the plane; the other goes down along the left edge of the left mat column and threads into the last row at the bottom | *read* by the maintainer |
| Same pair in the solder-side scan | the first wire enters at the top row of the lower left mat, the second runs down along the edge of the left mat column and enters its bottom row | *assumed* (Claude's reading of the scan) |
| Function | inhibit, one winding per field; see [core plane wire ends](#core-plane-wire-ends) and [model of the plane](#model-of-the-plane) | *assumed* (Claude) |

### Green wires to S0–S9

| Item | Finding | Source |
|---|---|---|
| Path | green wires from the S pads at the resistor rows RN1–RN3; on the side of the mats opposite the twisted pairs they run up vertically to the pads | *read* by the maintainer |
| Diode matrix | not connected to the left diode matrix, judging by eye | *read* by the maintainer |
| Function | sense, one winding per field; see [model of the plane](#model-of-the-plane) | *assumed* (Claude) |

### Diode matrices

Each wire end on the left (`WL`) and right (`WR`) reaches the group contacts through two diodes. The maintainer has started to read which bar goes to which contact; the tracks are not drawn in KiCad yet.

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/diode_matrix_cl_y00.jpg"><img src="../photos/core_plane/diode_matrix_cl_y00.jpg" width="200"></a><br><sub>CL-Y00: two blocks of four bars with standing diodes; the fingers <code>WR</code> come in from the left</sub></td>
</tr></table>

| Item | Finding | Source |
|---|---|---|
| Bars | 8 bars per matrix, 8 standing diodes per bar; in KiCad `CL-X0`–`CL-X7` and `CL-Y0`–`CL-Y7` | *read* by the maintainer (KiCad placement) |
| Diode pitch, CL-X00 | 5.08 mm along the full height, four wire-end pitches: one bar reaches every fourth `WL` end | *read* by the maintainer (KiCad placement); the "every fourth" *assumed* |
| Diode pitch, CL-Y00 | two blocks of four bars, upper and lower half, diodes at 2.54 mm: one bar reaches every second `WR` end within one half | *read* by the maintainer (KiCad placement); the "every second" *assumed* |
| Bars and groups | 8 bars = 4 groups × (source bar, sink bar). The two bars of a group reach the same 8 wire ends, each end has one diode in each | *assumed* |
| Diode side | at a source contact the diodes have their anode on the bar (current flows from the bar into the wire), at a sink contact the cathode | *assumed* |
| Four groups per line switch | the four wire ends of one line switch lie in four different groups. CL-X00: neighbouring ends `WL1`–`WL4` (A44), one per position modulo 4. CL-Y00: `WR1`, `WR2`, `WR31`, `WR32` (A59) are odd and even in the upper and in the lower half, so in four different groups | *assumed* |
| First readings | a bar with the cathodes on it goes to A36; one bar goes to A42, the next to A41, then two contacts are skipped. A35, named once, carries VCC_TIM on the driver board; A37 is expected there | *read* by the maintainer, first look |
| Anode and cathode bars | the anodes sit on the bar at CL-X0, CL-X2, CL-X4, CL-X6 and CL-Y1, CL-Y3, CL-Y5, CL-Y7 (`D_Array_8_CommonA` in KiCad), the cathodes at the other eight (`D_Array_8_CommonK`); from the diode bands | *read* by the maintainer |
| Fits the expectation | four anode and four cathode bars per matrix, alternating; the anode bars should go to the source contacts, the cathode bars to the sink contacts | *assumed* |
| KiCad parts | both kinds have footprint, symbol and 3D model in the umacore library; pad and pin 1 is the bar, 2–9 the free diode ends | *traced* (KiCad library) |

Group contacts and what each bar should carry. Net names from the driver board, set 2 likewise regular: A60 sink, A61 source, … group 3 on A60/A61 up to group 0 on A66/A67.

| Contact | Driver board net | Diode side at the bar | Source |
|---|---|---|---|
| A36 | `A36_GRP1_3_SNK` | cathode | net *traced*, diode side *assumed* |
| A37 | `A37_GRP1_3_SRC` | anode | net *traced*, diode side *assumed* |
| A38 | `A38_GRP1_1_SNK` | cathode | net *traced*, diode side *assumed* |
| A39 | `A39_GRP1_1_SRC` | anode | net *traced*, diode side *assumed* |
| A40 | `A40_GRP1_0_SRC` | anode | net *traced*, diode side *assumed* |
| A41 | `A41_GRP1_0_SNK` | cathode | net *traced*, diode side *assumed* |
| A42 | `A42_GRP1_2_SRC` | anode | net *traced*, diode side *assumed* |
| A43 | `A43_GRP1_2_SNK` | cathode | net *traced*, diode side *assumed* |

### Model of the plane

Claude's reading of the maintainer's close-up photos of 23 December 2026 and of the scans. The maintainer agrees with the layout in principle. Pairs are counted from the left.

<img src="core_plane_model.svg" width="680" alt="Model of the core plane">

<img src="core_plane_details.svg" width="680" alt="Right edge, chandelier and narrow gap">

*Claude's model, drawn by `tools/core_plane_figure.py`; schematic, not to scale.*

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/narrow_gap.jpg"><img src="../photos/core_plane/narrow_gap.jpg" width="420"></a><br><sub>Narrow gap inside pair 1: per row two straight copper wires (drive and I), the green S wires cross between two rows; on the left the loops at the field edge and an I lead running down</sub></td>
</tr></table>


| Item | Finding | Source |
|---|---|---|
| Fields | 10 strips of 16 cores per row, grouped in 5 pairs (narrow gap inside a pair, wide gap between pairs) and split by a bar into an upper and a lower half of 32 rows each: 10 fields of 32 × 32 cores | *assumed* (Claude, photos) |
| One bit per field | 10 fields × 1024 cores = 1024 words × 10 bits. Pair 1 holds bits 9 (upper) and 8 (lower), pair 2 bits 7 and 6, … pair 5 bits 1 and 0; the bit numbers are a guess from the label order | *assumed* (Claude) |
| Black wire path | from its `WB` pad up one column of pair 5, over the top comb into pair 4, down one column, under the bottom comb into pair 3, and so on; up pair 1, out at the top, round the top left corner and down between the two left combs to its `WL` end. Each wire passes one column of every pair. Forced by the count: all 32 columns of pair 5 end on the `WB` pads, so no wire can turn back within pair 5; the bottom comb stops short of pair 5 | *assumed* (Claude, photos) |
| Copper wire path | out along a row of one half through all five pairs, into the bundle left of the inner left comb, back along the mirrored row of the other half. The bundle is thin at the top and bottom and thickest at the middle: in one photo about 7, 23 and 9 px wide | *assumed* (Claude, photos) |
| One core per field | a black wire passes one column of every field, a copper wire one row of every field, so they share exactly one core in each of the 10 fields, as coincident current needs. With the maintainer's turn (rows *r* and *r* + 2 in the same half) this works only if each bit takes every other row pair over the full height of a strip pair; the I8 winding, which starts at the top row of the lower half, speaks against that | *assumed* (Claude) |
| Narrow gap inside a pair | in every row two straight copper wires (drive and I); between the two rows of each row pair two green wires cross | *assumed* (Claude, photos) |
| Wide gap between pairs | one straight copper wire per row (drive); small copper and green loops at both strip edges, the turns of the I and S windings | *assumed* (Claude, photos) |
| I winding | one per field, along the rows beside the drive wire, turning at the field edges, both ends at one side of the field: an inhibit winding | *assumed* (Claude) |
| S winding | one per field, along the rows, changing rows in the middle of the field so that each row is threaded half one way and half the other, which cancels the noise of half-selected cores: a sense winding | *assumed* (Claude) |
| Leads | I leads come up left of pair 1 and in the gaps between pairs 2/3 and 4/5, S leads in the gaps 1/2 and 3/4 and right of pair 5; this matches the label order I9 I8 · S9–S6 · I7–I4 · S5–S2 · I3–I0 · S1 S0 | *assumed* (Claude, photos) |
| Drive current direction | along the rows the drive current changes direction every two rows (two rows from fingers, two to a round pad), in either reading. For the I winding to oppose it in every row, its loops must skip a row at one field edge; not checked on the photos | *assumed* (Claude) |

### Notes on measuring the plane

- Readings are raw: test leads 0.28 Ω, and the probe on an oxidised pad or contact can add some 0.15 Ω (A58). To compare wire lengths, measure wire end to wire end, with no contact in the path (*measured* by the maintainer; the 0.15 Ω *assumed*).
- The chandelier joins a round pad of the upper half with one of the lower half. A reading from a wire end to its contact therefore cannot tell which of the two pads the wire ends on; that came from the photos and the one-bit-per-field logic (*assumed*).
- Photos taken at a low angle from the side show the wires at the combs far better than views from above; the solder-side scan shows the copper hidden under the plane (*assumed*).
- Graphic lines in KiCad are sketches for discussion, not tracks; `board_nets.py` sees only tracks (the maintainer).
- Every probe on the plane risks the thin enamelled wires and the tinning of the pads; measure what decides something, not what only confirms (the maintainer).

### Open points in the core plane wiring

- The contacts of the even wire ends `WL2` … `WL32`; the first sheet has one-way values for some of them but no contact.
- The chandelier and the via tracks in KiCad as tracks (so far graphic lines only). Then `board_nets.py` turns the round-pad-to-contact assignment into a *traced* one.
- The copper path inside the plane: the logic and the photos from the left both give the turn into the other half. Still open: the order within a finger pair (nested or crossed in the bundle). An electrical cross-check, not needed: `WR15`–`WR16` finger to finger against `WR1`–`WR2` (3.605 Ω), with no contact in the path; the mirrored path expects about 0.6 Ω less.
- Which column of the next pair a black wire continues in. Like the order within a finger pair, it decides only where a bit sits in the plane, not the electrics.
- I and S: draw the tracks from the I and S pads to the SN75453 and SN7524 in KiCad; that turns the reading from the scan into a *traced* one. The resistance from `WI9N` to `WI9P` would show whether one pair is one winding.
- The diode matrices: draw the bars, diodes and their tracks to A36–A43 and A60–A67 in KiCad (started by the maintainer), then a check in `tools/` of the rules in [diode matrices](#diode-matrices); a diode test from a few wire ends to the group contacts, both polarities, confirms it on the board.
- The round-trip column of the first measurement sheet: its values lie 0.3–0.5 Ω above the sum of two one-way values. With 0.28 Ω test leads a round trip should read below that sum, as the finger-to-finger values do; the second probe point is not recorded.

## Condition

Much better than the driver board, but several diodes in the diode matrices are visibly chipped and have to be replaced.

## Tracing

Both sides are scanned at 1200 dpi; the scans are kept locally, they are too large for the repository. The outline (152.71 × 152.54 mm, edge connector tab 123.4 × 10.15 mm) is *measured* by the maintainer. The board lay on its pins and parts on the scanner glass, which shrinks it across the scan line and leaves it slightly trapezoidal; `tools/rectify_scan.py` maps a scan to true scale from the four board corners.

The KiCad project is `kicad/core_board/`, drawn from the component side. Outline, connector pins A1–A73 and mounting holes H1–H4 are taken over from the driver board, transposed because the two boards sit back to back; the tab is centred on the outline (*assumed*). The rectified solder-side scan is embedded as reference image for [pcbscan](https://github.com/mad-sol-dev/pcbscan). The ICs are placed from the hole pattern in the scans; the maintainer corrected their positions and numbered them. Resistors and capacitors are placed from the scans, with the values the maintainer entered (see [parts](#parts)); positions and pitches are still to be checked. The maintainer placed the diode matrices, IC31 (LM300), Q1 (2N1132, TO-39), Q2 (2N4919, TO-126), CR2 and solder pads for the wire ends of the core plane. The board silkscreen names the left matrix CL-X00 and the right one CL-Y00 (*read* by the maintainer). The diode arrays in KiCad follow it: CL-X0–CL-X7 on the left, CL-X0 next to the core plane; CL-Y0–CL-Y3 in the upper and CL-Y4–CL-Y7 in the lower row on the right, each row counted from the core plane outwards. This numbering is Claude's choice, not printed on the board. RT1 is placed by Claude on the two leads visible in the solder-side scan, as a placeholder footprint with 2.5 mm pitch (*assumed*, position to be checked). Apart from a few contacts of the card-edge connector no tracks are traced, and almost no pad has a net yet.

As with the driver board, the schematic is to be drawn alongside the tracing, since unconnected pins show where tracks are still missing.

## Temperature compensation (assumed, not traced)

This section is Claude's reasoning from how such memories usually work. None of it is traced on this module yet.

The switching threshold of ferrite cores drops as they warm up. In a coincident-current memory the selected core gets the full current and has to switch, while every other core on the same X or Y line gets half the current and must not. If the stack warms up and the current stays the same, half-selected cores start to switch and data is lost; if it is cold, the full current may not be enough. So the drive current is usually reduced as the temperature rises.

The SN75325 on the driver board only switch; the current follows from the drive voltage VCC2 (A73) and the source resistor pairs R14–R21 on the driver board (*traced*, see [circuit](driver_board_circuit.md#drive-switches-sn75325)). To track the temperature, the drive voltage has to be regulated. The parts on the core board fit this:

- RT1, a barrel-shaped part with radial leads at the top edge of the core plane, presumably an NTC (resistance not measured).
- IC31, an LM300: a voltage regulator of the LM100/LM200/LM300 family, which drives an external pass transistor for larger currents; here the set point and control amplifier.
- Q2 (2N4919), screwed down, as the pass transistor carrying the drive current.
- Q1 (2N1132) possibly as a driver stage between IC31 and Q2.

This is the usual pattern for such memories, not something traced on this module. Checks that need no desoldering: measure RT1 at room temperature and while gently warming it; later, in operation, watch the drive voltage while warming RT1.

## Notes on the part list

The labels I0–I9 and S0–S9 point to 10 inhibit and 10 sense lines (*assumed*, see [core plane wire ends](#core-plane-wire-ends)). The five SN7524 give 10 sense channels, one per S line. The ten SN75453 give 20 driver channels, two per I line; why two is open. Ten bits fit the driver board, which decodes 10 address bits into 32 × 32 drive lines: 1024 words × 10 bit is the same 10 240 cores as the 512 × 20 counted on the photos, with two 32 × 16 blocks per bit (*assumed*). The organisation is not confirmed yet.

Parts availability for this board: see [parts availability](parts_availability.md).
