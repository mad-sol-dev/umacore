# Simulation from the netlist

[← Simulation](README.md)

Written by Claude with the maintainer, see [How this came about](../docs/how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](../docs/README.md#markers).

This page describes a simulation of one memory cycle of the module, driver board and core board together, built from the traced connections and the data sheets. Only the cores themselves are a simple model (*assumed*).

The [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) shows the same run as a block diagram, with the same times. Its first version had formulas written by hand and the same delay for every gate. The maintainer asked for a simulation that does not skip over parts, takes real component values, and is easy to verify.

The [simulation page](https://mad-sol-dev.github.io/umacore/simulation/sim_probe.html) (from github.com, download [sim_probe.html](sim_probe.html) and open it in a browser) runs one full cycle of both boards. Of their 67 ICs 66 are simulated; the voltage regulator IC31 on the core board is not. Set by hand are the levels at the card edge, the word in the cores and the supply voltages.

## How it works

- **Wiring:** `simulation/tools/sim_netlist.py` reads the two traced boards and writes every part, nominal value and net into the page. The page joins them at the contacts A1–A73; parts of the core board get `C:` in front, as both boards have an IC1. The values *measured* on these boards stand in the page itself (`PROBE.res`, `PROBE.caps`) and go before the nominal ones. The simulation finds the rest there: the inputs (pins of the card edge that lead into an IC and have no source), the delay lines, the timing parts of the five monoflops, and the pairs of driver switches that conduct together.
- **ICs:** each type has a function table and the delays from its data sheet. A pulse shorter than the delay of a gate does not get through.
- **Monoflops:** the pulse width is calculated from the resistors and the capacitor at each IC.
- **End of the cycle:** C22 and R27 turn an edge into a short pulse. Its length is calculated from C22, R23, R27 and the output of IC29.
- **Levels:** high, low or undefined. The divider on IC33 pin 2 is calculated as a voltage; between 0.8 V and 2.0 V it counts as undefined.
- **Cores** (*assumed*): the model holds one word, the one at the selected address. While X and Y read current flow together, a core that holds a 1 gives a sense signal from 40 to 150 ns, then it is 0. Write current for 150 ns makes it a 1, unless the inhibit driver of its bit is on. A current that ends earlier leaves the core undefined. The two times stand in `PROBE.plane` and can be changed on the page.
- **Limits:** the run is held against the data sheet limits (length of trigger, clear and clock pulses, setup and hold time of the address latches and the register) and against source and sink of one line being on together. With the cores it also checks that the currents last long enough, that the strobe falls into the sense signal and that the inhibit current surrounds the write current.

A click on an edge in the traces lists what caused it, back to the start edge, with each delay, its source and the sum. Cycle type, address, words, resistors, capacitors, supplies, delays and input levels can be changed. A list accounts for every part on the two boards: simulated, or left out and why.

The interactive model carries a copy of the netlists, the part library and the simulator, so that each page still works as a single file. `simulation/tools/share_engine.js` writes the copy; it is never edited by hand.

Transistors inside the ICs, wiring delays, the real load of each output and the size of the currents and of the sense signal are not simulated. The page shows when the switches conduct, not how fast the current rises. The drive voltage from the regulator on the core board (IC31, Q1, Q2), the inhibit supply and the negative supply of the sense amplifiers are taken as present (*assumed*).

## One cycle

*Calculated*, not measured. Where a part was *measured* on this board, the simulation takes that value (R22, R23, R24, R26, R29, R33, C16, C22, on the core board R13), otherwise the nominal value in KiCad (C21, C23, C24 = 100 pF and C3 on the core board = 47 pF *assumed*). One edge on A24, everything else follows from the circuit. Times in ns from that edge, with typical and with maximum data sheet delays:

| Event | Typical | Maximum |
|---|---|---|
| IC34 Q rises, the window opens | 19 | 28 |
| address held | 27 | 43 |
| read switches on, Y | 111 | 173 |
| read switches on, X | 229 | 390 |
| strobe of the sense amplifiers | 300 to 355 | 516 to 576 |
| word in the register | 341 | not read |
| data valid pulse, P1.66 low | 360 to 415 | 531 to 632 |
| read switches off, both axes | 395 | 469 |
| IC36 starts the write pulse | 525 | 690 |
| inhibit drivers on, where a 0 belongs | 560 to 923 | 750 to 1169 |
| write switches on, both axes | 635 | 856 |
| write switches off | 866 | 1065 |
| clear of IC34 | 946 | 1217 |
| address free again, end of the cycle | 977 | 1266 |
| register cleared again | 995 | 1296 |

- **The word comes back.** The sense amplifiers put it into the register, the register switches the inhibit drivers, and after the write current the cores hold the same word again (*calculated*, with the *assumed* cores). The connections and the order in time close this loop for all ten bits. Whether the strobe meets the sense signal of the real cores is not shown by it, because the times of the model were chosen to fit.
- **With all delays at their maximum the read fails:** the strobe would come 47 ns after the read currents have ended. Why, is under [control logic](../docs/core_board.md#control-logic).
- **P1.66:** the data outputs are settled by about 361 ns, just as P1.66 goes low, and stay until the register is cleared. So the safe moment to take the word is the end of that pulse, not its start.
- **Inhibit surrounds the write current:** on 75 ns before it and off 57 ns after it.
- **The window closes by itself.** The window of IC34 ends by the clear from the end of delay line 3, long before its own pulse would (about 1.9 µs). In the simulation this follows from the connections; on the board it is not checked.
- **Both read currents together:** the switches of both axes conduct together for 165 ns, with maximum delays only for 79 ns. A core needs both currents to switch, so this is the time that counts for reading.
- **Every address selects one path:** seen from the driver board, all 32 combinations on each axis switch exactly one path for reading and one for writing, through the same line in opposite directions. On the core board the two switches of each group lead through their diode arrays to the same eight wires, and each of the 32 wires of an axis belongs to one group (*traced*, checked by `check_sim_probe.js`).
- **The clear pulse is short:** about 41 ns at IC34 pin 5, where the data sheet asks for at least 40 ns. The figure depends on the switching level of IC35, *assumed* 1.5 V.

## How to drive it

This follows from the simulation; nobody has tried it, and the supply voltages of the module are still unknown.

1. Set the cycle type at the card edge (table below). `MODULE_SEL` is high.
2. For a new word put it on `DIN0`–`DIN9`, then let `WRITE_EN_N` and `READ_EN_N` fall while `DATA_FROM_EDGE` is high: that puts the word into the register.
3. Put the address on A13–A22. It has to be stable from 7 to 32 ns after the start edge (23 to 48 ns with maximum delays); after that it is held.
4. Give `CYCLE_START` a pulse of at least 40 ns. It has to be low again before the clear ends, about 987 ns after the start edge in a full cycle, otherwise the board starts again by itself.
5. When reading, take the word at the end of the pulse on P1.66, before the cycle ends.
6. Wait for the end of the cycle.

| Cycle | `WRITE_EN_N` P1.5, A5 | `READ_EN_N` P1.11, A6 | `SEQ_A` P1.21, A9 | `SEQ_B` P1.23, A10 | `DATA_FROM_EDGE` P1.64 | Start edge to end | The word in the cores |
|---|---|---|---|---|---|---|---|
| read and write back | L | L | H | H | L | 977 ns | stays |
| write a new word | falls before the start | falls before the start | H | H | H | 977 ns | replaced |
| read only | H | L | L | H | L | 524 ns | cleared |
| write only | falls before the start | H | L | H | H | 536 ns | the ones of the new word are added |
| not usable | L | L | L | H | any | – | undefined: read and write switches overlap by about 200 ns, a source works against a sink |

**Let the enables rest before a start.** When `READ_EN_N` goes high while no cycle runs, IC31 starts all the same, and the monoflops run through once with the strobes blocked. No current flows, but a start edge about 140 to 970 ns later meets them halfway: the read current is too short, or read and write switches are on together (*calculated*, typical delays). A write right after a read needs such an edge, see [control logic](../docs/core_board.md#control-logic).

With A9 and A10 both high and A6 high nothing is read or written; the window then ends by the pulse of IC34 itself. With A5 and A6 both high the board does not start. The cycle names are *assumed*, the switching behind them is calculated; what happens to the word follows from the *assumed* cores. Where the levels come from on the card edge is listed in [the card edge](../docs/module.md#the-card-edge); A24 comes from P1.69.

## What the factory changes did

With the original wiring put back in a copy of the netlist:

- **Wire at IC33:** the write switches conduct for 231 ns instead of 171 ns. With maximum delays it is 210 ns instead of 98 ns. *Assumed:* slow parts left too little write current, and the wire fixed that.
- **Wire at IC30:** IC30 pins 2 and 5 were fed from IC34 Q̄ before (*traced*, see [timing in detail](../docs/driver_board_timing.md#the-second-factory-change-at-ic34ic30)). With typical delays read, write and the end of the cycle come at the same times; with maximum delays the read strobe came 7 ns earlier. Neither breaks a data sheet limit. The reason for the change stays open.

## Equations of the joined boards

The maintainer's question was whether the two boards can be put together so that the function of the module follows by itself, instead of being written down by hand. For the logic they can: `simulation/tools/module_equations.js` joins the schematics of both boards at the contacts A1–A73, replaces each gate by its function from the same part library as the simulation page, and works backwards from every point where the gates end. The result is [what follows from joining the two boards](module_equations.md), one equation per point, with nothing selected by hand. That page is a generated check record, not one to read through.

The equations follow from *traced* connections. What they mean is *assumed*. In them `D:` is the driver board and `C:` the core board, `/` means NOT, and `@4` means four gates earlier.

- **Read data is only there during the cycle.** The clear of the register is `D:IC34.Q@4 OR P1.11 OR P1.64`, active low. For a read P1.64 and P1.11 are low, so only the cycle window of IC34 keeps the clear off. About three gates after P1.67 has risen at the end of the cycle, the register is cleared again. No schematic shows this alone: the window is made on the driver board, the gate sits on the core board. The clear reaches all ten bits (*measured* and *traced*, [control logic](../docs/core_board.md#control-logic)).
- **The strobe of the sense amplifiers** is `/C:IC5.Q@2 & C:IC5.Q@8`: a pulse of about six gates that starts when the pulse of IC5 on the core board ends. With R12 and R13 measured the strobe comes about 300 to 355 ns after the start edge, inside the time in which both read currents flow (229 to 395 ns, all *calculated*, see [control logic](../docs/core_board.md#control-logic)).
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
| 74H10 | 5.9 / 10 | 6.3 / 10 | TI TTL Data Book, p. 6-3 |
| 74H01 | 10 / 15 | 7.5 / 12 | TI TTL Data Book, p. 6-5 |
| 7411 | – / 27 | – / 19 | National DM7411 (1989) |
| 74H11 | 7.6 / 12 | 8.8 / 12 | TI TTL Data Book, p. 6-11 |
| 7437 | 13 / 22 | 8 / 15 | TI TTL Data Book, p. 6-21 |
| 74H50 | 6.8 / 11 | 6.2 / 11 | TI TTL Data Book, p. 6-41 |
| 7442, 2 levels | 10 / 25 | 14 / 25 | TI TTL Data Book, p. 7-17 |
| 7442, 3 levels | 17 / 30 | 17 / 30 | TI TTL Data Book, p. 7-17 |
| 7475, D to Q | 16 / 30 | 14 / 25 | TI TTL Data Book, p. 7-37 |
| 7475, enable to Q | 16 / 30 | 7 / 15 | TI TTL Data Book, p. 7-37 |
| 74H74, clock to Q, Q̄ | 8.5 / 15 | 13 / 20 | TI TTL Data Book, p. 6-51 |
| 74H74, preset and clear to Q, Q̄ | – / 20 | – / 30 | TI TTL Data Book, p. 6-51 |
| SN7524, sense input to output | 25 / 40 | 20 / – | TI Memory Interface Data Book, p. 43 |
| SN7524, strobe to output | 15 / 30 | 20 / – | TI Memory Interface Data Book, p. 43 |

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

Where the source gives only one of the two values, the simulation uses it for both columns (*assumed*).

TI TTL Data Book: *The TTL Data Book for Design Engineers*, second edition, pages dated 10/76. The pulse width of the 74121 is tw = ln 2 · R · C ≈ 0.7 · R · C (p. 6-64), that of the 74122 tw = 0.32 · R · C · (1 + 0.7 / R) with R in kΩ and C in pF (p. 6-81).

## Limits

- **Pulse width at 100 pF:** Fairchild's DM74121 data sheet gives the formula for capacitors above 1000 pF and refers to curves below that. At TI's test point of 100 pF and 10 kΩ it gives 693 ns, against 600–800 ns in the table, so ±15 % is realistic.
- **Pulse width of IC34:** the 74122 formula also holds above 1000 pF only. *Assumed:* 24.7 pF are added to C23, so that the formula gives the 45 ns the data sheet lists without a capacitor. It then also fits the other test point (1000 pF) and the curve on p. 6-81. The width only matters when the clear does not come.
- **Clear pulse:** calculated with a switching level of 1.5 V and the middle of the short-circuit current of IC29 (p. 6-39). With 2.0 V, the highest level a TTL input may need, it would be about 20 ns.
- **VCC_TIM:** set to 4.7 V (*assumed*), for IC5 on the core board too. That is just below the 4.75 V minimum of the 74 series; the delays used are those for 5 V.
- **R29:** *measured* 2.966 kΩ in circuit, that value is used here. For a new board take 3.0 kΩ, the nearest E24 value (*calculated*); the write pulse would be about 2 ns longer. Which value the original part was made for is [open](../docs/driver_board.md#parts). KiCad has the 3.0 kΩ.
- **IC36:** no legible type, taken as a 74121 from its wiring. Its [diode test](../docs/driver_board.md#parts) differs from IC31, so the part itself may be faulty.
- **IC33:** the 7411 has only maximum delays on file, used for both columns. A 74H11 would start `WRITE_STROBE_N` 19 ns earlier and make it 9 ns longer.
- **Maximum delays:** all parts at their limit at once is the worst case, not a likely one.
- **Cores:** when their signal comes and how long they need to switch is *assumed*, see [how it works](#how-it-works). No source found so far gives switching times for this plane.
- **Threshold of the sense amplifiers:** their dividers give 14.1 mV with 4.7 V on VCC_TIM (*calculated*, with the [3.32 kΩ](../docs/core_board.md#nominal-and-measured-values) of R14, R16 and R18), a little below the 15 to 40 mV the data sheet recommends (p. 42); 5.0 V would give 15 mV. It has no effect in the simulation, as the size of the sense signal is not simulated.
- **IC5 on the core board:** C3 is read as 47 pF from its marking (*assumed*), not measured. The formula for its pulse has the same limits as at 100 pF.
- **Card edge:** the levels are set by hand. The data outputs have no pull-up on the module; a released output is shown as high (*assumed*).

## Next

The two *assumed* times of the cores could be replaced once something is known about the real ones. A plane that holds all 1024 words, to write an image into, is a later project.

## Checking it

```bash
python3 simulation/tools/sim_netlist.py --inline simulation/sim_probe.html   # after a change to a board, both are written
python3 simulation/tools/sim_netlist.py --check simulation/sim_probe.html    # is the page up to date?
node simulation/tools/share_engine.js                                        # after a change to sim_probe.html: copy it into the interactive model
node simulation/tools/check_sim_probe.js                                     # simulation against sums by hand, model against simulation
node simulation/tools/module_equations.js                                    # after a change to a schematic
node simulation/tools/module_equations.js --check                            # are the equations up to date?
```

A git hook (`.githooks/pre-commit`) does this by itself at every commit that touches the schematics, the two boards or these files, and shows which equations changed. It has to be switched on once per clone: `git config core.hooksPath .githooks`.

`check_sim_probe.js` compares the simulated times with sums written out from the data sheet values (147 checks, all passing on 28 December 2026): the driver board alone, both boards together, the cycle types, all addresses, and that broken limits are reported. It also runs whole cycles with 14 different words: read one and get it back, write a new one, write one and read it in the next cycle, and nothing happens while `MODULE_SEL` is low. It also compares the times in the interactive model with the simulation, for every cycle type with typical and maximum delays. It shows that the simulation adds up correctly, not that the board behaves this way. `module_equations.js` compares every shortened equation with the full truth table of its gates.

## Why not Verilog

The maintainer suggested a hardware description language such as Verilog. It would suit the gates. The pulse widths, however, come from resistors and capacitors, which plain Verilog would take as fixed times, and changing a value in the browser would not be possible. Being able to see the effect of a value mattered most (as Claude understood it), so the page has its own small simulator in JavaScript.
