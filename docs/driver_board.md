# Driver board

[← Overview](../README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

How the board works: [circuit structure](driver_board_circuit.md), [one cycle and findings](driver_board_findings.md), [interactive model of one cycle](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html).

## Views

<table>
<tr>
<td align="center" valign="top"><a href="../photos/driver_board_top_dirty.jpg"><img src="../photos/thumbs/driver_board_top_dirty.jpg" alt="Driver board, component side, as found" width="260"></a><br><sub>Component side, as found</sub></td>
<td align="center" valign="top"><a href="../photos/driver_board_top_cleaned.jpg"><img src="../photos/thumbs/driver_board_top_cleaned.jpg" alt="Driver board, component side, after cleaning" width="260"></a><br><sub>Component side after cleaning (compressed air, then isopropanol and a brush)</sub></td>
<td align="center" valign="top"><a href="../scans/driver_board_bottom_4800px.jpg"><img src="../scans/driver_board_bottom_small.jpg" alt="Driver board, solder side, with two blue wires" width="260"></a><br><sub>Solder side, flatbed scan (4800 px wide, 2.8 MB). Two blue wires, glued down like the rest of the factory work: IC25 pin 10 to IC33 pin 10, and IC28 pin 3 to IC30 pin 5.</sub></td>
</tr>
</table>

Click an image for the full-size version.

### KiCad layout

<a href="net_highlight/driver_board_copper.jpg"><img src="net_highlight/driver_board_copper_small.jpg" width="520" alt="Traced copper of the driver board over the backlit photo"></a>

*The traced copper over the backlit photo: front copper red, back copper blue, pads and vias ochre, the supply nets with a faint glow. Drawn from `kicad/driver_board/driver_board.kicad_pcb` by `tools/net_highlight.py --stills` (written by Claude), the photo is the reference image the maintainer aligned on layer User.2 of the board. The interactive version, one net at a time: [nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html?board=driver&side=backlit).*

## Part numbers

| Item | Value |
|---|---|
| Bottom copper | Fabri-Tek logo, 185-0327-00 REV 00E, 130-1528-00 REV F (`photos/driver_board_part_number.png`) |
| Bottom copper, line under the "F" | thicker at one end: an arrow for the direction of wave soldering, or a blob of tin on the line (*assumed*, the maintainer leans towards the arrow); drawn as an arrow in KiCad |
| Bottom copper, second mark | "UCI" and "1" in a broken triangle, maker not known (same photo) |
| Ink stamp, solder side | octagon with FTI, R, I, 4, MECH, LOT ACCEPT; an inspection stamp, *assumed* from the words (same photo) |
| Printed | 190-1337-00 REV 00P, HK1267, 185-0327-01 REV (letter not legible), numbers *read* by the maintainer (27 December 2026) (`photos/driver_board_top_cleaned.jpg`) |

Logo, UCI mark, stamp and numbers are drawn on the KiCad board as well. The logo and the marks are redrawn, not traced; their footprints are in `kicad/driver_board/umacore.pretty/`. The stamp and the one of the [core board](core_board.md#part-numbers), with a 5 instead of the 4, are there at their original size too, for printing and mirrored for making a rubber stamp: [`kicad/stamp/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/stamp).

## Condition

The solder side is in good shape. The component side lay dusty and partly damp: rust on the IC leads, the tinned copper tracks visibly corroded but not broken through (`photos/driver_board_top_dirty.jpg`). This is the board that needs the work; the core board looks much better. *Seen by the maintainer:* taking out CR17 (20 December 2026) lifted a track; repairable, but the board is to be rebuilt anyway (see [Replica](#replica)). The parts taken out for measuring are not back in their places; they are kept in an envelope, and R28 is still held by one lead (27 December 2026). The original cannot run in this state.

<table>
<tr>
<td align="center" valign="top"><a href="../photos/driver_board/cr17_lifted_track.jpg"><img src="../photos/driver_board/cr17_lifted_track.jpg" alt="CR17 standing askew between corroded tracks, a loose track end beside it" width="340"></a><br><sub>CR17 and the lifted track beside it</sub></td>
<td align="center" valign="top"><a href="../photos/driver_board/cr19_r28.jpg"><img src="../photos/driver_board/cr19_r28.jpg" alt="Broken glass diode CR19 and the resistor R28 with one lead out of its hole" width="420"></a><br><sub>CR19, broken in two, and R28 with one lead out</sub></td>
</tr>
</table>

Before the parts could be read, the component side was cleaned: dust blown off with compressed air, then isopropanol and a brush.

## Parts

Markings as read on the parts by the maintainer and entered in the KiCad project (`kicad/driver_board/driver_board.kicad_pcb`). Functions from the traced circuit, see [circuit structure](driver_board_circuit.md); *assumed* marks a reading that is not confirmed.

| Ref | Marking | Part | Function |
|---|---|---|---|
| IC1–IC12 | SN75325N | 12 × memory core driver | group and line switches for the drive lines |
| IC13–IC16 | SN7442AN | BCD-to-decimal decoder | address decoders, select the drivers |
| IC19 | SN7475N | 7475, 4-bit latch | address latch |
| IC20, IC21 | SW7475-J | 7475, 4-bit latch | address latches |
| IC34 | SN74122N | retriggerable monoflop | cycle monoflop: holds the address, enables the strobes |
| IC18, IC31, IC36 | not legible, grey plastic, only "73" visible | 74121 monoflop, identified by its wiring | *assumed:* IC31 read pulse, IC36 write pulse, IC18 window on A71/A72; IC36: see the diode test in the resistor notes |
| IC17, IC23–IC26 | Sprague US7404A, U97404A | 7404, hex inverter | inverter delay lines |
| IC32, IC35 | SN74H04N | 74H04, hex inverter | logic around the delay lines and the control inputs |
| IC33 | none left | 7411, triple 3-input AND, identified by the maintainer from the circuit; 7411, 74H11 or 74LS11 open, see [findings](driver_board_findings.md#open-points) | enables the strobes, sets the start of the write strobe |
| IC27, IC30 | 74H00, 9H00 | 74H00, quad NAND | trigger and tap logic |
| IC28 | SN7437N | quad NAND buffer | driver strobes, latch enable |
| IC29 | SN74H50N | expandable AND-OR-invert | one gate selects what starts IC36, the other ends the cycle |
| IC22 | SN75453BP | dual peripheral driver | drives TR1 (→ A32, the negative supply of the sense amplifiers on the core board, *traced*) |
| CR1–CR16 | 1N4150 | switching diode | source side of the line switches |
| CR17 | not read | Zener diode; *measured* taken out (20 December 2026): 0.71 V forward, 4.597 V breakdown | VCC_TIM to GND; with R13 *assumed* a shunt regulator |
| CR18 | 1N4150 | switching diode | TR1 → A32 |
| CR19 | 1N4150 | switching diode; the glass was splintered, the maintainer then broke it completely in a test (reported 27 December 2026), has to be replaced | clamps the clear pulse of IC34 (C22/R27) |
| TR1 | `0514-00`, logo like a T, date code 7324 | pulse transformer, 4 pins; type not found, probably a house number. *Measured* taken out (20 December 2026): windings 1–2 and 3–4, about 0.19 Ω DC each (22 December 2026, test leads nulled), 1184.0 and 1182.6 µH at 1 kHz, MΩ between them; on the oscilloscope (21 and 22 December 2026) 1:1, pins 1 and 4 like ends, saturation from about 40–45 µVs. Replacement data in [timing in detail](driver_board_timing.md#tr1-the-pulse-transformer) | driven by IC22, out on A32 through CR18 |

Capacitors, as read by the maintainer on 15, 17, 19 and 20 December 2026; all measured parts were taken out first:

| Ref | Marking | Value | Where |
|---|---|---|---|
| C2, C3, C13, C14, C15, C17–C20, C26, C27 | 0.01M, on the back X5F 50V | 10 nF ±20 %, green ceramic disc. *Measured* 20 December 2026: 11.43 nF and 346 kΩ at 1 kHz, 12.1 nF at 120 Hz, one reading reported for C2, C3, C13, C14, C15, C17–C20, C27 and the part the KiCad project calls C26. That part is the green disc beside IC35/IC36: its own silkscreen label is covered by a via and reads only "C2…" (*read*), and the printed "C26" next to it marks an empty position (empty nearby as well: CR20, R32), so the KiCad label C26 is a stand-in | decoupling on +5V (C2, C13, C15, C18–C20, C26), VCC2 (C14, C17) and VCC_TIM (C3, C27) |
| C16 | CM05FDD 101J03, *read* taken out on 19 December 2026 | 100 pF ±5 % by the marking, 99.3 pF *measured* 19 December 2026, taken out; mica, D = 500 V in the Cornell Dubilier dipped mica code ([catalog](../README.md#references)); case clearly larger than the "100G" parts (*seen by the maintainer*) | timing of IC18, with R33 |
| C21, C23, C24, C25 | 100G | C25: 100 pF, *measured* 19 December 2026 with a Voltcraft LCR 4080 at 1 kHz, taken out. C21, C23, C24: not measured, *assumed* 100 pF like C25 (same type, same marking); mica, military style; the marking is the value in pF plus a tolerance letter, *assumed* G = ±2 % | timing of IC31, IC34, IC36; C25 on the IC33 pin 2 divider |
| C22 | Hi-Q (read as "111-Q") CK60AX, 471K, 7035; read again on 20 December 2026 as CK60AX471K, 7036 | 470 pF ±10 %, ceramic disc; *measured* 452.6 pF at 1 kHz, 459 pF at 120 Hz | edge pulse that clears IC34 |
| C7, C9, C10, C12 | – | not fitted; entered as 10 nF in the KiCad project | parallel to the source resistor pairs, see [circuit](driver_board_circuit.md#drive-switches-sn75325) |
| C1 | CS13B, 336K, Sprague, 7330 | 33 µF ±10 %; *measured* 34.9 µF | +5V |
| C4 | CS13B, 0336 (or 5) K, Sprague, 7334 | 33 µF ±10 %; *measured* 32.14 µF | VCC_TIM |
| C6 | CS13B, 3794, Z or 2, 15 µF, K, 20 V | 15 µF ±10 %, 20 V; *measured* 15.77 µF | VCC2 |
| C11 | read as WL58020156A, 7326; reading not certain | 15 µF; *measured* 16.88 µF | VCC2 |
| C5 | CS13B (one letter not certain), 336K; read on 20 December 2026 as 0336K, 33 µF, 10 V | 33 µF ±10 %, 10 V by the marking; *measured* 22.59 µF, 32 % low, outside the tolerance. The code CS13BC336K is 33 µF, 10 V (C = 10 V, see below), and "33 µF 10 V" is printed in plain text as well, so a misread value is unlikely; *assumed:* the part has lost capacitance | +5V |
| C8 | 15 µF, 10 %, 20 V DC, Sprague (read on 20 December 2026) | 15 µF ±10 %, 20 V; *measured* 16.02 µF | VCC2 |

CS13 is a military style of solid tantalum capacitor; a surplus dealer lists CS13BC336K as 33 µF 10 V ±10 %, CS13BE156K as 15 µF 20 V and CS13BF156K as 15 µF 35 V, each with an M39003 alternate ([Standard Radio](https://www.standardradioelec.com/cs13bc336k), checked 20 December 2026). M39003/01 is the style CSR13, which Vishay describes as hermetically sealed, axial solid tantalum like its Sprague 150D ([Vishay 150D](https://www.vishay.com/en/product/40015/)). So the second letter is the voltage (C 10 V, E 20 V, F 35 V), 336K = 33 µF ±10 %, and C1, C4, C5, C6 are tantalum, not aluminium electrolytics; *assumed* C6 = CS13BE156K from its printed 15 µF 20 V. New old stock is still offered (the same dealer lists over 3000 CS13BC336K from several makers, Sprague among them). *Seen by the maintainer:* round axial metal cases; hermetic solid tantalum parts (Sprague 150D style) look like that too, so the case does not decide it, the CS13 code does. A test that would: the dissipation factor at 120 Hz, a few percent for solid tantalum, clearly more for an old aluminium electrolytic. *Assumed:* all of C1, C4, C5, C6, C8, C11 only buffer supply rails, so their exact values do not matter; what matters is leakage and that none is shorted. C5 does not fit its marking (see the table).

Resistors, state of 20 December 2026. "In circuit" says how a value can be checked without taking the part out: on the unpowered board, measure once, then again with the probes swapped; equal readings mean no semiconductor junction is in parallel. The open-circuit voltage of the ohms range should be below about 0.4 V.

| Ref | Value | Source | Function | In circuit |
|---|---|---|---|---|
| R1–R12 | 270 Ω ±10 % | colour bands *read* (22 December 2026) as red or orange, pink, brown or yellow, grey or silver, alike on all twelve and faded to different degrees; *assumed* red, violet, brown, silver, with the violet faded to pink. R7 *measured* 285.9 Ω in circuit, 6 % above 270 Ω, inside ±10 % | base drive of the SN75325 (pin 13 to VCC2) | yes; R7 done |
| R13 | 80.6 Ω ±1 %, 2.5 W | *read*; 80.29 Ω *measured* taken out | feed of VCC_TIM | done |
| R14, R16, R18, R20 | 33.2 Ω ±1 % | *read*, RCL NT2C | source current per switch group, in parallel with the small partner | no, in parallel by design |
| R15, R17, R19, R21 | 82 Ω, ~150 Ω, 220 Ω, ~130 Ω | colour bands *read* (two hard to read); pairs *measured* in circuit, see [circuit](driver_board_circuit.md#drive-switches-sn75325) | trims the source current per group | not taken out: the value follows from the pair reading and the 33.2 Ω ±1 % partner, lifting a leg would risk the board |
| R22, R24 | 3.0 kΩ ±1 %, 1.24 kΩ ±1 % | *measured* in circuit (22 December 2026): 2.995 kΩ and 1.241 kΩ, 4.2135 kΩ across both; *read* RN55, maker OMF (R22) and RN55D, CGW (R24), value codes not read; 1.24 kΩ *assumed* as the E96 value nearest the reading | timing of IC31 (read pulse) | done |
| R23 | 330 Ω ±10 % | colour bands *read* (22 December 2026) as yellow, yellow, brown, silver; 440 Ω is not an E12 value, *assumed* orange, orange, brown, silver with the orange faded, i.e. 330 Ω ±10 %; 338 Ω *measured* in circuit | pull-up on IC29 1Y ahead of C22 | done |
| R25, R26 | 330 Ω ±10 %, 390 Ω | R25: same bands as R23, 440 Ω is not an E12 value, *assumed* orange, orange, brown, silver with the orange faded, i.e. 330 Ω ±10 %; *measured* in circuit 335 Ω or 291.8 Ω depending on the polarity, so a junction lies in parallel in one direction. R26: 396 Ω *measured* in circuit; bands orange, white, brown, read by Claude off the maintainer's photo (*assumed*) | divider from +5V to IC33 pin 2, enables the strobes above about 3.7 V | R25 only with one leg lifted |
| R27 | 130 Ω | *measured* 130 Ω in circuit (22 December 2026); bands not read | with C22 the clear pulse of IC34 | done |
| R28 | 47.5 kΩ ±1 % | *read* 4752F, RN55D, CGW (22 December 2026) | timing of IC34 | done |
| R29, R30 | 2.97 kΩ, 1.21 kΩ ±1 % | R29 *measured* 2.966 kΩ in circuit with one leg of R30 lifted (22 December 2026), not a CGW part, value code not read; R30 *read* 1211F (1.21 kΩ ±1 %, CGW) | timing of IC36 (write pulse) | R29 done; R30 only with one leg lifted, see below |
| R31 | 1.2 kΩ ±5 % | *measured* 1.24 kΩ in circuit (22 December 2026); gold tolerance band on the maintainer's photo | pull-down on A24 | done |
| R33 | 1.8 kΩ ±5 % | *read*; 1.83 kΩ *measured* taken out | timing of IC18 | done |

*Measured by the maintainer* (22 December 2026): R30 read 859 Ω in circuit, which is what 1.21 kΩ in parallel with R29 gives. Diode test with R30 lifted: IC31 shows 0.668 V from pin 11 (+) to pin 14 and nothing the other way; IC36 shows nothing from pin 11 in either direction; pin 9 shows about 0.7 V on both. IC36 is to be checked before it is used again. Whether R29 is a 3.0 kΩ part just outside 1 % or a 2.94 kΩ part is open. For a new board take 3.0 kΩ, the nearest E24 value (*calculated*); the [simulation](../simulation/netlist_simulation.md) of this board uses the measured 2.966 kΩ. Critical for the function: R14–R21 (they set the core current), R25/R26 (strobe enable), and the timing resistors R22, R24, R29, R30, R33.

No sense amplifiers and no inhibit drivers on this board; both are on the core board (see [core board](core_board.md)).

IC18, IC31 and IC36 carry no legible type, only "73", probably the date code (1973). Their wiring fits a 74121 pin for pin, with the timing resistor and capacitor on pins 10/11 and Rint (pin 9) open, so they are entered as 74121. Of their timing parts R22, R24, R29, R30, R33 and C16 are measured or read; C21 and C24 are taken as 100 pF like C25, same type and marking (see the resistor table above and [timing in detail](driver_board_timing.md)).

## Connections to the core board

The driver board is plugged onto stiff, hammer-head shaped pins staked into the core board. The mating spring contacts are soldered one by one into slots milled into the FR4, presumably plated through, without a housing or frame. Two rows, along the top and bottom edge in the photos above, along the left and right edge in KiCad. Both boards are screwed together as one stack, with standoffs (4 mm diameter) between them. A nylon screw in the middle of the board (H5 in KiCad) keeps the two boards from touching, e.g. under vibration. *Assumed:* like the military-style capacitors, a sign that the module was built for a harsher environment than an ordinary core memory.

### Spring contacts

The maintainer identified the contacts as **AMP MODU I female contact, vertical, TE 963846-1** (TE customer drawing 963846, rev. C, 2024; the outer dimensions match the parts on the board). The drawing gives a body of max. 2.4 × 3.2 mm and a minimum pitch of 3.18 mm between contacts.

The pins on the core board measure about 0.84 × 1.65 mm (maintainer, caliper, tinned; 1.67 mm in the series [below](#contact-and-hole-geometry)). That fits the AMPMODU MOD I posts of 0.79 × 1.57 mm.

Availability (December 2026, checked by the maintainer): the 963846-1 is still listed, but only in bulk, minimum order 24 000 pieces at about 0.21 € each. Broker listings exist (integrated-circuit.com, ariat-tech.de), stock not confirmed. Taking the contacts out of the original board would work too, but means desoldering on the original (see [Desoldering](#desoldering)).

### Candidate replacement: TE 87003-2

**TE 87003-2** (Receptacle, MOD I, standard pressure, type B; TE customer drawing 87003, rev. J, 2000) is available at Mouser (571-87003-2, December 2026: about 12 500 in stock, from 1 piece, about 0.35 € each at 100).

Compared with the 963846 (all values from the two TE drawings):

| | 963846 (original) | 87003 |
|---|---|---|
| Pin entry | from below, through the board | from the top |
| Body length | 7.6 mm | 7.62 mm |
| Contact section | 1.6 mm | 1.60 mm |
| Body cross-section | max. 3.2 × 2.4 mm | max. 3.18 × 2.36 mm |
| Solder tails | 3.1 mm long, 1.6 mm wide, curled under the board | 2.84 mm long, max. 1.02 mm wide, straight |
| Board layout per TE | rectangular cut-outs 1.65 × 3.3 mm, pitch ≥ 3.18 mm, web ≥ 0.5 mm | round holes Ø 3.18 mm, pitch ≥ 3.81 mm |

**Entry direction.** The two boards sit back to back: the solder sides face each other, the core board pins go through the driver board into contacts on its component side. A replica can mount the 87003 the other way round, on the solder side with the opening towards the core board. The board spacing then follows from the contact height; since the driver board is rebuilt anyway, standoffs or screws can be chosen to suit.

**Board cut-out.** The round Ø 3.18 mm holes at 3.81 mm pitch TE recommends do not fit the 3.175 mm pitch. Plated rectangular slots like on the original board and in the 963846 drawing do. The maintainer's estimate from the 87003 drawing: narrow the slot to about 1 mm, so that the 1.02 mm tails centre the contact and the opposite side rests on the board. The tails are then bent over and soldered all round, with a pad on all layers. Not as firm as the curled tails of the original, but the stack will be plugged together fewer than ten times.

Not checked yet: whether the 87003 grips the core board pins (0.84 × 1.65 mm) and how it sits in a 1 mm slot. A few samples are to be ordered and tried on the test plate.

### Other candidates

At most two boards will be built, and how many depends on how many of the old ICs can be found. That rules out anything sold only by the thousand.

- RS: MOD I PCB receptacle 86448-1, only as a reel of 5000 (about 1 940 €); not an option for two boards.
- Broker listings of the 963846-1 (see above): unlikely to have real stock.
- Zierick 1193, bottom-entry box receptacle; no shop found so far, only a German distribution partner.

### Contact and hole geometry

Measured by the maintainer with a caliper, all values outside edge to outside edge, on the core board unless noted. Centre values are Claude's, derived by subtracting the pin width (0.84 mm along the row, 1.67 mm across).

| Item | Measured | Centre to centre |
|---|---|---|
| Pitch within a block | 73.86 mm over 24 pins (A36–A59), 42.18 mm over 14 pins (A60–A73) | 3.175 mm (1/8 in) |
| Left row A1–A35 | 134.25 mm | 133.41 mm |
| Right row A36–A73 | 134.20 mm | 133.36 mm |
| Across the rows | 146.48 (A1–A36), 146.50 (A35–A73), up to 146.76 further in | about 144.8 mm |
| Board outline, core board | 152.68 × 152.45 mm (a second measurement, used in KiCad: 152.71 × 152.54 mm) | |
| Board outline, driver board | 152.30 × 152.46 mm | |

Block structure: left row 35 contacts in blocks of 5, 2, 3, 6, 3, 3, 5, 8 (from A1); right row 38 contacts in blocks of 24 and 14 (from A36). The block positions in the left row come from measurements on the driver board's sockets, not on the core board pins, and are less certain.

Mounting holes of the core board, named after the nearest contact. Measured: hole diameter and the web between hole and board edge; the centre is web plus radius.

| Hole | Ø | Centre to side edge | Centre to top/bottom edge |
|---|---|---|---|
| A1 (top left) | 2.55 mm | 5.08 mm | 5.25 mm |
| A36 (top right) | 2.66 mm | 5.54 mm | 5.25 mm |
| A35 (bottom left) | 2.75 mm | 4.90 mm | 5.42 mm |
| A73 (bottom right) | 2.75 mm | 5.38 mm | 5.23 mm |

Hole spacing, centre to centre. Driver board: standoffs measured outside to outside, minus 4 mm.

| Side | Core board holes | Driver board standoffs |
|---|---|---|
| Top, A1–A36 | 142.07 mm | 141.88 mm |
| Right, A36–A73 | 141.97 mm | 142.00 mm |
| Bottom, A35–A73 | 142.41 mm | 142.33 mm |
| Left, A1–A35 | 141.79 mm | 142.42 mm |

Both agree within 0.2 mm on three sides and differ by 0.6 mm on the left. Presumably the play of the screws in the holes takes that up; not checked.

The socket opening is about 2.53 mm wide against a pin width of 1.67 mm (maintainer's measurement), which leaves roughly ±0.4 mm play per side.

### Placement in KiCad

The contacts were first placed from the scan. The caliper measurements showed that the scanned layout is stretched by about 1.2 % along the rows (pitch about 3.2 mm instead of 3.175 mm), which adds up to roughly 1.6 mm over a row.

The contacts are now placed from the measurements above. Board outline and mounting holes were moved as one block so that the contacts had to move as little as possible (0.66 mm on average, 1.26 mm at most). The tracks to the contacts are adjusted to these positions.

Before a replica is ordered, the contact pattern is checked on a printed or milled test plate pushed onto the core board pins. In KiCad the contacts are TE 87003-2 receptacles in plated slots (own footprint in `kicad/driver_board/umacore.pretty`, first written by `tools/make_te87003.py`); slot and pad sizes are estimates, to be checked on the test plate.

## Replica

The driver board will be replicated. The original may still work once its parts are back in and CR19 is replaced, but IC36 has to be checked first ([parts](#parts)), the component side is corroded and taking out CR17 already lifted a track. The KiCad layout is kept clean for that, with the wires, added tracks and cuts of the original worked in.

The replica is to be 1:1, not a redesign. In a core memory the layout is part of the circuit: current loops, ground routing and line lengths shape the drive currents and their edges. With the original routing the replica should behave like the original without re-tuning. The critical mechanical parts are the spring contacts and the milled slots for them (see [Spring contacts](#spring-contacts)).

The original board stays as it is. Old-stock parts for the replica are being bought ([parts sourcing](parts_sourcing.md)); whether some of the original ICs move over is open.

### Lettering

In KiCad the names of the parts stand where the original has them printed, as far as they can be seen in the [photo](../photos/driver_board_top_cleaned.jpg) (read off by Claude, *assumed*) and the place is free; the others stand next to their part. They read in two directions, the same as on the original. All are 1.0 mm high with a 0.15 mm line; [PCBWay](https://www.pcbway.com/capabilities.html), the manufacturer looked at so far, gives 0.8 mm and 0.15 mm as lower limits (December 2026). `tools/check_silkscreen.py` checks that no label is cut off, covered or nearer to another part of its kind; run it again after moving parts or updating footprints from the library.

- Only on the KiCad board, not seen in the photo: H1–H5 and the K at the cathodes.
- Names of contacts: A1, A5, A10, A15, A20, A25, A35, A36, A45, A55, A60 and A73, the ones Claude finds in the backlit photos of the original (*assumed*; the photos are not in the repository). The other contacts have none there.
- Only on the original, by Claude's reading of the photos (*assumed*): J1–J10 and places of parts that are not fitted. They stay off the KiCad board (maintainer); one of those places is R32.
- J1–J10 are the vias of the ten latched address lines beside IC19 (J1, J2), IC20 (J3–J6) and IC21 (J7–J10). The vias and their nets are on the KiCad board, the names are missing, and so are the six pads opposite J1–J6; both stay off (maintainer). Most likely places for wires instead of the latches (*assumed*), see [J1–J10](driver_board_circuit.md#j1j10-wires-instead-of-the-latches).
- The outlines of the parts are drawn with 0.15 mm lines, on the board and in the footprints of `kicad/driver_board/umacore.pretty` it uses. They run over 52 pads of neighbouring parts (R2–R6 and R8–R12 with the IC below each, CR18 with IC22, CR19 with IC30; the script lists them with `--outlines`). For the Gerber files, KiCad can leave out the lettering over solder mask openings.

### Manufacturer and surface

Not decided. The maintainer thinks of FR4 with black lettering and wants the look of the original: tinned tracks, no solder mask. What PCBWay offers for a standard board (December 2026):

| Choice | Look and use |
|---|---|
| no solder mask, HASL (hot-air tinning) | all copper tinned, nearest to the original; solder bridges form more easily. Clear lacquer can go on after soldering, with the contacts covered (*assumed*, not tried) |
| clear solder mask, HASL | costs extra; the tin goes on after the mask, so the tracks stay copper-coloured below it and only the pads are tinned (*assumed*) |
| gold (ENIG) | smooth, hardly corrodes, farthest from the original (*assumed*) |

- To ask before ordering: whether black lettering prints well on a board without solder mask.
- KiCad's DRC shows 0.015 mm between the copper scissors at the cut track of IC26 and one end of that track, below PCBWay's 0.1 mm. It stays (maintainer): even if the two touch, the ends of the track stay apart. Worth a note with the order.

### Desoldering

Kept to a minimum. Rusted leads can break off right at the package when heated and pulled, and the old board should not be stressed more than necessary. The top-side tracks were taken from the backlit images (`stitched/`) and continuity measurements instead of removing parts.

Parts availability for this board: see [parts availability](parts_availability.md).
