# Driver board: findings and hypotheses

[← Circuit structure](driver_board_circuit.md)

Running notes on what the board does and why, kept while the tracing is checked and before the board is powered. An interactive model of one cycle, built from these notes, is in [driver_board_model.html](driver_board_model.html); download it and open it in a browser. Written by Claude from the traced KiCad board and the maintainer's measurements on the board. Every point says where it comes from:

- *measured*: by the maintainer, on the board
- *traced*: from the KiCad board (state of 14 December 2026)
- *assumed*: Claude's reading, not confirmed

## VCC_TIM, the supply of the timing parts

*Traced:* A31 (joined to A68 on the board) feeds a rail through R13 (82 Ω). CR17 sits between the rail and GND, cathode on the rail. C3 (10n), C4 (2u8) and C27 buffer the rail, which also reaches A35 and A69. It supplies IC28, IC31, IC33 and IC36, and the timing resistors R22 (IC31), R28 (IC34) and R29 (IC36). Named VCC_TIM in the schematic; the board still calls it `Net-(A69-Pad1)` until it is next updated from the schematic.

*Measured:* CR17 shows 0.74 V forward on the diode range, nothing in reverse (3 V range).

*Assumed:* a shunt regulator, 82 Ω plus a Zener diode, so that the monoflops and their timing resistors get a supply that does not follow +5 V. A Zener also reads about 0.7 V forward, and the 3 V diode range does not reach its reverse voltage. To check: CR17 with one leg lifted on the 15 V diode range. Not in circuit: in reverse the meter would put up to 15 V on the VCC pins of four TTL parts. Also open: what the backplane carries on A31/A68 and on A35/A69.

## Decoupling

*Measured:* no capacitor sits directly at an IC; the nearest are 5–10 mm away. The board has disc capacitors spread over the area and axial electrolytics near the edges.

*Assumed:* normal for the time; one capacitor per IC was not common practice yet.

## Delay line 3 (IC36 → IC25/IC26)

*Traced:* the Q output of IC36 (74121) runs through a chain of 7404 inverters. Stage = number of inverters after IC36 Q.

| Stage | Inverter (in → out) | Output also goes to |
|---|---|---|
| 1 | IC33E (11 → 10) | IC33 pin 9/10 node → IC33D (9 → 8) → IC28 pin 12 |
| 1 | IC25A (1 → 2) | |
| 2 | IC25F (13 → 12) | |
| 3 | IC25B (3 → 4) | |
| 4 | IC25E (11 → 10) | factory wire, see below |
| 5 | IC25C (5 → 6) | |
| 6 | IC25D (9 → 8) | |
| 7 | IC26A (1 → 2) | IC27 pin 1: IC27A with IC36 Q̄ → IC28C → A12 |
| 8 | IC26F (13 → 12) | |
| 9 | IC26B (3 → 4) | |
| 10 | IC26E (11 → 10) | originally on to IC33 pin 9 (track cut) |
| 11 | IC26C (5 → 6) | IC27 pin 12: IC27D with IC24 pin 6 → IC29 1C |
| 12 | IC32A (1 → 2) | IC29 1A; IC29 1Y → C22/R23 → IC35 → clear of IC34 |
| – | IC26D (9 → 8) | input on stage 11, output open |

Delay per stage: about 10 ns (SN7404: 12 ns L→H, 8 ns H→L typical, TI SDLS029). The IC36 pulse is estimated at 250–335 ns (R29 2.975 kΩ + R30 1.2 kΩ measured in circuit, C24 read as "100 G" and assumed to be 100 pF, K = 0.6–0.8 from the DM74121 test point 100 pF / 10 kΩ → 600–800 ns). The taps therefore sit roughly 10–120 ns into a pulse of about 300 ns.

*Traced:* IC36 itself is started by IC29 2Y = NOT(2A·2B + 2C·2D) on A1/A2, with B on VCC_TIM. 2A is IC27 pin 8 = NOT(A9·A10), 2C its inverse (IC32F), 2B the IC34 trigger net (A25, IC30 pin 6), 2D the end of delay line 1 (IC24 pin 6).

*Assumed:* A9/A10 select whether IC36 follows the cycle start (A25/IC30) or the end of delay line 1, perhaps read and write cycles.

## The factory wire at IC26/IC33

*Measured:* the track from IC26 pin 10 to IC33 pin 9 is cut next to IC26. A blue wire on the solder side runs from IC25 pin 10 to IC33 pin 10, fixed with dots of adhesive like the rest of the factory work; the maintainer takes it for a change made by the manufacturer. IC33 pins 9 and 10 are joined by a printed track; IC32 has the same link between pins 9 and 10, so it is part of the layout.

