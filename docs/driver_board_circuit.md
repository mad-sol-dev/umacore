# Driver board: circuit structure

[← Driver board](driver_board.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

Based on the KiCad board and schematic (`kicad/driver_board/`, state of 27 December 2026). Both sides are traced; open points are listed at the end. How the parts work together in time is in [one cycle and findings](driver_board_findings.md), and one cycle step by step in the [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html).

Pin functions: SN75325 from the TI Memory Interface Data Book 1977, p. 198. TTL parts from the standard TI pinouts; every IC's supply pins land on the supply nets listed below, which confirms the pin assignments.

## Overview

The board is an address decoder and drive-line switch for a 1024-word core plane, plus the timing that sequences a memory cycle.

```mermaid
flowchart LR
  ADR["A13–A22<br>10 address lines"] --> LAT["IC19, IC20, IC21<br>7475 latches"]
  LAT -->|2 bit| D13["IC13 7442"] --> G1["IC1 + IC7 75325<br>group switches"] --> C1["A36–A43"]
  LAT -->|3 bit| D14["IC14 7442"] --> L1["IC2+IC8, IC3+IC9 75325<br>line switches, CR1–CR8"] --> C2["A44–A51"]
  LAT -->|3 bit| D15["IC15 7442"] --> L2["IC4+IC10, IC5+IC11 75325<br>line switches, CR9–CR16"] --> C3["A52–A59"]
  LAT -->|2 bit| D16["IC16 7442"] --> G2["IC6 + IC12 75325<br>group switches"] --> C4["A60–A67"]
  CYC["A24 cycle start<br>A4, A5, A6 enables"] --> M34["IC34 74122<br>cycle monoflop"]
  M34 -->|latch enable via IC28| LAT
  M34 --> TIM["IC31, IC18, IC36 74121<br>+ inverter delay lines"]
  TIM -.->|read and write strobes| G1 & L1 & L2 & G2
```

## Address path

Ten address lines come in on A13–A22 and are held in three 7475 latches (IC19: 2 bits, IC20 and IC21: 4 bits each). All latch enables share one net, `LATCH_EN`, driven by IC28 pin 3 (7437 NAND buffer).

The latched bits feed four 7442 decoders, with the unused high inputs tied to ground:

| Decoder | Inputs | Outputs used | Drives |
|---|---|---|---|
| IC13 | IC19 1Q, 2Q (2 bit) | 0–3 | IC1 + IC7 |
| IC14 | IC20 3Q, 2Q, 1Q (3 bit) | 0–7 | IC3 + IC9 (0–3), IC2 + IC8 (4–7) |
| IC15 | IC21 2Q, 1Q, IC20 4Q (3 bit) | 0–7 | IC5 + IC11 (0–3), IC4 + IC10 (4–7) |
| IC16 | IC21 4Q, 3Q (2 bit) | 0–3 | IC6 + IC12 |

<div style="overflow-x:auto"><a href="schematics/driver_board_x_lines.svg"><img src="schematics/driver_board_x_lines.svg" alt="Schematic of the X lines: latch, decoder, switches, diodes" style="max-width:none"></a></div>

*The X lines from the KiCad schematic; the Y lines and the groups are built the same way. Scroll sideways, or click it to open it alone.*

That is 5 bits for each of two drive directions: 32 × 32 = 1024 addresses. IC13/IC14 drive the X wires and IC15/IC16 the Y wires: on the core board, the X line switch contacts (A44–A51) reach the wires of the left diode matrix CL-X00 and the Y ones (A52–A59) the wires of the right one, CL-Y00 (*measured* by the maintainer, continuity; see [core plane wiring](core_plane.md#the-four-kinds-of-wire)). The group contacts A36–A43 and A60–A67 go to the diode bars there (*traced*, see [bars and contacts](core_plane.md#bars-and-contacts)).

### J1–J10: wires instead of the latches

The original has the names J1–J10 printed beside the three latches. The question was what they are for, and what a bridge there would change. Most likely they are places for ten wires that replace the latches in a cheaper version of the board (*assumed*).

<a href="../photos/driver_board/j3_j10_latches.jpg"><img src="../photos/driver_board/j3_j10_latches.jpg" width="620" alt="IC20 and IC21 lit from behind: J3 to J10 above them, a second row of round pads below, short printed lines at both edges of the ICs"></a>

*IC20 and IC21, component side, lit from behind (the maintainer's photo). Thin printed lines come out from under both edges of the ICs, each between a J place and the pad opposite.*

Each J place is a via on a latched address line (*traced*). By Claude's reading of the photos and the [scan of the solder side](../scans/driver_board_bottom_4800px.jpg), each has a second pad straight across the IC, about 12.7 mm (0.5 inch) away, with a printed line between the two (*assumed*):

| Place | Latched side | Pad opposite | Source for the pad opposite |
|---|---|---|---|
| J1, J2 | X G0, X G1 | X G0, X G1 (IC19 pins 2, 3) | pad and its track to the pin *assumed* (photo), net of the pin *traced* |
| J3, J4, J5, J6 | X L2, X L1, X L0, Y L2 | X L2, X L1, X L0, Y L2 (IC20 pins 2, 3, 6, 7) | pad and its track to the pin *assumed* (photo), net of the pin *traced* |
| J7, J8 | Y L1, Y L0 | **Y L0, Y L1**, crossed | *traced* |
| J9, J10 | Y G1, Y G0 | Y G1, Y G0 | *traced* |

What a wire along the printed line would do (*assumed*, worked out from the traced nets and the function of the 7475):

- **Latch left out:** the address goes straight to the decoders. Nothing holds it any more, so the control has to keep it still until `CYCLE_BUSY_N` goes high again, about 980 ns (*calculated*, see [simulation](../simulation/netlist_simulation.md#one-cycle)). With the latches it is enough from 7 to 32 ns after the start edge (*calculated*). If it changes between reading and writing, the word is written back to another place and two words are damaged. The timing does not need the latches, `LATCH_EN` also feeds IC30 and stays in use.
- **J7 and J8 crossed:** Y lines 1 and 2 and Y lines 5 and 6 change places. The control does not notice, as it writes and reads the same way. Only a content written with latches would then be found at other addresses.
- **Latch fitted:** no useful setting. Each output of the 7475 would work against the control on the same line: a bit could stick, and while the latch holds, a new address meets the old one. At J7 and J8 two different bits would be tied together.

For this reading: the pads in pairs, the printed lines, and that the core board also calls its [factory options](core_board.md#wire-links-and-jumpers) J. Against test points: they would need neither a second pad nor a line. Against another configuration: a bridge does nothing but go around the latch. What does not fit so well is the crossing at J7 and J8; perhaps it only made the tracks easier. On this board all three latches are fitted and the photos show no wire, so the option is not used.

## Drive switches (SN75325)

The twelve SN75325 work in pairs. Each decoder output goes to a source-select input of one chip and a sink-select input of its partner, so one address selects one line end as source in one chip and as sink in the other. Which of the two is switched on is set by the source strobe S1 and the sink strobe S2, i.e. the direction of the current (read or write).

- **Line switches** (IC2/IC8, IC3/IC9, IC4/IC10, IC5/IC11): each output pin pair drives one connector line, the sink output directly, the source output through a diode (CR1–CR16). 16 lines on A44–A59.
- **Group switches** (IC1/IC7, IC6/IC12): outputs go straight to the connector, A36–A43 and A60–A67. No diodes on this board; the diode matrices of the plane are on the core board (*traced*).

Supply of the drivers: VCC1 (pin 9) on +5 V, VCC2 (pin 16) on the drive supply (A73). Node R (pin 13) of every driver goes through its own resistor R1–R12 (270 Ω, see [parts](driver_board.md#parts)) to VCC2, and Rint (pin 12) is left open everywhere. The data sheet recommends this external resistor for source currents above 375 mA, but that limit holds for 15 V on VCC2. At the 6 to 7 V here the 575 Ω inside the IC would not even do for 100 mA, so the external one is needed for the 160 to 190 mA of a drive line as well (*calculated*, see [values](core_board.md#temperature-compensation)). The source collectors (pin 1) are tied together per switch group and fed from VCC2 through two resistors in parallel: a large RCL resistor (7–8 mm diameter, marked 33.2 Ω) and a small one next to it. The small ones differ from group to group. *Assumed:* they were selected at test to trim the drive current of each group.

Measured in circuit by the maintainer, board unpowered, multimeter minimum function; 0.21 Ω for the test leads subtracted. The small resistor is calculated on the assumption that every large one is exactly 33.2 Ω; 1 % off there moves the result by 5–10 %.

| Pair | Drivers | Measured | Without leads | Small resistor, calculated | Colour bands |
|---|---|---|---|---|---|
| R14/R15 | IC2/IC8, IC3/IC9 | 24.061 Ω | 23.85 Ω | 85 Ω | grey-red-black, 82 Ω |
| R16/R17 | IC1/IC7 | 27.285 Ω | 27.08 Ω | 147 Ω | hard to read, *assumed* 150 Ω |
| R18/R19 | IC6/IC12 | 28.916 Ω | 28.71 Ω | 212 Ω | red-red-brown, 220 Ω |
| R20/R21 | IC4/IC10, IC5/IC11 | 26.906 Ω | 26.70 Ω | 136 Ω | hard to read, *assumed* 130 Ω |

The groups end up about 20 % apart (23.9 to 28.7 Ω). A replica should keep the values per group.

Each resistor pair has a capacitor position in parallel, not fitted at the factory: C7 (R14/R15), C9 (R16/R17), C10 (R18/R19), C12 (R20/R21). *Assumed:* speed-up capacitors, which would bypass the resistors at switch-on and steepen the current rise against the line inductance; the current rise was evidently fast enough without them. They are in the KiCad project, marked not fitted. A replica should keep them.

## Timing

How these parts work together in a cycle, with timing sketches and the open questions, is in [one cycle and findings](driver_board_findings.md).

The four blocks that make a cycle, from the KiCad schematic:

<div style="overflow-x:auto"><a href="schematics/driver_board_cycle_window.svg"><img src="schematics/driver_board_cycle_window.svg" alt="Schematic of the cycle window, IC34" style="max-width:none"></a></div>

<div style="overflow-x:auto"><a href="schematics/driver_board_read.svg"><img src="schematics/driver_board_read.svg" alt="Schematic of the read pulse, IC31 and delay line 1" style="max-width:none"></a></div>

<div style="overflow-x:auto"><a href="schematics/driver_board_write.svg"><img src="schematics/driver_board_write.svg" alt="Schematic of the write pulse, IC36 and delay line 3" style="max-width:none"></a></div>

<div style="overflow-x:auto"><a href="schematics/driver_board_cycle_end.svg"><img src="schematics/driver_board_cycle_end.svg" alt="Schematic of the end of the cycle" style="max-width:none"></a></div>

- **IC34 (74122)**: cycle monoflop. B1 comes from A4 through two inverters of IC35 (the same net goes out on A1), B2 from A24 with pull-down R31, A1/A2 from IC30 (A5 or A6, each together with IC34 Q; these nets also go out on A25 and A26). Its Q closes the address latches through IC28A, enables both strobes while it is high (through IC33 gate 1 and IC28) and goes out on A23 through IC35. Q̄ (pin 6) drives nothing: its track to IC30 pins 2 and 5 is cut at the factory, and a wire from IC28 pin 3 to IC30 pin 5 feeds both instead (see [timing in detail](driver_board_timing.md#the-second-factory-change-at-ic34ic30)). Clear comes from IC35 pin 6, an edge pulse formed by C22/R27/CR19 from IC29 pin 8 at the end of delay line 3.
- **IC18, IC31, IC36 (74121)**: the markings are not legible; the wiring fits a 74121 pin for pin: timing capacitor between pins 10 and 11, timing resistor on pin 11, Rint (pin 9) open, inputs on 3/4 (A1/A2) and 5 (B), outputs on 6 (Q) and 1 (Q̄), supply on 14/7. *Assumed:* IC31 times the read current, IC36 the write current, IC18 a window on A71/A72 for the core board.
- **Inverter delay lines**: IC23 → IC24 (12 inverters, started by IC31 Q), IC17 (6 inverters, started by IC18 Q, output to A71), IC25 → IC26 → IC32A (12 inverters, started by IC36 Q; IC26D hangs on stage 11 with its output open). A factory wire joins IC25 pin 10 to IC33 pin 10; the track from IC26 pin 10 to IC33 pin 9 is cut. Taps go to IC27 (74H00), IC29 (74H50), IC32 (74H04) and IC33 (7411).
- **Chain**: IC31 starts delay line 1; stage 12 (IC24 pin 8) goes to A7, starts IC18 and, inverted by IC32, becomes the source strobe S1 of IC1/IC7. IC36 is started by IC29 2Y: with A9 and A10 both high at the end of delay line 1, otherwise with A5 or IC34 Q.
- **IC33 (7411)**: gate 1 (pins 1, 2, 13 → 12) ANDs IC34 Q, A4 (through two inverters of IC35, net `MODULE_SEL_BUF`) and the divider R25/R26/C25 from +5V; its output enables both strobes. Gate 3 (pins 9, 10, 11 → 8) ANDs IC36 Q with stage 4 of delay line 3 (pins 9 and 10 joined, fed by the factory wire). Gate 2 is not used.
- **Strobes**: `READ_STROBE_N` (IC28 pin 6) = NAND(IC31 Q, IC33 pin 12) is the sink strobe of all line switches and the source strobe of IC6/IC12; `WRITE_STROBE_N` (IC28 pin 11) = NAND(IC33 pin 8, IC33 pin 12) is the source strobe of all line switches and the sink strobe of all group switches. Both are active low.
- **IC22 (75453)** drives TR1, a pulse transformer (4 pins, marked `0514-00` with a logo like a T and date code 7324, type not identified yet; two windings of about 1.18 mH, 1:1, pins 1 and 4 like ends, *measured*), with both outputs in parallel, from the read strobe and A4 (inverted by IC35); TR1 reaches A32 through CR18 and pulls it down from the start of the read strobe.
- **VCC_TIM**: IC28, IC31, IC33, IC36 and the timing resistors R22, R28, R29 run on a rail of their own, fed from A31/A68 through R13 (80.6 Ω), with CR17 to GND and C3, C4, C27; it also reaches A35 and A69. CR17 is a Zener of about 4.6 V (*measured*). *Assumed:* a shunt regulator, fed from well above 5 V (see [timing in detail](driver_board_timing.md#vcc_tim-the-supply-of-the-timing-parts)).

## Net names

The names say what a signal does. Every net that reaches a contact, and the three strobes, has its name from the [list of signal names](data/README.md#signal-names), which both boards share; the list also says where a name follows an assumed job. The nets inside the board continue the same scheme. X and Y are the two drive axes, `_N` at the end means active low. KiCad puts a `/` in front of a name that comes from a local label (`/X_LINE0`); it is not part of the name. The renames are listed in `kicad/driver_board/net_names.csv`.

| Name | Meaning | Connector |
|---|---|---|
| GND | ground pins of all ICs | A2, A3, A34 |
| +5V | VCC of the TTL parts, VCC1 of the SN75325 | A29 |
| VCC_TIM | supply of the timing parts, through R13 from A31/A68 | A35, A69 |
| VCC2 | driver supply, pin 16 of all SN75325; made by the [regulator](core_board.md#temperature-compensation) on the core board (*traced*) | A73 |
| ADDR_X_G0, G1, L0…L2 / ADDR_Y_… | address bits from the contacts: G selects the group, L the line | A13–A22 |
| ADDR_X_…_LATCHED / ADDR_Y_…_LATCHED | the same bits behind the latches (X to the decoders IC13 / IC14, Y to IC16 / IC15) | |
| X_GRP0…3_SEL_N, X_LINE0…7_SEL_N, Y_… | decoder outputs (active low) to the driver select inputs | |
| X_LINE0…7, Y_LINE0…7 | line switch outputs; `_SRC` is the source side before the diode | A51…A44, A59…A52 |
| X_GRP0…3, Y_GRP0…3 with _SRC / _SNK | group switch outputs, source and sink end on neighbouring contacts | A36–A43, A60–A67 |
| WRITE_STROBE_N, READ_STROBE_N, READ_STROBE_X_SRC_N | driver strobes (IC28 pins 11 and 6, IC32 pin 4) | |
| MODULE_SEL, CYCLE_START, …, VEE | control, timing and supply nets at the contacts, see the [list](data/README.md#signal-names) | A1–A35, A68–A73 |
| LATCH_EN | enable of the address latches, NOT(IC34 Q) from IC28 pin 3; also to IC30 | |
| MODULE_SEL_N, WRITE_EN, READ_EN | the inputs A4, A5 and A6 behind one inverter of IC35 | |
| SEQ_BOTH_N, SEQ_BOTH | A9 and A10 both high (IC27 pin 8, IC32 pin 12) | |
| CYCLE_BUSY | IC34 Q, high while a cycle runs | |
| SUPPLY_SENSE | divider R25/R26 with C25 on +5V, to IC33 pin 2 (*assumed:* keeps the strobes off while +5V is low) | |
| STROBE_EN | enable of both strobes, IC33 pin 12 | |
| READ_PULSE, WRITE_PULSE (_N), VALID_PULSE | outputs of the monoflops IC31, IC36 and IC18 (read and write: *assumed*) | |
| WRITE_START_N | IC29 pin 6, its falling edge starts IC36 | |
| DL1_TAP11 | stage 11 of delay line 1 | |
| DL3_TAP4 | stage 4 of delay line 3, through the factory wire to IC33 pins 9/10 | |
| DL3_TAP7, DL3_TAP11, DL3_TAP12 | stages 7, 11 and 12 of delay line 3 | |
| CYCLE_END, CYCLE_CLR, CYCLE_CLR_N | IC29 pin 8, the edge pulse behind C22, and the same inverted at the clear of IC34 | |
| IC34_QN_CUT | IC34 Q̄, the stub left by the factory cut; the track went to IC30 pins 2 and 5 | |
| SRCCOL_… | source collectors of a driver pair | |

The contact order is regular: X_LINE0…7 on A51 down to A44, Y_LINE0…7 on A59 down to A52, and every group uses two neighbouring contacts (Y: group 3 on A60/A61 up to group 0 on A66/A67; X: group 3 on A36/A37, 1 on A38/A39, 0 on A40/A41, 2 on A42/A43).

## Connector summary

| Contacts | Function |
|---|---|
| A2, A3, A34 | GND |
| A29 | +5V |
| A73 | VCC2, driver supply, from the regulator on the core board (*traced*) |
| A31, A68 | feed of VCC_TIM through R13 |
| A35, A69 | VCC_TIM |
| A13–A22 | address in |
| A24 | cycle start (IC34 B2) |
| A4, A5, A6, A9, A10, A70 | control inputs (IC35, IC32, IC27, IC18; A70 enables IC18 when low and comes from P1.64 through the core board), see [timing in detail](driver_board_timing.md#inputs-and-outputs-of-the-timing) |
| A1, A23, A25, A26, A7, A12, A27, A71, A72 | control and timing outputs |
| A32 | TR1 through CR18 |
| A36–A43, A60–A67 | group switch outputs |
| A44–A59 | line switch outputs |
| A8, A11, A28, A30, A33 | not connected |

## Open points in the tracing

State of 27 December 2026: board and schematic agree net for net, the board check (`tools/board_nets.py`) finds no shorts and no split nets. It reports four loose track ends, none of them a missing connection: both sides of the first factory cut (IC26 pin 10), the far end of the second one (net `LATCH_EN`), and a piece without a net near C11, by its shape the drawn arrow for the soldering direction (*assumed*, see [part numbers](driver_board.md#part-numbers)).

Left out in KiCad, without effect on the circuit: the six pads opposite J1–J6, which on the original are plated holes, and the short tracks from four of them to IC19 pins 2 and 3 and IC20 pins 2 and 3 (*assumed*, see [J1–J10](#j1j10-wires-instead-of-the-latches)). The other two lie in the tracks to IC20 pins 6 and 7. They stay off the KiCad board and the replica (maintainer, 27 December 2026).

Values: IC33 has no marking left, its series (7411, 74H11, 74LS11) is open. Every part has a value in KiCad. R25 is entered as 330 Ω from faded bands (*assumed*) and only measured in circuit. C5 is entered as 33u from its marking (CS13BC336K) but measures 22.59 µF. Schematic and board carry the same values (27 December 2026). C21, C23, C24 are not measured and taken as 100 pF like C25, same type and marking; see [driver board, parts](driver_board.md#parts).

## Schematics

<a href="schematics/driver_board.svg"><img src="schematics/driver_board.svg" alt="Schematic of the driver board, whole sheet"></a>

*The whole sheet. It is too small to read here: click it and zoom in, or see the blocks under [address path](#address-path) and [timing](#timing).*

`kicad/driver_board/driver_board.kicad_sch` is the project's schematic. It started as a label-only sheet generated from the traced board; since then the maintainer edits it by hand, and Claude changes it by script when asked to: 74121 symbols for IC18, IC31 and IC36, a 7411 for IC33, TE 87003-2 contacts, power symbols for all supplies. The upper half shows the address path in four blocks, X lines, X groups, Y lines and Y groups, with one row per line or group: address contact, latch, decoder, switch, diode, contact to the core board. For this the SN75325 is split into two source switches, two sink switches and the common pins (IC1A to IC1E); the strobes S1 and S2 are drawn on both of their switches. The lower half shows the timing, again one block per job: the inputs, the cycle window (IC34), the end of the cycle, read (IC31 with delay line 1), write (IC36 with delay line 3), the valid pulse (IC18 with delay line 2) and the pulse transformer. A wire stays inside its block; a net that goes to another block ends in a flag with its name. `P1.x` at a contact is the contact of the card edge it reaches through the core board. IC29 is split into its two gates, because one starts the write pulse and the other ends the cycle. The two factory changes are drawn in, the cut tracks to IC33 and IC30 as dashed lines. Beside the timing are the supply pins, the unused gates and the decoupling. Symbols not in the KiCad libraries are in `kicad/driver_board/umacore.kicad_sym` (SN75325, SN75453, SN7450, passives, contacts, and the diode arrays of the core board matrices, `D_Array_8_CommonK` and `D_Array_8_CommonA`; written by `tools/make_symbols.py`). `simulation/tools/check_model_nets.py` checks the connections the [interactive model](../simulation/interactive_model.html) relies on against the netlist of this schematic.
