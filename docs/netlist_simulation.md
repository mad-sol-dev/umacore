# Simulation from the netlist

[← Documentation](README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read* and *assumed* stand for: [markers](README.md#markers).

The [interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html) explains one memory cycle, but its logic is written by hand: each signal is a formula, the pulse widths are sliders in ns, and every gate has the same delay. A check compares its connections with the schematic; how the parts behave is not checked. The maintainer asked for a simulation that does not skip over parts, takes real component values, and is easy to verify.

The [simulation page](https://mad-sol-dev.github.io/umacore/docs/sim_probe.html) (from github.com, download [sim_probe.html](sim_probe.html) and open it in a browser) is a first test of that. It covers one part of the driver board: IC36, delay line 3, IC33 and the gate of IC28 that makes `STROBE_A`.

## How it works

- **Wiring:** `tools/sim_netlist.py` reads the traced board and writes every part, value and net into the page. The page names the parts to simulate, the inputs and the signals to show; the connections all come from the board. It finds the twelve inverters of the delay line and the timing parts of IC36 by following the nets.
- **ICs:** each type has a function table and the delays from its data sheet. A pulse shorter than the delay of a gate does not get through.
- **Monoflop:** the pulse width is calculated from the resistors and the capacitor on pins 10 and 11.
- **Levels:** high, low or undefined. The divider on IC33 pin 2 is calculated as a voltage; between 0.8 V and 2.0 V it counts as undefined.

A click on an edge in the traces lists what caused it, back to the input, with each delay, its source and the sum. Resistors, capacitors, supplies, delays and input signals can be changed in the folded menus below the traces. The last menu lists what the page assumes.

Transistors inside the ICs, wiring delays and the real load of each output are not simulated.

## Result

*Calculated*, not measured, with typical delays and the KiCad values of 25 December 2026 (R29 + R30 = 4.11 kΩ, C24 = 100 pF *assumed*). Times count from the trigger edge on IC36 pins 3 and 4:

| Event | Time |
|---|---|
| IC36 Q rises | 45 ns |
| stage 4 of delay line 3 rises (tap to IC33) | 85 ns |
| `STROBE_A` goes low | 120 ns |
| stage 12 rises | 159 ns |
| IC36 Q falls (pulse 285 ns) | 330 ns |
| `STROBE_A` goes high (low for 242 ns) | 362 ns |

This agrees with the estimate of about 250 ns for the write strobe in [timing in detail](driver_board_timing.md#ic33-and-the-factory-wire). With a 74H11 as IC33, `STROBE_A` starts 19 ns earlier and is 9 ns longer. The 7411 has only maximum delays on file, so the real difference is probably smaller.

## Equations of the joined boards

The maintainer's question was whether the two boards can be put together so that the function of the module follows by itself, instead of being written down by hand. For the logic they can: `tools/module_equations.js` joins the schematics of both boards at the contacts A1–A73, replaces each gate by its function from the same part library as the simulation page, and works backwards from every point where the gates end. The result is [what follows from joining the two boards](module_equations.md), one equation per point, with nothing selected by hand.

The equations follow from *traced* connections. What they mean is *assumed*:

- **Read data is only there during the cycle.** The clear of the register is `D:IC34.Q@4 OR P1.11 OR P1.64`, active low. For a read P1.64 and P1.11 are low, so only the cycle window of IC34 keeps the clear off. About three gates after P1.67 has risen at the end of the cycle, the register is cleared again. No schematic shows this alone: the window is made on the driver board, the gate sits on the core board. So far the clear is drawn to IC17 (two of ten bits) only.
- **The strobe of the sense amplifiers** is `/C:IC5.Q@2 & C:IC5.Q@8`: a pulse of about six gates that starts when the pulse of IC5 on the core board ends. When that is depends on R12 there, whose value is not known yet.
- **Inhibit** has the same equation for every bit: on where the register holds a 0, from three gates after the IC36 pulse starts until ten gates after it ends. The write switches on strobe A conduct from seven gates after the start until three after the end. So the inhibit current surrounds the write current whatever the pulse width is, as long as the gates are about equally fast. Bit 8 is the one whose driver does not reach its wire yet.
- **What is missing** falls out as well: the contacts with inputs but no source are A17, A18, A24 and A70.

This is a derivation, not a proof that the module works: a connection drawn wrong gives a correctly derived wrong equation, and time is only counted in gates.

## Data sheet values

Delays in ns, typical / maximum, at 5 V and 25 °C:

| Type | tPLH | tPHL | Source |
|---|---|---|---|
| 7404 | 12 / 22 | 8 / 15 | TI SN7404, SDLS029C |
| 74H04 | 6 / 10 | 6.5 / 10 | TI TTL Data Book, p. 6-3 |
| 7411 | – / 27 | – / 19 | National DM7411 (1989) |
| 74H11 | 7.6 / 12 | 8.8 / 12 | TI TTL Data Book, p. 6-11 |
| 7437 | 13 / 22 | 8 / 15 | TI TTL Data Book, p. 6-21 |
| 74121, A to Q and Q̄ | 45 / 70 | 50 / 80 | TI TTL Data Book, p. 6-66 |
| 74121, B to Q and Q̄ | 35 / 55 | 40 / 65 | TI TTL Data Book, p. 6-66 |

TI TTL Data Book: *The TTL Data Book for Design Engineers*, second edition, pages dated 10/76. The pulse width of the 74121 is tw = ln 2 · R · C ≈ 0.7 · R · C (p. 6-64).

## Limits

- **Pulse width at 100 pF:** Fairchild's DM74121 data sheet gives the formula for capacitors above 1000 pF and refers to curves below that. At TI's test point of 100 pF and 10 kΩ it gives 693 ns, against 600–800 ns in the table, so ±15 % is realistic.
- **VCC_TIM:** set to 4.7 V (*assumed*). That is just below the 4.75 V minimum of the 74 series; the delays used are those for 5 V.
- **R29:** the board file says 2.9 kΩ, the part *measured* 2.966 kΩ in circuit. With the measured value the pulse is about 5 ns longer.
- **IC36:** no legible type, taken as a 74121 from its wiring. Its [diode test](driver_board.md#parts) differs from IC31, so the part itself may be faulty.
- **Inputs:** IC29 pin 6, IC34 Q and `A1_TRIG_B1` come from outside the simulated part and are set by hand.

## Checking it

```bash
python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --inline docs/sim_probe.html   # after a change to the board
python3 tools/sim_netlist.py kicad/driver_board/driver_board.kicad_pcb --check docs/sim_probe.html    # is the page up to date?
node tools/check_sim_probe.js                                                                        # simulation against sums by hand
node tools/module_equations.js                                                                       # after a change to a schematic
node tools/module_equations.js --check                                                               # are the equations up to date?
```

A git hook (`.githooks/pre-commit`) does this by itself at every commit that touches the schematics, the driver board or these files, and shows which equations changed. It has to be switched on once per clone: `git config core.hooksPath .githooks`.

`check_sim_probe.js` compares the simulated times with sums written out from the data sheet values (14 checks, all passing on 25 December 2026). It shows that the simulation adds up correctly, not that the board behaves this way. `module_equations.js` compares every shortened equation with the full truth table of its gates.

## Why not Verilog

The maintainer suggested a hardware description language such as Verilog. It would suit the gates. The pulse widths, however, come from resistors and capacitors, which plain Verilog would take as fixed times, and changing a value in the browser would not be possible. As I understood it, being able to see the effect of a value mattered most, so the page has its own small simulator in JavaScript.

## Next

The plan is to add IC34 with its clear path, IC31 with delay line 1 and strobe B, so that a whole cycle runs without inputs set by hand. After that it can replace the hand-written logic of the interactive model. The core board can follow the same way once it is traced; the functions of its ICs are already in the part library, their delays are not.