*Traced:* the KiCad board has the wire on the IC33 pin 9/10 node (pad 10). IC33 pins 5 and 6 have no connection.

*Traced:* the 9/10 node joins the output of IC33E (stage 1, inverted Q) with an output of the delay line: stage 10 in the factory layout, stage 4 with the wire on the node. While IC36 is idle the two outputs drive opposite levels. In the factory layout this was the case from the start, and the board worked that way.

*Traced:* the wire also feeds the rest of delay line 3. IC25C (pin 5) sits on the same node, so every tap after stage 4 (IC27 pin 1 → A12, IC27 pin 12, IC29 1A) follows the node as well; before the change this was so only after stage 10.

## What the IC33 node does

*Traced:* IC33 pin 8 feeds IC28D, whose output (pin 11) is the source strobe S1 of the eight line switches and the sink strobe S2 of the four group switches. Its other input is IC34 Q, inverted by IC33F. The strobes are active low (DS75325 truth table: a source turns on with S1 low, a sink with S2 low). This node therefore sets when one current direction is switched on.

*Assumed:* how the node resolves depends on which output wins. The sketch below runs the delay line with one gate delay per stage and IC34 Q low:

![Timing sketch](driver_board_timing_ic36.svg)

*Unit-delay sketch by Claude (`tools/timing_sketch_ic36.py`), not a measurement.*

| Reading of the node | Strobe at IC28 pin 11 |
|---|---|
| A: node follows IC33E (IC33E wins in both states) | on for the whole IC36 pulse, 3 stages late |
| B/C, low wins (wired AND) | on all the time except shortly after the pulse; continuous drive current, does not fit a working board |
| B/C, high wins (wired OR) | short pulse at the start: about 9 stages in the factory layout, about 3 stages with the wire |

The high-wins reading fits the maintainer's reading that the wire moved the timing earlier, from about 90 ns to about 30 ns. TTL usually lets the low output win, which argues against it. IC33 is a 74H04, the delay line is 7404; if the 74H04 output dominates in both states, the node simply follows IC33E and the result looks like A.

*Assumed:* the polarity points the same way. From IC33 pin 9 to the strobe there are two more inversions (IC33D, IC28D). Only an odd stage on the node gives a strobe that is on during the IC36 pulse: IC33E (stage 1) does, IC25 pin 10 (stage 4) and IC26 pin 10 (stage 10) would switch the strobe on outside the pulse. A strobe of 30–90 ns would also be short against the IC31 pulse that drives the other current direction (next section). Both speak for a node that in effect follows IC33E, which needs the high level of IC33E to win against the 7404 low while IC36 is idle.

To check once the board can be powered:

1. IC33 pin 9 with no cycle running (IC36 Q low): below 0.8 V means low wins, above 2 V means IC33E wins, in between a real fight. Watch the temperature of IC33 and IC25 at the same time.
2. IC28 pin 11 on the scope during a cycle, against IC36 pin 6.

### Simulation of the IC33 node

*Assumed (simulation by Claude, `sim/ic33_node.cir`, LTspice):* both output stages at transistor level, 7404 with the TI SDLS029 values (4 kΩ, 1.6 kΩ, 1 kΩ, 130 Ω), 74H04 with a Darlington pull-up and assumed values, generic NPN models with β stepped 25/50/100 and the 74H pull-up stepped 40/58/90 Ω, both gates on 5 V. The models stay inside the data sheet limits (7404 short-circuit current 30 mA, 74H04 49–103 mA; VOL 0.23 V at 16 mA and 0.27 V at 20 mA).

| State | Who drives what | Node | Current through both outputs |
|---|---|---|---|
| IC36 idle | IC33E high, 7404 low | 0.52–0.92 V (1.7 V with β 25 and 40 Ω) | 43–82 mA |
| inside the IC36 pulse | IC33E low, 7404 high | 0.36 V | 28 mA |

In most corners low wins in both states: the node is a wired AND, and IC33D reads it as low at idle. Only with a weak 7404 sink (β 25) and a strong 74H pull-up (40 Ω) does IC33E win at idle (1.7 V, read as high by IC33D), which gives reading A. The idle case therefore sits close to the input threshold, and the generic models cannot decide it. The factory wire suggests the manufacturer relied on the node working; together with the polarity argument that points to IC33E winning in practice. If instead the node is low at idle, strobe A is on whenever IC34 Q is low and 40–80 mA flow continuously out of VCC_TIM, which is fed through R13 (82 Ω); then another part of this reading is wrong.

