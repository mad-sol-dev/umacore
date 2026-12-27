# Driver board: one cycle and findings

[← Documentation](README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

What the driver board seems to do in one memory cycle, and what is still open. The connections are *traced*; what they mean is Claude's interpretation (*assumed*), as the board has not been powered yet. How they were traced is in [circuit structure](driver_board_circuit.md). The reasoning, the measurements and the delay lines stage by stage are in [timing in detail](driver_board_timing.md).

The [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) plays the same cycle step by step (from github.com, download [interactive_model.html](../simulation/interactive_model.html) and open it in a browser). It also shows what the core board does with the word meanwhile. Its times come from the [simulation from the netlist](../simulation/netlist_simulation.md) of both boards. The connections drawn in its diagram are checked against the netlist of the KiCad schematic by `simulation/tools/check_model_nets.py` (92 checks, all passing on 27 December 2026).

## One memory cycle

Reading a core memory clears the word, so it has to be written back. The driver board seems to do both by itself after one start edge (*assumed*):

| Step | What happens | Timed by | Duration (*calculated*) |
|---|---|---|---|
| 1. Start | an edge on `CYCLE_START` (contact A24) starts the cycle; the address is held and the strobes are enabled | IC34 | until step 5 |
| 2. Read | the read strobe switches the read current on, first through one of the two drive wires, about 120 ns later also through the other | IC31 | about 300 ns |
| 3. Hand-over | the end of the read pulse runs through a chain of inverters and starts the write pulse | delay line 1, IC36, first stages of delay line 3 | about 225 ns |
| 4. Write back | the write strobe switches the current in the opposite direction | IC36 | about 245 ns |
| 5. End | the end of the write pulse runs through a second chain and resets IC34; the address is released | delay line 3 | about 130 ns |

![Cycle sketch](driver_board_timing_cycle.svg)

*Unit-delay sketch by Claude (`tools/timing_sketch_cycle.py`), not a measurement.*

The whole cycle takes about 980 ns. The table gives the times of the strobes; the drive switches follow 20 to 35 ns later. About 75 ns pass between the start edge and the read strobe. The durations come from the [simulation from the netlist](../simulation/netlist_simulation.md#one-cycle) with typical data sheet delays; the timing capacitors C21, C23 and C24 are not measured and *assumed* 100 pF like C25. The interactive model shows the same times. The sketch above comes to about 860 ns, because it counts 10 ns for every gate and leaves out the trigger delays of the monoflops. How the board would be driven is described [there](../simulation/netlist_simulation.md#how-to-drive-it) too.

## What else was found

- **Timing without a clock:** three monoflops (one-shots: circuits that give one pulse of a fixed length) set the pulse lengths, and chains of inverters, about 10 ns each, set the pauses between them (*traced*, the 10 ns from the data sheet).
- **Cycle types:** `WRITE_EN_N` (A5), `READ_EN_N` (A6), `SEQ_A` (A9) and `SEQ_B` (A10) seem to select the full read and write-back cycle, or reading or writing alone (*assumed*). With all inputs open nothing starts. [All contacts](driver_board_timing.md#inputs-and-outputs-of-the-timing)
- **Signals for the core board:** IC18 gives a short pulse on A71/A72 inside the read pulse. On the core board both go to one gate that drives P1.66 on the card edge (*traced*); the strobe of the sense amplifiers comes from IC5 there, started from A7 ([control logic](core_board.md#control-logic)).
- **`READ_EN_N` starts IC31 too:** when it goes high at rest, the monoflops run through once with the strobes blocked, and the next start has to wait about 1 µs for that (*calculated*, [how to drive it](../simulation/netlist_simulation.md#how-to-drive-it)).
- **Two factory changes:** each is a cut track and a glued blue wire (*measured*). One makes the write strobe start about 60 ns earlier (*calculated*), the other feeds IC30 from IC28 instead of IC34, with no visible effect on the cycle at typical delays (*calculated*) ([IC33](driver_board_timing.md#ic33-and-the-factory-wire), [IC34/IC30](driver_board_timing.md#the-second-factory-change-at-ic34ic30)).
- **Own supply for the timing:** the timing parts run on their own rail VCC_TIM behind a resistor and a Zener diode of about 4.6 V (*measured*), so it is probably fed from well above 5 V (*assumed*). [VCC_TIM](driver_board_timing.md#vcc_tim-the-supply-of-the-timing-parts)
- **Low supply lockout:** a divider on +5V seems to keep the strobes off below about 3.7 V (*assumed*).
- **TR1:** a 1:1 pulse transformer that pulls `VEE` (A32), the negative supply of the sense amplifiers, low from the start of the read pulse; measured well enough to be rewound. [TR1](driver_board_timing.md#tr1-the-pulse-transformer)

## Open points

- IC33: series (7411, 74H11 or 74LS11); no marking is left, so only a test of the part out of circuit would tell. *Assumed:* not critical. Gate 1 enables the strobes long before they switch; gate 3 adds its delay to the start and the end of the write strobe alike, and the 7411 (delay of a rising edge 27 ns, of a falling one 19 ns at most, National DM7411) and the 74H11 (7.6/8.8 ns typical, TI TTL Data Book p. 6-11) differ by 10–20 ns against a write pulse of about 250 ns. A replica can use either; the 74H11 matches the H series around it.
- IC36: its diode test differs from that of IC31 ([parts](driver_board.md#parts)), so the part may be faulty (*assumed*). It has to be checked before it is used.
- What `VIN_HIGH` (A31/A68) carries; *assumed* well above 5 V (see [VCC_TIM](driver_board_timing.md#vcc_tim-the-supply-of-the-timing-parts)).

To check once the board can be powered: IC34 pin 8 against IC35 pin 6 (does the clear end the window?), IC28 pins 6 and 11 against IC31 pin 6 and IC36 pin 6, and the voltage on IC33 pin 2.

Next: the [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html), the same cycle step by step.
