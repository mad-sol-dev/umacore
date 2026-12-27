# Simulation from the netlist

[← Documentation](README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

This page describes a simulation of one memory cycle of the driver board, built from the traced connections and the data sheets.

The [interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html) shows the same run as a block diagram, with the same times. Its first version had formulas written by hand and the same delay for every gate. The maintainer asked for a simulation that does not skip over parts, takes real component values, and is easy to verify.

The [simulation page](https://mad-sol-dev.github.io/umacore/docs/sim_probe.html) (from github.com, download [sim_probe.html](sim_probe.html) and open it in a browser) runs one full cycle of the driver board. All 36 ICs are simulated. The only things set by hand are the levels at the contacts and the supply voltages.

## How it works

- **Wiring:** `tools/sim_netlist.py` reads the traced board and writes every part, nominal value and net into the page. The values *measured* on this board stand in the page itself (`PROBE.res`, `PROBE.caps`) and go before the nominal ones. The simulation finds the rest there: the inputs (contacts that lead into an IC and have no source), the delay lines, the timing parts of the four monoflops, and the pairs of driver switches that conduct together.
- **ICs:** each type has a function table and the delays from its data sheet. A pulse shorter than the delay of a gate does not get through.
- **Monoflops:** the pulse width is calculated from the resistors and the capacitor at each IC.
- **End of the cycle:** C22 and R27 turn an edge into a short pulse. Its length is calculated from C22, R23, R27 and the output of IC29.
- **Levels:** high, low or undefined. The divider on IC33 pin 2 is calculated as a voltage; between 0.8 V and 2.0 V it counts as undefined.
- **Limits:** the run is held against the data sheet limits (length of trigger and clear pulses, setup and hold time of the address latches) and against source and sink of one line being on together.

A click on an edge in the traces lists what caused it, back to the start edge, with each delay, its source and the sum. Cycle type, address, resistors, capacitors, supplies, delays and input levels can be changed. A list accounts for every part on the board: simulated, or left out and why.

The interactive model carries a copy of the netlist, the part library and the simulator, so that each page still works as a single file. `tools/share_engine.js` writes the copy; it is never edited by hand. The core, its sense pulse, the register and the inhibit current in the model are a simple picture of the core board, not a simulation.

Transistors inside the ICs, wiring delays, the real load of each output and the currents through the core plane are not simulated. The page shows when the switches conduct, not how fast the current rises.

## One cycle

*Calculated*, not measured. Where a part was *measured* on this board, the simulation takes that value (R22, R23, R24, R26, R29, R33, C16, C22), otherwise the nominal value in KiCad (C21, C23, C24 = 100 pF *assumed*). One edge on A24, everything else follows from the circuit. Times in ns from that edge, with typical and with maximum data sheet delays:

| Event | Typical | Maximum |
|---|---|---|
| IC34 Q rises, the window opens | 19 | 28 |
| address held | 27 | 43 |
| read switches on, Y | 111 | 173 |
| read switches on, X | 229 | 390 |
| read switches off, both axes | 395 | 469 |
| IC36 starts the write pulse | 525 | 690 |
| write switches on, both axes | 635 | 856 |
| write switches off | 866 | 1065 |
| clear of IC34 | 946 | 1217 |
| address free again, end of the cycle | 977 | 1266 |

- **It closes by itself.** The window of IC34 ends by the clear from the end of delay line 3, long before its own pulse would (about 1.9 µs). In the simulation this follows from the connections; on the board it is not checked.
- **Both read currents together:** the switches of both axes conduct together for 165 ns, with maximum delays only for 79 ns. A core needs both currents to switch, so this is the time that counts for reading.
- **Every address selects one path:** seen from the driver board, all 32 combinations on each axis switch exactly one path for reading and one for writing, through the same line in opposite directions. Whether each path reaches a drive wire is decided on the core board, which is not part of this simulation.
- **The clear pulse is short:** about 41 ns at IC34 pin 5, where the data sheet asks for at least 40 ns. The figure depends on the switching level of IC35, *assumed* 1.5 V.

## How to drive it

This follows from the simulation; nobody has tried it, and the supply voltages of the module are still unknown.

1. Set the cycle type with A5, A6, A9 and A10 (table below). A4 is high.
2. Put the address on A13–A22. It has to be stable from 7 to 32 ns after the start edge (23 to 48 ns with maximum delays); after that it is held.
3. Give A24 a pulse of at least 40 ns. It has to be low again before the clear ends, about 987 ns after the start edge in a full cycle, otherwise the board starts again by itself.
4. Wait for the end of the cycle.

With the core board connected, a write right after a read needs a new edge on the enables `WRITE_EN_N` (A5) and `READ_EN_N` (A6), otherwise zeros are written (*calculated*), see [control logic](core_board.md#control-logic).

| Cycle | A5 | A6 | A9 | A10 | Start edge to end |
|---|---|---|---|---|---|
| read and write back | L | L | H | H | 977 ns |
| read only | H | L | L | H | 524 ns |
| write only | L | H | L | H | 536 ns |
| not usable | L | L | L | H | read and write switches overlap by about 200 ns, a source works against a sink |

With A9 and A10 both high and A6 high nothing is read or written; the window then ends by the pulse of IC34 itself. With A5 and A6 both high the board does not start. The cycle names are *assumed*, the switching behind them is calculated. Where the levels come from on the card edge is listed in [the card edge](module.md#the-card-edge); A24 comes from P1.69.

## What the factory changes did

With the original wiring put back in a copy of the netlist:

- **Wire at IC33:** the write switches conduct for 231 ns instead of 171 ns. With maximum delays it is 210 ns instead of 98 ns. *Assumed:* slow parts left too little write current, and the wire fixed that.
- **Wire at IC30:** IC30 pins 2 and 5 were fed from IC34 Q̄ before (*traced*, see [timing in detail](driver_board_timing.md#the-second-factory-change-at-ic34ic30)). With typical delays read, write and the end of the cycle come at the same times; with maximum delays the read strobe came 7 ns earlier. Neither breaks a data sheet limit. The reason for the change stays open.

## Equations of the joined boards

The maintainer's question was whether the two boards can be put together so that the function of the module follows by itself, instead of being written down by hand. For the logic they can: `tools/module_equations.js` joins the schematics of both boards at the contacts A1–A73, replaces each gate by its function from the same part library as the simulation page, and works backwards from every point where the gates end. The result is [what follows from joining the two boards](module_equations.md), one equation per point, with nothing selected by hand. That page is a generated check record, not one to read through.

The equations follow from *traced* connections. What they mean is *assumed*. In them `D:` is the driver board and `C:` the core board, `/` means NOT, and `@4` means four gates earlier.

- **Read data is only there during the cycle.** The clear of the register is `D:IC34.Q@4 OR P1.11 OR P1.64`, active low. For a read P1.64 and P1.11 are low, so only the cycle window of IC34 keeps the clear off. About three gates after P1.67 has risen at the end of the cycle, the register is cleared again. No schematic shows this alone: the window is made on the driver board, the gate sits on the core board. The clear reaches all ten bits (*measured* and *traced*, [control logic](core_board.md#control-logic)).
- **The strobe of the sense amplifiers** is `/C:IC5.Q@2 & C:IC5.Q@8`: a pulse of about six gates that starts when the pulse of IC5 on the core board ends. With R12 and R13 measured the strobe comes about 295 to 355 ns after the start edge, inside the time in which both read currents flow (229 to 395 ns, all *calculated*, see [control logic](core_board.md#control-logic)).
- **Inhibit** has the same equation for every bit: on where the register holds a 0, from three gates after the IC36 pulse starts until ten gates after it ends. The write switches on the write strobe conduct from seven gates after the start until three after the end. So the inhibit current surrounds the write current whatever the pulse width is, as long as the gates are about equally fast.
- **P1.3 puts the word on the card edge.** All ten output gates get A1, which is P1.3 behind two inverters. The same signal has to be high for the cycle to start and for both strobes, so P1.3 looks like a module select (*assumed*).
- **P1.66** is `NOT(/D:IC18.Q@1 & D:IC18.Q@7)`: low for about six gates after the pulse of IC18 on the driver board has ended, perhaps "data valid".
- **No signal without a source:** no contact is left that feeds inputs but gets its signal from nowhere. A70 is P1.64 behind two inverters of the core board. A17, A18 and the cycle start A24 come straight from the card edge, P1.47, P1.49 and P1.69, and the inhibit gate A12 goes out on P1.31 as well.

This is a derivation, not a proof that the module works: a connection drawn wrong gives a correctly derived wrong equation, and time is only counted in gates.

## Data sheet values

Delays in ns, typical / maximum, at 5 V and 25 °C:

| Type | tPLH | tPHL | Source |
|---|---|---|---|
| 7404 | 12 / 22 | 8 / 15 | TI SN7404, SDLS029C |
| 74H04 | 6 / 10 | 6.5 / 10 | TI TTL Data Book, p. 6-3 |
| 74H00 | 5.9 / 10 | 6.2 / 10 | TI TTL Data Book, p. 6-3 |
| 7411 | – / 27 | – / 19 | National DM7411 (1989) |
| 74H11 | 7.6 / 12 | 8.8 / 12 | TI TTL Data Book, p. 6-11 |
| 7437 | 13 / 22 | 8 / 15 | TI TTL Data Book, p. 6-21 |
| 74H50 | 6.8 / 11 | 6.2 / 11 | TI TTL Data Book, p. 6-41 |
| 7442, 2 levels | 10 / 25 | 14 / 25 | TI TTL Data Book, p. 7-17 |
| 7442, 3 levels | 17 / 30 | 17 / 30 | TI TTL Data Book, p. 7-17 |
| 7475, D to Q | 16 / 30 | 14 / 25 | TI TTL Data Book, p. 7-37 |
| 7475, enable to Q | 16 / 30 | 7 / 15 | TI TTL Data Book, p. 7-37 |

| Type | From | Delay | Source |
|---|---|---|---|
| 74121 | A to Q, Q̄ | 45 / 70, 50 / 80 | TI TTL Data Book, p. 6-66 |
| 74121 | B to Q, Q̄ | 35 / 55, 40 / 65 | TI TTL Data Book, p. 6-66 |
| 74122 | A to Q, Q̄ | 22 / 33, 30 / 40 | TI TTL Data Book, p. 6-78 |
| 74122 | B to Q, Q̄ | 19 / 28, 27 / 36 | TI TTL Data Book, p. 6-78 |
| 74122 | clear to Q, Q̄ | 18 / 27, 30 / 40 | TI TTL Data Book, p. 6-78 |
| SN75325 | source on, off | 35 / 50 | TI Memory Interface Data Book, p. 200 |
| SN75325 | sink on, off | 20 / 45 | TI Memory Interface Data Book, p. 200 |
| SN75453B | on, off | 16 / 25, 18 / 25 | TI Interface Circuits Data Book, p. 4-57 |

TI TTL Data Book: *The TTL Data Book for Design Engineers*, second edition, pages dated 10/76. The pulse width of the 74121 is tw = ln 2 · R · C ≈ 0.7 · R · C (p. 6-64), that of the 74122 tw = 0.32 · R · C · (1 + 0.7 / R) with R in kΩ and C in pF (p. 6-81).

## Limits

- **Pulse width at 100 pF:** Fairchild's DM74121 data sheet gives the formula for capacitors above 1000 pF and refers to curves below that. At TI's test point of 100 pF and 10 kΩ it gives 693 ns, against 600–800 ns in the table, so ±15 % is realistic.
- **Pulse width of IC34:** the 74122 formula also holds above 1000 pF only. *Assumed:* 24.7 pF are added to C23, so that the formula gives the 45 ns the data sheet lists without a capacitor. It then also fits the other test point (1000 pF) and the curve on p. 6-81. The width only matters when the clear does not come.
- **Clear pulse:** calculated with a switching level of 1.5 V and the middle of the short-circuit current of IC29 (p. 6-39). With 2.0 V, the highest level a TTL input may need, it would be about 20 ns.
- **VCC_TIM:** set to 4.7 V (*assumed*). That is just below the 4.75 V minimum of the 74 series; the delays used are those for 5 V.
- **R29:** *measured* 2.966 kΩ in circuit, that value is used here. For a new board take 3.0 kΩ, the nearest E24 value (*calculated*); the write pulse would be about 2 ns longer. Which value the original part was made for is [open](driver_board.md#parts). KiCad has the 3.0 kΩ.
- **IC36:** no legible type, taken as a 74121 from its wiring. Its [diode test](driver_board.md#parts) differs from IC31, so the part itself may be faulty.
- **IC33:** the 7411 has only maximum delays on file, used for both columns. A 74H11 would start `WRITE_STROBE_N` 19 ns earlier and make it 9 ns longer.
- **Maximum delays:** all parts at their limit at once is the worst case, not a likely one.
- **Contacts:** what the core board puts on them is set by hand.

## Next

The core board is traced now and can be simulated the same way; the functions of its ICs are already in the part library, the delays of 74H01, 74H74 and SN7524 are not.

## Checking it

```bash
python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --inline docs/sim_probe.html   # after a change to the board
python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --check docs/sim_probe.html    # is the page up to date?
node tools/share_engine.js                                                                           # after a change to sim_probe.html: copy it into the interactive model
node tools/check_sim_probe.js                                                                        # simulation against sums by hand, model against simulation
node tools/module_equations.js                                                                       # after a change to a schematic
node tools/module_equations.js --check                                                               # are the equations up to date?
```

A git hook (`.githooks/pre-commit`) does this by itself at every commit that touches the schematics, the driver board or these files, and shows which equations changed. It has to be switched on once per clone: `git config core.hooksPath .githooks`.

`check_sim_probe.js` compares the simulated times with sums written out from the data sheet values (77 checks, all passing on 27 December 2026): the whole cycle, the other cycle types, all addresses, and that broken limits are reported. It also compares the times in the interactive model with the simulation, for every cycle type with typical and maximum delays. It shows that the simulation adds up correctly, not that the board behaves this way. `module_equations.js` compares every shortened equation with the full truth table of its gates.

## Why not Verilog

The maintainer suggested a hardware description language such as Verilog. It would suit the gates. The pulse widths, however, come from resistors and capacitors, which plain Verilog would take as fixed times, and changing a value in the browser would not be possible. Being able to see the effect of a value mattered most (as Claude understood it), so the page has its own small simulator in JavaScript.