To check once powered: IC33 pin 9 with no cycle running, together with the voltage of VCC_TIM.

## Delay line 1 (IC31 → IC23/IC24) and delay line 2 (IC18 → IC17)

*Traced:* IC31 (74121, A1/A2 on GND, *measured*) is started on B by IC30A = NOT(NOT A6 · NOT IC34 Q), i.e. by a rising edge of A6 or of IC34 Q. The same net goes to IC34 A2 and A26. Its Q runs through twelve 7404 inverters:

| Stage | Inverter (in → out) | Output also goes to |
|---|---|---|
| 0 | IC31 Q | IC28 pin 5 (strobe B, below) |
| 1–6 | IC23 A, F, B, E, C, D | |
| 7–10 | IC24 A, F, B, E | |
| 11 | IC24C (5 → 6) | IC27 pin 13 (IC27D), IC29 2D (start of IC36) |
| 12 | IC24D (9 → 8) | A7, IC18 B (start of IC18) |
| 13 | IC32B (3 → 4) | S1 of IC1/IC7 |

IC31 timing: R22 3.0 kΩ + R24 1.2 kΩ, C21 read as "100 G"; same estimate as IC36, about 250–335 ns. IC31 Q̄ is not used.

*Traced:* IC18 (74121) is started on B by stage 12 of delay line 1, so about 12 stages after IC31. A1/A2 come from A70. Q runs through six inverters of IC17 to A71, Q̄ goes straight to A72. Timing R33* and C16, values not known yet.

*Assumed:* IC18 and A71/A72 time something on the core board, where the sense amplifiers are; A70 would enable it only in some cycles.

## Strobes: which monoflop switches which current

*Traced:* the drivers are switched by three strobe nets (active low, DS75325):

| Strobe | Logic | Switches |
|---|---|---|
| IC28 pin 6 ("strobe B") | NAND(IC31 Q, NOT IC34 Q) | S2 (sink) of all eight line switches, S1 (source) of group switches IC6/IC12, IC22 inputs 1A/2B (→ TR1 → A32) |
| IC32 pin 4 | delay line 1, stage 13 | S1 (source) of group switches IC1/IC7 |
| IC28 pin 11 ("strobe A") | NAND(IC33 pin 8, NOT IC34 Q) | S1 (source) of all eight line switches, S2 (sink) of all four group switches |

A current path needs a group switch and a line switch of the same set (set 1: IC1/IC7 with IC2/IC8, IC3/IC9; set 2: IC6/IC12 with IC4/IC10, IC5/IC11). Strobe B and IC32 pin 4 therefore make one current direction, strobe A the other.

*Traced:* IC36 is started by IC29 2Y. With A9 and A10 both high, IC27 pin 8 is low and 2Y follows IC24 pin 6 (stage 11): IC36 starts when delay line 1 has passed the end of the IC31 pulse. Otherwise 2Y is NOT(A5 OR IC34 Q) (via IC30B), and IC36 starts with the cycle.

*Assumed:* a core memory cycle in two halves. IC31 drives the read current (strobe B), IC36 then the rewrite in the opposite direction (strobe A), about 12 stages after the read has ended. A9/A10 would select the full read/restore cycle; the other setting would start the write half alone. In the read half the two sets do not start together: set 2 is on for the whole IC31 pulse, set 1 only from stage 13 (about 130 ns later) to the end. Why, is open; one reason could be to keep the switching noise of the two half-currents apart.

![Cycle sketch](driver_board_timing_cycle.svg)

*Unit-delay sketch by Claude (`tools/timing_sketch_cycle.py`), not a measurement. IC34 Q taken as low, IC33 node taken as driven by IC33E, IC18 width a placeholder.*

*Open:* both strobes are blocked while IC34 Q is high, and IC31 is started by the rising edge of IC34 Q. The read current can then only flow once IC34 Q has fallen again, so the IC34 pulse has to be shorter than the IC31 pulse. IC34 is timed by R28 (47.5 kΩ) and C23; with the value of C23 this can be checked. IC34 Q also closes the address latches (IC28A, enable low while Q is high).

## Open points

- C21, C23, C24, C16 and R33*: values, to settle the pulse widths of IC31, IC34, IC36 and IC18.
- CR17: Zener or plain diode.
- A23 and IC33 pin 1: on the board they belong to different nets than in the schematic.
- VCC2: R3, R4, R6, R8, R14–R21, C8, C11 and C17 carry the name but have no copper to the rest of VCC2; GND the same for C17.
- IC34 pin 6 (Q̄) drives nothing; a track end of `Net-(IC20-Pad13)` stops 1.2 mm from it.
