# Driver board: timing in detail

[← One cycle and findings](driver_board_findings.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

The reasoning and the measurements behind the [short description of one cycle](driver_board_findings.md#one-memory-cycle). *Traced* refers to the state of 27 December 2026. Times are counted in stages, one gate or inverter each, about 10 ns.

- [Strobes](#strobes-which-monoflop-switches-which-current): how the cycle follows from the logic
- [Inputs and outputs](#inputs-and-outputs-of-the-timing): what each contact does
- Delay lines [1 and 2](#delay-line-1-ic31--ic23ic24-and-delay-line-2-ic18--ic17) and [3](#delay-line-3-ic36--ic25-ic26-ic32a): stage by stage, with the pulse widths
- The two factory changes: [IC33](#ic33-and-the-factory-wire) and [IC34/IC30](#the-second-factory-change-at-ic34ic30)
- [TR1](#tr1-the-pulse-transformer): measurements and replacement data
- [VCC_TIM](#vcc_tim-the-supply-of-the-timing-parts) and [decoupling](#decoupling)

## Strobes: which monoflop switches which current

*Traced:* the drivers are switched by three strobe nets (active low, DS75325 truth table: a source turns on with S1 low, a sink with S2 low):

| Strobe | Logic | Switches |
|---|---|---|
| IC28 pin 6, `READ_STROBE_N` | NAND(IC31 Q, IC33 pin 12) | S2 (sink) of all eight line switches, S1 (source) of group switches IC6/IC12, IC22 inputs 1A/2B (→ TR1 → A32) |
| IC32 pin 4, `READ_STROBE_X_SRC_N` | delay line 1, stage 13 | S1 (source) of group switches IC1/IC7 |
| IC28 pin 11, `WRITE_STROBE_N` | NAND(IC33 pin 8, IC33 pin 12) | S1 (source) of all eight line switches, S2 (sink) of all four group switches |

A current path needs a group switch and a line switch of the same axis (X: IC1/IC7 with IC2/IC8, IC3/IC9; Y: IC6/IC12 with IC4/IC10, IC5/IC11). The read strobe and IC32 pin 4 therefore make one current direction, the write strobe the other. IC32 pin 4 is not gated by IC33, but X only carries current together with the line sinks on the read strobe.

*Traced:* IC33 pin 12 (gate 1) = AND(IC34 Q, `MODULE_SEL_BUF`, divider). `MODULE_SEL_BUF` is A4 through two inverters of IC35; the same net is B1 of IC34 and goes out on A1. The divider is R25 (330 Ω, see [parts](driver_board.md#parts)) from +5V and R26 (390 Ω) to GND, with C25 to GND, on pin 2. Both strobes can only be on while IC34 Q is high, A4 is high and the divider is high.

*Assumed:* the divider is a coarse supply check. IC33 runs on VCC_TIM, the divider on +5V. At 5.0 V it puts 2.73 V on pin 2 (*calculated*, with the *measured* 396 Ω of R26); below about 3.7 V on +5V the pin drops under the 2.0 V input high level, and the strobes stay off while +5V is missing or low.

*Traced:* IC36 is started by IC29 2Y. With A9 and A10 both high, IC27 pin 8 is low and 2Y follows IC24 pin 6 (stage 11): IC36 starts when delay line 1 has passed the end of the IC31 pulse. Otherwise 2Y is NOT(A5 OR IC34 Q) (via IC30B), and IC36 starts with the cycle. IC31 is started by A6 OR IC34 Q (IC30A).

*Assumed:* a core memory cycle in two halves, inside a window set by IC34:

1. IC34 starts. Its Q closes the address latches (IC28A, enable low while Q is high), enables both strobes through IC33 gate 1 and, through IC28A and IC30A, starts IC31 two gates later.
2. Read: IC31 drives the read strobe for its whole pulse. Y is on from the start, X only from stage 13 of delay line 1 (about 120 ns later) to the end. Why, is open; one reason could be to keep the switching noise of the two half-currents apart.
3. Hand-over: about 12 stages after the end of the read pulse, IC29 starts IC36.
4. Write back: the write strobe in the opposite direction, from stage 4 of delay line 3 to the end of the IC36 pulse.
5. End: with A9 = A10 = high, IC29 1Y is NOT(stage 12 of delay line 3). It rises about 13 stages after the IC36 pulse; C22 (470 pF) and R27 turn that edge into a short pulse, CR19 clamps the negative one, IC35 (5 → 6) inverts it onto the clear input of IC34 (pin 5, active low). The window closes and the latches open again.

In the other setting of A9/A10, 1Y is AND(stage 11 of delay line 1, stage 11 of delay line 3) through IC27D and rises once the later of the two pulses has passed stage 11. A9/A10 would select the full read/restore cycle; the other setting would start IC31 and IC36 together with the cycle. Since both are started by an OR with IC34 Q, A6 held high would keep IC31 from starting and A5 held high IC36; together with A9/A10 that would give read-only and write-only cycles. In this setting, with A5 and A6 both low, the write strobe and the read strobe would be on at the same time, source and sink of the same lines together; that setting is presumably not used.

![Cycle sketch](driver_board_timing_cycle.svg)

*Unit-delay sketch by Claude (`tools/timing_sketch_cycle.py`), not a measurement. IC34 pulse taken as longer than the cycle, A4 high, IC18 pulse 13 units (estimate from R33 and C16).*

*Assumed:* the IC34 pulse is a fallback, not the normal end of the cycle. In the sketch one cycle takes about 86 stages, roughly 860 ns, without the trigger delays of the monoflops; the [simulation from the netlist](../simulation/netlist_simulation.md#one-cycle) and the interactive model, with the delays of each type, give about 980 ns. IC34 is timed by R28 (47.5 kΩ) and C23. With C23 = 100 pF (assumed like C25) its pulse is about 1.9 µs, longer than the cycle, and the clear ends the window. The data sheet formula tw = 0.32 · R · C · (1 + 0.7/R) (R in kΩ, C in pF, tw in ns) alone would give 1.5 µs, but it is given for capacitors above 1000 pF; the curve for smaller ones (TI TTL Data Book, p. 6-81) shows about 2 µs.

## Inputs and outputs of the timing

*Traced:* IC34 (74122) starts on the rising edge of B1·B2·NOT(A1·A2). B1 is A4 through two inverters of IC35 (`MODULE_SEL_BUF`), B2 is A24 with R31 to GND, A1 is A25 = A5 OR IC34 Q (IC30B), A2 is A26 = A6 OR IC34 Q (IC30A). Q high therefore also blocks retriggering during the cycle. Open TTL inputs read as high; A24 is held low by R31.

| Contact | Goes to | Open reads | Effect |
|---|---|---|---|
| A4 | IC35B/IC35E → IC34 B1, IC33 pin 1, IC22; out on A1 | high | low: IC34 does not start, both strobes blocked |
| A24 | IC34 B2, R31 to GND | low | rising edge starts IC34 (with A4 high) |
| A5 | IC35F → IC30B → IC34 A1, IC29 2B; out on A25 | high | high: IC36 does not start with the cycle |
| A6 | IC35A → IC30A → IC34 A2, IC31 B; out on A26 | high | high: IC31 gets no edge, no read current |
| A5 and A6 | | | both high: IC34 cannot start at all |
| A9, A10 | IC32E/D → IC27 pin 9 (A27), IC27 pin 10 | high | both high: IC36 after delay line 1, end of cycle after delay line 3 |
| A70 | IC18 A1/A2; on the core board it is P1.64 behind two inverters | high | low: IC18 runs; high or open: IC18 blocked |
| +5V | R25/R26 → IC33 pin 2 | | below about 3.7 V: both strobes blocked |

With every input open nothing happens, since A5 and A6 then block IC34. With A5 and A6 both low and A9/A10 not both high, IC31 and IC36 start together and the write strobe and the read strobe overlap, source and sink of the same lines on at once; that setting is presumably not used.

| Output | Source |
|---|---|
| A1 | A4 through two inverters of IC35 |
| A7 | stage 12 of delay line 1 |
| A12 | NOT(IC36 Q OR stage 7 of delay line 3), through IC27A and IC28C |
| A23 | IC34 Q inverted (IC35D) |
| A25, A26 | A5 OR IC34 Q, A6 OR IC34 Q |
| A27 | A9 buffered (IC32E, IC32D) |
| A32 | TR1 secondary through CR18 (anode at A32); pulled down from the start of the read strobe, while IC22 drives TR1 (the read strobe on and A4 high) |
| A71, A72 | IC18 Q after six inverters of IC17, IC18 Q̄ |

*Assumed:* A24 carries the start edge and is a short pulse. Both B inputs could do it, but A4 also enables the strobes and so has to stay high for the whole cycle. A level on A24 that is still high when the clear ends would start IC34 again, since a rising clear triggers a 74122 whose other inputs are active (TI function table).

## Delay line 1 (IC31 → IC23/IC24) and delay line 2 (IC18 → IC17)

*Traced:* IC31 (74121, A1/A2 on GND, *measured*) is started on B by IC30A = NOT(NOT A6 · NOT IC34 Q), i.e. by a rising edge of A6 or of IC34 Q. IC34 Q reaches IC30A through IC28A (the latch enable), so IC31 starts two gates after IC34. The same net goes to IC34 A2 and A26. Its Q runs through twelve 7404 inverters:

| Stage | Inverter (in → out) | Output also goes to |
|---|---|---|
| 0 | IC31 Q | IC28 pin 5 (the read strobe, below) |
| 1–6 | IC23 A, F, B, E, C, D | |
| 7–10 | IC24 A, F, B, E | |
| 11 | IC24C (5 → 6) | IC27 pin 13 (IC27D), IC29 2D (start of IC36) |
| 12 | IC24D (9 → 8) | A7, IC18 B (start of IC18) |
| 13 | IC32B (3 → 4) | S1 of IC1/IC7 |

IC31 timing: R22 + R24, 2.995 + 1.241 kΩ *measured*, 4.24 kΩ, C21 100 pF (assumed like C25); about 255–340 ns, within 2 % of IC36. IC31 Q̄ is not used.

*Traced:* IC18 (74121) is started on B by stage 12 of delay line 1, so about 12 stages after IC31. A1/A2 come from A70. A 74121 starts on a rising B only while an A input is low, so IC18 runs with A70 low; A70 high or open blocks it. Q runs through six inverters of IC17 (delay line 2) to A71, Q̄ goes straight to A72. Timing by R33, 1.83 kΩ (*measured* taken out, 19 December 2026; colour bands *read* as brown, black or grey, red, gold, so *assumed* 1.8 kΩ ±5 %), and C16, a mica capacitor marked CM05FDD 101J03 (*read* taken out, 19 December 2026), i.e. 100 pF ±5 %, 99.3 pF *measured* taken out.

*Assumed:* IC18 and A71/A72 time something on the core board, where the sense amplifiers are; A70 is P1.64 behind two inverters of the core board (*traced*), so IC18 runs only while P1.64 is low, probably when reading. R33 and C16 fit this: with the same K = 0.6–0.8 as for IC31 and IC36, the IC18 pulse is about 110–145 ns (the data sheet formula tw ≈ 0.7 · R · C gives 127 ns). It starts with stage 12 of delay line 1, about 120 ns after IC31, so it lies inside the read pulse of about 290 ns; A71 follows six stages later. The strobe of the sense amplifiers is made on the core board, though, by a monoflop of its own started from A7 ([control logic](core_board.md#control-logic)); A71 and A72 go to one gate there that drives P1.66 on the card edge (*traced*).

## Delay line 3 (IC36 → IC25, IC26, IC32A)

*Traced:* the Q output of IC36 (74121) runs through a chain of 7404 inverters. Stage = number of inverters after IC36 Q.

| Stage | Inverter (in → out) | Output also goes to |
|---|---|---|
| 0 | IC36 Q | IC33 pin 11 (gate 3 of the 7411) |
| 1 | IC25A (1 → 2) | |
| 2 | IC25F (13 → 12) | |
| 3 | IC25B (3 → 4) | |
| 4 | IC25E (11 → 10) | factory wire to IC33 pins 9/10 (net `DL3_TAP4`), see below |
| 5 | IC25C (5 → 6) | |
| 6 | IC25D (9 → 8) | |
| 7 | IC26A (1 → 2) | IC27 pin 1: IC27A with IC36 Q̄ → IC28C → A12 |
| 8 | IC26F (13 → 12) | |
| 9 | IC26B (3 → 4) | |
| 10 | IC26E (11 → 10) | originally on to IC33 pin 9 (track cut) |
| 11 | IC26C (5 → 6) | IC27 pin 12: IC27D with IC24 pin 6 → IC29 1C |
| 12 | IC32A (1 → 2) | IC29 1A; IC29 1Y → C22/R27 → IC35 → clear of IC34 |
| – | IC26D (9 → 8) | input on stage 11, output open |

Delay per stage: about 10 ns (SN7404: 12 ns L→H, 8 ns H→L typical, TI SDLS029). The IC36 pulse is estimated at 250–335 ns (R29 2.966 kΩ *measured* + R30 1.21 kΩ *read*, 4.18 kΩ, C24 assumed 100 pF like C25, K = 0.6–0.8 from the DM74121 test point 100 pF / 10 kΩ → 600–800 ns). The taps therefore sit roughly 0–120 ns into a pulse of about 300 ns.

*Read by the maintainer:* C21, C23, C24 and C25 are mica capacitors marked "100G". *Measured by the maintainer* (19 December 2026 with a Voltcraft LCR 4080 at 1 kHz, taken out): C25 is 100 pF. C21, C23 and C24 are the same type with the same marking and were not measured; *assumed* 100 pF each. So "100G" is the value in pF followed by a tolerance letter, not a three-digit code; *assumed* G = ±2 %. The pulse widths here rest on 100 pF; what is still estimated is the factor K of the 74121.

*Traced:* IC36 itself is started by IC29 2Y = NOT(2A·2B + 2C·2D) on A1/A2, with B on VCC_TIM. 2A is IC27 pin 8 = NOT(A9·A10), 2C its inverse (IC32F), 2B the IC34 trigger net (A25, IC30 pin 6), 2D the end of delay line 1 (IC24 pin 6).

*Assumed:* A9/A10 select whether IC36 follows the cycle start (A25/IC30) or the end of delay line 1, perhaps read and write cycles.

## IC33 and the factory wire

*Traced:* IC33 is a 7411, three AND gates with three inputs each. Its marking is not legible; the maintainer identified it from the circuit: as a hex inverter, pin 10 would be an output tied to the output IC25 pin 10, two outputs against each other, so pins 9 and 10 have to be inputs. Whether it is a 7411, 74H11 or 74LS11 is open. Gate 3 has inputs 9, 10 and 11 and output 8. Pins 9 and 10 are joined by a printed track and take the tap of delay line 3; pin 11 is IC36 Q. Pin 8 drives IC28 pin 12 (the write strobe). Gate 1 (pins 1, 2, 13 → 12) enables both strobes, see below. Gate 2 (pins 3–6) is not used.

*Measured:* the track from IC26 pin 10 to IC33 pin 9 is cut next to IC26. A blue wire on the solder side runs from IC25 pin 10 to IC33 pin 10, fixed with dots of adhesive like the rest of the factory work; the maintainer takes it for a change made by the manufacturer.

<img src="../photos/driver_board/cut_track_ic26.jpg" width="420" alt="Solder side: a scratch across a thin track above a row of solder joints, a blue wire beside it">

*Solder side, from the maintainer's scan: the cut track above the pins of IC26, and the blue wire on its way to IC25 pin 10.*

*Traced:* the wire moves the tap from stage 10 to stage 4. Both are even stages, so the tap is a copy of IC36 Q, delayed. Gate 3 is high from the moment the tap rises until IC36 Q falls: the start of the write strobe is set by the tap, the end by the IC36 pulse. IC25 pin 10 is the only output on the pins 9/10 node; IC25C (pin 5) continues the delay line from the same output, so the later taps do not change.

![Timing sketch](driver_board_timing_ic36.svg)

*Unit-delay sketch by Claude (`tools/timing_sketch_ic36.py`), not a measurement.*

| Layout | Write strobe (IC28 pin 11), counted from the start of the IC36 pulse | Length with T = 29 stages |
|---|---|---|
| original, tap at stage 10 | from stage 12 to T + 2 | 19 stages, about 190 ns |
| with the wire, tap at stage 4 | from stage 6 to T + 2 | 25 stages, about 250 ns |

The wire therefore starts the write strobe six stages, about 60 ns, earlier and makes it as much longer. The [simulation](../simulation/netlist_simulation.md#what-the-factory-changes-did) gives the same 60 ns with typical delays; with maximum delays the original wiring leaves the write switches on for only 98 ns, against 210 ns with the wire. *Assumed:* the manufacturer wanted a longer write current, or one that starts closer to the IC36 edge. Why the tap is not on IC36 Q directly is open; the delay of a few stages may give the read current (the read strobe, delay line 1) time to die down, or keep the write strobe away from the trigger edge of IC36.

To check once the board can be powered: IC28 pin 11 on the scope during a cycle, against IC36 pin 6.

## The second factory change at IC34/IC30

*Measured:* the track from IC34 pin 6 (Q̄) is cut, and a second blue wire, glued down like the first, runs from IC28 pin 3 to IC30 pin 5. The maintainer takes both wires for changes made by the manufacturer, not for repairs in the field; the core board has three blue wires too, under [IC1](core_board.md#parts).

<img src="../photos/driver_board/cut_track_ic34.jpg" width="420" alt="Component side between IC34 and R28: a thin track with a small gap">

*Component side, from the maintainer's photo: the cut is the short bright mark in the track to the left of the upper lead of R28. The track comes out from under IC34.*

*Traced:* IC34 Q̄ now drives nothing. IC28 pin 3 is NOT(IC34 Q) from IC28A, the latch enable; through the wire it also reaches IC30 pin 5, the input of IC30B that forms A25 = A5 OR IC34 Q. Both IC30 gates therefore take IC34 Q through IC28A.

*Traced:* before the change both gates took Q̄ straight from IC34. The other end of the cut track lies about 1.4 mm from the stub of pin 6; from there it runs on the component side to a via under IC29 and on the solder side to IC30 pins 5 and 2 (nets `/IC34_QN_CUT` and `LATCH_EN` in the KiCad board). That track is still in use, the wire on pin 5 feeds pin 2 through it. With typical delays the change makes no difference to the cycle in the [simulation](../simulation/netlist_simulation.md#what-the-factory-changes-did) (*calculated*). Its reason is open. In the KiCad layout both wires are drawn as tracks, so that a replica needs no wires (the maintainer's choice).

## TR1, the pulse transformer

*Measured by the maintainer* (TR1 taken out, 20 December 2026, LCR meter): winding 1–2 has 0.43 Ω DC, and 1184.0 µH with 0.76 Ω series resistance at 1 kHz (Q 9.78, D 0.0994). Winding 3–4 has 0.45 Ω DC, and 1182.6 µH with 0.87 Ω at 1 kHz (Q read as 9.7 or 9.8). At 120 Hz both read about 1.186 mH, 1–2 with 2.09 Ω. Between the two windings: MΩ range. With 1–2 shorted, 3–4 read 1.3 µH and 0.01 Ω at 1 kHz, 0.079 mH and 0.0836 Ω at 120 Hz.

*Measured by the maintainer* (20 December 2026, LCR meter at 1 kHz): with pins 2 and 3 joined, 0.2 and then 0.4 µH between 1 and 4; with 3–4 shorted, 2.0–2.2 µH between 1 and 2. The meter showed 0.0001–0.02 Ω series resistance with these readings, less than the windings have, so the shorted readings are only a rough guide.

*Measured by the maintainer* (22 December 2026, EEVblog 121GW with the test leads nulled): about 0.19 Ω DC per winding. The 0.43 and 0.45 Ω above and the 0.9 Ω through both windings (pins 2 and 3 joined) include the test leads.

*Measured by the maintainer* (TR1 taken out, 21 December 2026, function generator HAMEG HM8030-3, oscilloscope Tektronix TDS 1002, no load): generator and channel 1 on pin 1 with ground on pin 2, channel 2 on pin 4 with ground on pin 3. Sine and square wave come out in phase and with nearly the same amplitude. Pins 1 and 4 are like ends, and TR1 is 1:1. The very low inductance with pins 2 and 3 joined fits: the two windings then cancel.

*Measured by the maintainer* (22 December 2026, same setup, generator offset set to zero and its square-wave compensation re-trimmed): a sine on winding 1–2 stays clean at 20.0 Vpp and 43.1 kHz, a peak flux of 37 µVs (Vpp / (4π · f), calculated). At 19.8 Vpp and 35.9 kHz (44 µVs) a small kink appears at the zero crossings of the voltage, where the flux peaks; at 19.4 Vpp and 31.0 kHz (50 µVs) it is pronounced and rings. With a small DC offset the kink sits on one half-wave only, with the offset at zero on both, as a saturating core does. TR1 saturates at about 40–45 µVs. On the board it sees about 5 V for the read pulse of about 290 ns (*assumed*), 1.5 µVs, roughly a thirtieth of that. The droop was not measured; from 1.18 mH it would be about 1 % in 290 ns behind 50 Ω (calculated).

*Measured by the maintainer* (22 December 2026): with 3–4 shorted, a square-wave step on 1–2 gives the same spike as with the test leads shorted alone, at the same trigger setting. *Assumed:* the leakage inductance of TR1 is smaller than that of the test setup and was not resolved; coupling this tight suggests a bifilar winding.

*Traced* circuit with the *measured* winding sense: IC22 pulls pin 1 low against pin 2 (+5V) while the read strobe is on and A4 is high. Pin 3 is on GND, so pin 4 goes negative together with pin 1; CR18 (cathode on pin 4, anode on A32) conducts and pulls A32 down from the start of the read strobe. When IC22 switches off, pin 4 swings positive and CR18 blocks. On the core board A32 goes through L2 to the negative supply (pin 8) of the five sense amplifiers SN7524 (*traced*), so TR1 seems to make that supply as a pulse during the read (*assumed*).

*Assumed*, for a replacement: 1:1, pins 1 and 4 like ends, about 1.2 mH per winding (a few hundred µH should also do, the magnetising current at 1.18 mH only reaches about 1.2 mA), at least 5 µVs, wound bifilar on a small high-permeability ferrite core, about 0.2 Ω per winding, four pins on a 6.35 × 6.35 mm grid. The load on A32 is the negative supply of five SN7524 (*traced*); its current is not worked out yet.

## VCC_TIM, the supply of the timing parts

*Traced:* A31 (joined to A68 on the board) feeds a rail through R13 (80.6 Ω). CR17 sits between the rail and GND, cathode on the rail. C3 (10n), C4 (33 µF) and C27 buffer the rail, which also reaches A35 and A69. It supplies IC28, IC31, IC33 and IC36, and the timing resistors R22 (IC31), R28 (IC34) and R29 (IC36). Named VCC_TIM in schematic and board.

*Read by the maintainer:* R13 is marked "CAL-R", "SA-30", 2.5 W, 1 %, value read as 80 or 80.6 Ω; *assumed* 80.6 Ω ±1 %, an E96 value. *Measured* taken out (20 December 2026): 80.29 Ω.

*Assumed:* "CAL-R" is a maker's name, not a sign that the part was selected at test; with a printed 1 % value R13 is a fixed standard part.

*Measured:* CR17 shows 0.74 V forward on the diode range in circuit, nothing in reverse (3 V range). Taken out (20 December 2026): 0.71 V forward, 4.597 V breakdown. CR17 is a Zener diode.

*Assumed:* a shunt regulator, 80.6 Ω plus a Zener of about 4.6 V, so that the monoflops and their timing resistors get a supply that does not follow +5 V. The breakdown was measured in the 15 V diode test of an EEVblog 121GW, which drives about 3–5 mA into 4.6 V (15.5 V open, 4.7 mA into a short, about 2.2 kΩ plus a PTC inside; [manual](https://www.eevblog.com/files/EEVblog-121GW-Manual.pdf), [review](https://lygte-info.dk/review/DMMEEVBlog%20121GW%20UK.html)). *Assumed:* a 4.7 V Zener, whose nominal voltage is given at a higher test current (around 20 mA); at its working current VCC_TIM would then sit at about 4.7–4.8 V, around the 4.75 V minimum of 74-series TTL (4.5 V for the 54 series). A reading at 5, 20 and 50 mA from a current-limited supply through a series resistor would settle it.

*Assumed:* A31/A68 carries well above 5 V. IC28, IC31, IC33 and IC36 together draw some tens of mA; from +5 V, 80.6 Ω above a 4.6 V Zener would pass only about 5 mA. Something like +12 V or +15 V would give 90–130 mA through R13 and 0.7–1.4 W in it, which fits its 2.5 W rating. The currents on the core board point to a lower value, 9 to 10 V ([temperature compensation](core_board.md#temperature-compensation)); that would leave 55 to 67 mA through R13. Still open: what the backplane carries on A31/A68. A35 and A69 do not reach the card edge; on the core board they carry VCC_TIM to IC5 (pin 14, and R13) and to L3 (*traced*).

## Decoupling

*Measured:* no capacitor sits directly at an IC; the nearest are 5–10 mm away. The board has disc capacitors spread over the area and axial capacitors near the edges (*assumed* solid tantalum, see [parts](driver_board.md#parts)).

*Assumed:* normal for the time; one capacitor per IC was not common practice yet.
