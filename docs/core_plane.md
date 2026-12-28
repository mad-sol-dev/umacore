# Core plane

[← Core board](core_board.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

The details of the core plane: which wire runs where, how that is known, and what was measured. A short explanation of how the plane works is on the [core board](core_board.md#how-the-core-plane-works) page.

- [Model of the plane](#model-of-the-plane): the layout as a drawing, with the reasoning
- [Size of the cores](#size-of-the-cores): cores of the time and what is known about these
- [The four kinds of wire](#the-four-kinds-of-wire): paths and measurements
- [Diode matrices](#diode-matrices): bars, diodes and contacts
- [Wire ends and pad names](#wire-ends-and-pad-names): silkscreen labels, KiCad names, which lines are sense and inhibit
- [Notes on measuring](#notes-on-measuring-the-plane), [sources on making core planes](#sources-on-making-core-planes) and [open points](#open-points)

## Reading this page

- **Words:** a *strip* is 16 cores wide, two strips make a *pair*, a *field* has 32 × 32 cores. The *combs* are the slotted bars at the edges of the plane that guide the wires, the *fingers* the pads where the wires reach the diode matrices, and the *chandelier* the nested tracks on the solder side behind the right edge.
- **Directions** are those of the KiCad view of the component side: card-edge connector at the top, CL-X00 on the left, CL-Y00 on the right, I9 top left.
- **Wire ends** are counted from the top, like the KiCad pads `WL1`–`WL32` (left) and `WR1`–`WR32` (right); that the maintainer's measurement sheet counts the same way is *assumed*.
- **Resistances** are raw meter readings, one way from a wire end to its connector contact unless stated: not corrected for the test leads, which read 0.28 Ω, and with some uncertainty from the probe contact on the partly oxidised tinned pads (*measured* by the maintainer).
- **Data:** the measurement sheets, as far as they are filled in, are in [`docs/data/`](data/) as CSV; an empty cell means not measured.

## Model of the plane

Claude's reading of the maintainer's close-up photos of 23 December 2026 and of the scans. The maintainer agrees with the layout in principle. Pairs are counted from the left.

<img src="core_plane_model.svg" width="680" alt="Model of the core plane">

<img src="core_plane_details.svg" width="680" alt="Right edge, chandelier and narrow gap">

*Claude's model, drawn by `tools/core_plane_figure.py`; schematic, not to scale.*

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/narrow_gap.jpg"><img src="../photos/core_plane/narrow_gap.jpg" alt="Narrow gap inside pair 1 of the core plane" width="420"></a><br><sub>Narrow gap inside pair 1: per row two straight copper wires (drive and I), the green S wires cross between two rows; on the left the loops at the field edge and an I lead running down</sub></td>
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
| S winding | one per field, along the rows, changing rows in the middle of the field so that each row is threaded half one way and half the other, which cancels the noise of half-selected cores: a sense winding. Figure 11b of the [Byte article](#sources-on-making-core-planes) shows this pattern as "rectangular sense" | *assumed* (Claude) |
| Y before X when reading | the Y switches come on about 118 ns before the X switches, with typical delays ([one cycle](../simulation/netlist_simulation.md#one-cycle)) | *calculated* |
| Why Y comes first | the copper Y wires run along the rows, in parallel with the S winding. The Byte article gives the rule for such a winding: the current in parallel with it comes first, its noise pulse in the sense winding dies down, then the other current selects the core. The order in the circuit and the reading of the S winding fit together | *assumed* (Claude) |
| Leads | I leads come up left of pair 1 and in the gaps between pairs 2/3 and 4/5, S leads in the gaps 1/2 and 3/4 and right of pair 5; this matches the label order I9 I8 · S9–S6 · I7–I4 · S5–S2 · I3–I0 · S1 S0 | *assumed* (Claude, photos) |
| Drive current direction | along the rows the drive current changes direction every two rows (two rows from fingers, two to a round pad), in either reading. For the I winding to oppose it in every row, its loops must skip a row at one field edge; not checked on the photos | *assumed* (Claude) |
| Core spacing along a row | about 0.27 mm, core to core | *assumed* (Claude, from the maintainer's photo of 27 December 2026, scale from the caliper jaws set to 0.50 mm) |
| Row spacing | about 0.57 mm, row to row | *assumed* (Claude, from the 4800 dpi scan; the photo gives the same within about 1 %) |

## Size of the cores

The cores of this plane have not been measured. What was found:

**Fabri-Tek's own cores.** A [sample card of 1972](https://www.computerhistory.org/revolution/memory-storage/8/253/976) (Computer History Museum, found by the maintainer) carries one core of each generation, with a year, a size and a time. The module was built in 1973.

| Year | Size | Time on the card |
|---|---|---|
| 1954 | 80 mil, 2.03 mm | 1.5 µs |
| 1958 | 50 mil, 1.27 mm | 1.0 µs |
| 1961 | 30 mil, 0.76 mm | 0.5 µs |
| 1965 | 23 mil, 0.58 mm | 0.25 µs |
| 1967 | 18 mil, 0.46 mm | 0.175 µs |
| 1972 | 14 mil, 0.36 mm | 0.125 µs |

**Two former employees.** Their notes stand on [Ed Thelen's page on core memory](https://ed-thelen.org/comp-hist/vs-magnetic-core.html) (found by the maintainer). Neither mentions a memory for Vickers.

| Who | What the note says |
|---|---|
| Quality control manager at the plant in Fort Washington, Pennsylvania, from 1968 on (note of 2012) | The plant pressed its own cores from its own ferrite powder. Types in order: A5060, C3040, E1418; the digits give size and speed, without a unit. E1418 was made in the largest number. The cores were sent to Hong Kong for stringing |
| Employee from 1963 to 1977 (note of 2018) | The plant in Edina, Minnesota, made more than 100 million 20 mil cores a week at one time. Fabri-Tek also strung planes and built stacks and whole memory systems |

The first two digits match sizes on the sample card: 50, 30 and 14 mil. So E1418 would be a 14 mil core (*assumed*). The number HK 1418 on the [core board](core_board.md#part-numbers) does not name the core type by itself: the [driver board](driver_board.md#part-numbers) has HK1267 and carries no cores. Whether HK stands for Hong Kong is not known.

**Data of small cores of the time.** Electronic Memories at 25 °C, the patent over several samples at 0 to 75 °C:

| Core | Outside / inside / height | Full current / half-selected | Signal of a 1 | Peak after | Switching time | Source |
|---|---|---|---|---|---|---|
| Electronic Memories 12-100 | 18 / 11.5 / 4 mil | 870 / 535 mA | 48 mV | 95 ns | 150 ns | [data sheet](https://archive.computerhistory.org/resources/access/text/2023/03/102646625-05-01-acc.pdf), typical values, no date |
| Electronic Memories 18-100 | 18 / 11.5 / 4 mil | 750 / 465 mA | 40 mV | 105 ns | 190 ns | same |
| Electronic Memories 14-100 | 18 / 11.5 / 4.5 mil | 900 / 540 mA | 42 mV | 85 ns | 185 ns | same |
| Fabri-Tek, lithium ferrite | 23 / 15 / 5.5 mil | 800 / 490 mA | 32 to 48 mV | 119 to 145 ns | 250 to 310 ns | [US 3,575,862](https://patents.google.com/patent/US3575862A/en), filed 1969, Table III |

**This plane:**

| Item | Value | Source |
|---|---|---|
| Current of a selected core | about 340 to 370 mA ([values](core_board.md#temperature-compensation)) | *calculated* |
| Both read currents together | about 165 ns ([one cycle](../simulation/netlist_simulation.md#one-cycle)) | *calculated* |
| Sense strobe | from about 71 to 126 ns after both read currents are on | *calculated*, with C3 = 47 pF *assumed* |
| Threshold of the sense amplifiers | about 14 mV ([values](core_board.md#temperature-compensation)) | *calculated* from readings in circuit |
| Visible length of the cores in two photos | about 0.36 to 0.42 mm, edges blurred | *assumed* (Claude, photos) |

*Assumed:* 14 mil fits better than 18 mil. The current is less than half of what the 18 mil cores above need, and even less than their half-selected current, which must not switch them.

## The four kinds of wire

The wires differ in colour: black, copper and green (*read* by the maintainer).

### Black wires: CL-X00 to A44–A51

| Item | Finding | Source |
|---|---|---|
| Path | contact A44–A51 → board track → collector pad `WB1`–`WB8` at the bottom edge → four black wires per pad → up and down through the columns of the strips in a zigzag → out at the top of the last column, down in the channel between the two combs on the left → CL-X00 wire ends | *read* by the maintainer from photos |
| Contact to collector pad | A51 → `WB1`: 0.255 Ω, no more than the test leads, so the track adds next to nothing | *measured* by the maintainer |
| Contact to collector pad, other end | A44 → `WB8` | *read* by the maintainer |
| Contacts in between | A45 → `WB7` … A50 → `WB2`, in order | *traced* |
| Wire ends per contact, odd | `WL1`, `WL3` on A44; `WL5`, `WL7` on A45; … `WL29`, `WL31` on A51 | *measured* by the maintainer |
| Four wires per collector pad | four black wires leave each `WB` pad | *read* by the maintainer |
| Columns per collector pad | the 16 columns of the left strip of pair 5 go to `WB1`–`WB4`, those of the right strip to `WB5`–`WB8`, four neighbouring columns each | *assumed* (Claude, photos) |
| Four neighbouring wire ends per contact | `WL1`–`WL4` on A44 … `WL29`–`WL32` on A51; follows from the line above and the odd ends, the even ends are not measured yet | *assumed* |
| Resistance | 2.16–2.44 Ω; `WL2`–`WL8` read 2.16–2.28 Ω, `WL25`–`WL32` 2.24–2.36 Ω | *measured* by the maintainer |
| Higher at the bottom | the wires leave the plane at the top left and run down to their ends, so the lower ends have the longer wire | *assumed* |
| Driver board side | A44–A51 are `X_LINE7` … `X_LINE0` ([circuit](driver_board_circuit.md#net-names)) | *traced* |
| Collector pad and driver line | `WB`*n* carries `X_LINE`(*n*−1), from the lines above | *traced* |

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/top_comb.jpg"><img src="../photos/core_plane/top_comb.jpg" alt="Top comb: the black wires bend up into it" width="300"></a><br><sub>Top comb: the black wires of each strip bend up into the comb</sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/wb_pads.jpg"><img src="../photos/core_plane/wb_pads.jpg" alt="Collector pads WB1 to WB8 at the bottom edge of the core plane" width="260"></a><br><sub>Bottom of pair 5: four black wires per collector pad <code>WB1</code>–<code>WB8</code>, next to A60</sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/top_left_corner.jpg"><img src="../photos/core_plane/top_left_corner.jpg" alt="Top left corner of the core plane, black wires leaving pair 1" width="220"></a><br><sub>Top left corner: the black wires leave pair 1 at the top and fan out down the channel; the twisted I9/I8 pair comes in from the left</sub></td>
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
| Round pad to contact | round pads → "chandelier" on the solder side → 8 vias on the horizontal centre line of the plane → tracks to A52–A59. Drawn as tracks in KiCad | *traced* |
| Chandelier | nested arcs join `WV`*k* and `WV`(17 − *k*) at one via each: `WV1` + `WV16` outermost … `WV8` + `WV9` innermost | *traced* |
| Round pads per contact | `WV1` + `WV16` on A59, `WV2` + `WV15` on A58, … `WV8` + `WV9` on A52 | *read* by the maintainer (measurement sheet), *traced* |
| Wire ends per contact | `WR`*n* and `WR`(33 − *n*) share a contact: `WR1`, `WR2`, `WR31`, `WR32` on A59 … `WR15`–`WR18` on A52; every end measured, see the table below | *measured* by the maintainer |
| Resistance, one way | 1.775–2.17 Ω, see the table below. Replaces an earlier reading of 1.28–1.35 Ω at `WR1`, `WR2`, `WR31`, `WR32`, whose second probe point is not recorded | *measured* by the maintainer |
| Finger to finger | `WR1`–`WR2` 3.605 Ω, `WR3`–`WR4` 3.55 Ω, `WR29`–`WR30` 3.598 Ω, `WR31`–`WR32` 3.661 Ω; through the chandelier `WR1`–`WR32` 3.695 Ω, `WR2`–`WR31` 3.655 Ω, `WR3`–`WR30` 3.605 Ω, `WR4`–`WR29` about 3.8 Ω | *measured* by the maintainer |
| Contact offset at A58 | for pairs with an end on A58 the sum of the two one-way readings lies about 0.7 Ω above the finger-to-finger reading, for the others 0.4–0.5 Ω; so the one-way readings at A58 carry about 0.15 Ω extra, likely at the probe on the contact | *assumed* |
| Driver board side | A52–A59 are `Y_LINE7` … `Y_LINE0` | *traced* |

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
<td align="center" valign="top"><a href="../photos/core_plane/right_edge.jpg"><img src="../photos/core_plane/right_edge.jpg" alt="Right edge of the core plane: round pads and fingers" width="220"></a><br><sub>Right edge: two rows to a round pad <code>WV</code>, two rows to two fingers <code>WR</code></sub></td>
<td align="center" valign="top"><a href="../photos/core_plane/left_edge_bundle.jpg"><img src="../photos/core_plane/left_edge_bundle.jpg" alt="Left edge of the core plane with the inner comb and the wire bundle" width="330"></a><br><sub>Left edge seen from the left (plane at the top): each row wire runs straight into the inner comb, behind it the copper band, below the black X bundle; the band runs on past the bar between the halves (light gap)</sub></td>
<td align="center" valign="top"><a href="../scans/core_board_bottom_chandelier.jpg"><img src="../scans/core_board_bottom_chandelier.jpg" alt="Solder side of the core board: nested tracks, the chandelier" width="220"></a><br><sub>Solder side, seen from below: the chandelier joins <code>WV</code><i>k</i> and <code>WV</code>(17 − <i>k</i>) at one via each</sub></td>
</tr></table>

Wire length (*assumed*): on the mirrored path the wires on A59 run almost the full height of the plane in the bundle and those on A52 hardly at all; with a turn inside one half all wires would have the same length. From the finger-to-finger readings one wire is about 1.66 Ω, so the longest bundle run should add about 0.3 Ω over the shortest. The one-way readings at A59 and A58 lie about 0.2 Ω above those at A54 and A55, as the mirrored path expects, but A52 and A53 read as high as A56, and the offset at A58 shows how much one probe contact can add. The readings lean towards the mirrored path without settling it.

### Twisted copper pairs from I9 and I8

| Item | Finding | Source |
|---|---|---|
| Path | from the I9 and I8 pads a twisted copper pair runs along the top edge to the top left corner of the plane | *read* by the maintainer |
| Inside the plane | one wire crosses down over the row ends and enters the cores in the middle of the plane; the other goes down along the left edge of the left strip and threads into the last row at the bottom | *read* by the maintainer |
| Same pair in the solder-side scan | the first wire enters at the top row of the lower half of the left strip, the second runs down along the edge of the left strip and enters its bottom row | *assumed* (Claude's reading of the scan) |
| Function | inhibit, one winding per field; see [core plane wire ends](#wire-ends-and-pad-names) and [model of the plane](#model-of-the-plane) | *assumed* (Claude) |

### Green wires to S0–S9

| Item | Finding | Source |
|---|---|---|
| Path | green wires from the S pads at the resistor rows RN1–RN3; on the side of the strips opposite the twisted pairs they run up vertically to the pads | *read* by the maintainer |
| Diode matrix | not connected to the left diode matrix, judging by eye | *read* by the maintainer |
| Function | sense, one winding per field; see [model of the plane](#model-of-the-plane) | *assumed* (Claude) |

## Diode matrices

Each wire end on the left (`WL`) and right (`WR`) reaches the group contacts through two diodes. All these tracks are drawn in KiCad, see [bars and contacts](#bars-and-contacts).

<table><tr>
<td align="center" valign="top"><a href="../photos/core_plane/diode_matrix_cl_y00.jpg"><img src="../photos/core_plane/diode_matrix_cl_y00.jpg" alt="Diode matrix CL-Y00: two blocks of four bars with standing diodes" width="200"></a><br><sub>CL-Y00: two blocks of four bars with standing diodes; the fingers <code>WR</code> come in from the left</sub></td>
</tr></table>

| Item | Finding | Source |
|---|---|---|
| Bars | 8 bars per matrix, 8 standing diodes per bar; in KiCad `CL-X0`–`CL-X7` and `CL-Y0`–`CL-Y7` | *read* by the maintainer (KiCad placement) |
| Diode pitch, CL-X00 | 5.08 mm along the full height, four wire-end pitches: one bar reaches every fourth `WL` end | pitch *read* by the maintainer (KiCad placement), the "every fourth" *traced* |
| Diode pitch, CL-Y00 | two blocks of four bars, upper and lower half, diodes at 2.54 mm: one bar reaches every second `WR` end within one half | pitch *read* by the maintainer (KiCad placement), the "every second" *traced* |
| Bars and groups | 8 bars = 4 groups × (source bar, sink bar). The two bars of a group reach the same 8 wire ends, each end has one diode in each | *traced* |
| Diode side | at a source contact the diodes have their anode on the bar (current flows from the bar into the wire), at a sink contact the cathode | bars *read* by the maintainer, contacts *traced* |
| Four groups per line switch | the four wire ends of one line switch lie in four different groups. CL-X00: neighbouring ends `WL1`–`WL4` (A44), one per position modulo 4. CL-Y00: `WR1`, `WR2`, `WR31`, `WR32` (A59) are odd and even in the upper and in the lower half, so in four different groups | *assumed* |
| First readings | a bar with the cathodes on it goes to A36; one bar goes to A42, the next to A41, then two contacts are skipped. A35, named once, carries VCC_TIM on the driver board; it is A37 there (*traced*, see [bars and contacts](#bars-and-contacts)) | *read* by the maintainer, first look |
| Anode and cathode bars | the anodes sit on the bar at CL-X0, CL-X3, CL-X4, CL-X6 and CL-Y0, CL-Y2, CL-Y5, CL-Y7 (`D_Array_8_CommonA` in KiCad), the cathodes at the other eight (`D_Array_8_CommonK`); from the diode bands | *read* by the maintainer |
| Fits the expectation | four anode and four cathode bars per matrix, in pairs of one each; the anode bars should go to the source contacts, the cathode bars to the sink contacts. True for all 16 bars | bars *read* by the maintainer, contacts *traced* |
| KiCad parts | both kinds have footprint, symbol and 3D model in the umacore library; pad and pin 1 is the bar, 2–9 the free diode ends | *traced* (KiCad library) |

Group contacts and what each bar carries. Net names from the [list of signal names](data/README.md#signal-names); the Y side is likewise regular: A60 sink, A61 source, … group 3 on A60/A61 up to group 0 on A66/A67.

| Contact | Net | Diode side at the bar | Source |
|---|---|---|---|
| A36 | `X_GRP3_SNK` | cathode | net *traced*, diode side *read* by the maintainer |
| A37 | `X_GRP3_SRC` | anode | net *traced*, diode side *read* by the maintainer |
| A38 | `X_GRP1_SNK` | cathode | net *traced*, diode side *read* by the maintainer |
| A39 | `X_GRP1_SRC` | anode | net *traced*, diode side *read* by the maintainer |
| A40 | `X_GRP0_SRC` | anode | net *traced*, diode side *read* by the maintainer |
| A41 | `X_GRP0_SNK` | cathode | net *traced*, diode side *read* by the maintainer |
| A42 | `X_GRP2_SRC` | anode | net *traced*, diode side *read* by the maintainer |
| A43 | `X_GRP2_SNK` | cathode | net *traced*, diode side *read* by the maintainer |

### Bars and contacts

| Contact | Bar | Wire ends | Diode side at the bar fits the contact | Source |
|---|---|---|---|---|
| A36 sink, A37 source | CL-X1, CL-X0 | `WL1`, `WL5` … `WL29` | yes | *traced* |
| A42 source, A43 sink | CL-X3, CL-X2 | `WL2`, `WL6` … `WL30` | yes | *traced* |
| A38 sink, A39 source | CL-X5, CL-X4 | `WL3`, `WL7` … `WL31` | yes | *traced* |
| A40 source, A41 sink | CL-X6, CL-X7 | `WL4`, `WL8` … `WL32`, the last one through the wire link CL-X_00 | yes | *traced* |
| A60 sink, A61 source | CL-Y3, CL-Y2 | `WR2`, `WR4` … `WR16` | yes | *traced* |
| A62 sink, A63 source | CL-Y1, CL-Y0 | `WR1`, `WR3` … `WR15` | yes | *traced* |
| A64 sink, A65 source | CL-Y4, CL-Y5 | `WR17`, `WR19` … `WR31` | yes | *traced* |
| A66 sink, A67 source | CL-Y6, CL-Y7 | `WR18`, `WR20` … `WR32`, the last one through the wire link CL-Y_00 | yes | *traced* |

The nets and tracks are *traced*, the diode side is the maintainer's reading of the bands (*read*). The bars do not simply alternate between anode and cathode, as assumed when they were first placed: CL-X2/CL-X3 and the upper block CL-Y0–CL-Y3 were drawn the wrong way round at first. The maintainer checked the bands again and corrected them, and since then every bar fits its contact.

## Wire ends and pad names

Along the top edge of the core plane the silkscreen names the wire ends I0–I9 and S0–S9 (*read* by the maintainer). Each label stands under a pair of pads. The I pairs are round pads with a "+" printed over the right pad of each pair (*read* by the maintainer); the S pairs are pads at the resistor rows RN1–RN3. I = inhibit, S = sense, each label one winding with its two ends (*assumed*).

The copper supports this:

- All ten S pairs run from RN1–RN3 straight to pins 2/3 and 6/7 of the five SN7524, the differential inputs (TI Memory Interface Data Book 1977, p. 42): RN1 to IC6, RN2 to IC8 and IC9, RN3 to IC11 and IC12 (*traced*).
- The I pads run in bundles up to the SN75453 row. One pad of each pair is joined to the outputs (pins 3 and 5) of its own driver, IC21–IC30 (*traced*), for I8 through the wire link CL-I1.

The I pairs being twisted had first suggested sense lines, but that was only a guess (the maintainer).

Which label belongs to which pads was read by Claude from a screenshot of the scan with the labels. Pad positions are in mm on the component side, counted from the upper left corner of the board outline (without the card edge tongue), y ≈ 90.8 mm.

| Labels, left to right | Pads | Source |
|---|---|---|
| I9, I8 | round pads at x 6.7 + 8.8, 10.8 + 12.5 | *assumed* |
| S9, S8, S7, S6 | RN3 pins 2+3, 4+5, 7+8, 9+10 | *assumed* |
| I7, I6, I5, I4 | round pads at x 46.0 + 48.0, 50.1 + 51.8, 53.8 + 55.8, 57.8 + 59.6 | *assumed* |
| S5, S4, S3, S2 | RN2 pins 2+3, 4+5, 7+8, 9+10 | *assumed* |
| I3, I2, I1, I0 | round pads at x 92.5 + 94.5, 96.5 + 98.3, 100.3 + 102.3, 104.3 + 106.0 | *assumed* |
| S1, S0 | RN1 pins 2+3, 4+5 | *assumed* |

In KiCad the solder pads of these wire ends are named after the labels: `WIN0`/`WIP0` … `WIN9`/`WIP9` for the I pairs with the nets `I0-`/`I0+` … `I9-`/`I9+` (`+` = right pad), and `WSA0`/`WSB0` … `WSA9`/`WSB9` with the nets `S0_A`/`S0_B` … (A = left pad). Each pad shares its net with the via or resistor pin it sits on. In the schematic the driver side of bits 4 and 8 is a net of its own, `I4_DRV` before the jumper J22 and `I8_DRV` before the wire link CL-I1 (*traced*); on the board J22 is closed in copper, so there both sides are `I4+`. The other wire ends are named by position: `WL1`–`WL32` next to the left diode matrix, `WR1`–`WR32` next to the right one, `WB1`–`WB8` at the bottom edge near A60, and `WV1`–`WV16` on the round pads at the right edge of the core plane. Each has the net of the copper it sits on.

## Notes on measuring the plane

- Readings are raw: test leads 0.28 Ω, and the probe on an oxidised pad or contact can add some 0.15 Ω (A58). To compare wire lengths, measure wire end to wire end, with no contact in the path (*measured* by the maintainer; the 0.15 Ω *assumed*).
- The chandelier joins a round pad of the upper half with one of the lower half. A reading from a wire end to its contact therefore cannot tell which of the two pads the wire ends on; that came from the photos and the one-bit-per-field logic (*assumed*).
- Photos taken at a low angle from the side show the wires at the combs far better than views from above; the solder-side scan shows the copper hidden under the plane (*assumed*).
- Graphic lines in KiCad are sketches for discussion, not tracks; `board_nets.py` sees only tracks (the maintainer).
- Every probe on the plane risks the thin enamelled wires and the tinning of the pads; measure what decides something, not what only confirms (the maintainer).

## Sources on making core planes

Collected by Claude and the maintainer. The patents are Fabri-Tek's; whether they were used for this module is not known.

| Source | About |
|---|---|
| [US 3,374,525](https://patents.google.com/patent/US3374525A/en), 1965 | placing single cores in the grid |
| [US 3,387,705](https://patents.google.com/patent/US3387705A/en), 1965, and [US 3,395,794](https://patents.google.com/patent/US3395794A/en), 1966 | sorting cores by size |
| [US 3,375,564](https://patents.google.com/patent/US3375564A/en), 1966 | guide plate that leads the needles through the rows, then turned by 90° for the columns |
| [US 3,401,723](https://patents.google.com/patent/US3401723A/en), 1966 | making the threading needles |
| [US 3,427,711](https://patents.google.com/patent/US3427711A/en), 1965 | threading the sense winding |
| [US 3,621,552](https://patents.google.com/patent/US3621552A/en), 1970 | threading with compressed air |
| [US 3,411,077](https://patents.google.com/patent/US3411077A/en), 1964 | testing cores |
| [IBM's ferrite array manufacturing](https://ibm1401.computerhistory.org/IBMCoreArraysIEEEMagnetics1969.pdf), IEEE Transactions on Magnetics, 1969 | winding core planes and stacking arrays, from hand work to machines |
| [Manufacturing Competence](https://archive.org/details/frmiO08zz9YlPOaEyVX5A62yrbOUri), film by General Electric, 1960s | cores shaken into place, a woman threading the wires, test of the planes; from about 13:35, by the description of the archive |
| [Memory Devices](https://www.youtube.com/watch?v=Px9ZfLyeAWU), film by the Bell System, 1959 | memory techniques of the time in general |
| [Coincident Current Ferrite Core Memories](https://ed-thelen.org/comp-hist/Byte/76jul.html), James R. Jones, Byte, July 1976, from p. 6 | how a four-wire memory works and how the author got a core stack without a data sheet to run. Figure 10: select wires that run from field to field, up one and down the next, as in the [model](#model-of-the-plane); figure 11b: the sense winding; figures 12 to 14: test circuits with SN75325, SN75452 (both halves in parallel) and SN7524. His currents (390 to 400 mA per select wire) belong to his stack |

Years are those of the filing.

## Open points

- The size of the cores ([what is known](#size-of-the-cores)). A caliper set to 0.40 mm beside a single core at the edge of the plane would tell 14 mil from 18 mil without touching it. Also open: how the cores switch in the short read time with this current.
- The contacts of the even wire ends `WL2` … `WL32`; the first sheet has one-way values for some of them but no contact.
- The copper path inside the plane: the logic and the photos from the left both give the turn into the other half. Still open: the order within a finger pair (nested or crossed in the bundle). An electrical cross-check, not needed: `WR15`–`WR16` finger to finger against `WR1`–`WR2` (3.605 Ω), with no contact in the path; the mirrored path expects about 0.6 Ω less.
- Which column of the next pair a black wire continues in. Like the order within a finger pair, it decides only where a bit sits in the plane, not the electrics.
- I and S: whether one pair of pads is one winding; the resistance from `WIN9` to `WIP9` would show it.
- The diode matrices: in the copper the two bars of each group reach the same eight wires, and each wire belongs to one group (*traced*, checked by `simulation/tools/check_sim_probe.js`); a diode test from a few wire ends to the group contacts, both polarities, would confirm it on the board.
- The round-trip column of the first measurement sheet: its values lie 0.3–0.5 Ω above the sum of two one-way values. With 0.28 Ω test leads a round trip should read below that sum, as the finger-to-finger values do; the second probe point is not recorded.
