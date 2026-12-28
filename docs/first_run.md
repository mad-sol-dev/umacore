# First run (draft)

[← Overview](../README.md) · [Core board](core_board.md) · [Driver board](driver_board.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

The module has not been powered yet. James R. Jones got a core stack without a data sheet to run and wrote down how he found its currents ([Byte, July 1976](https://ed-thelen.org/comp-hist/Byte/76jul.html), from "Tests" on). This page carries his way over to the UMACORE. It is Claude's draft, nobody has tried it.

## Before switching on

Nothing is powered until all of this is settled:

- **Supplies:** the voltages of `VIN_HIGH` and the other supply contacts are known ([open](core_board.md#open)).
- **Current limit:** every supply has one, and its value is written down first. The values are not set yet, they follow from the supplies.
- **Diodes:** all diodes of the matrices are tested, the damaged ones replaced ([condition](core_board.md#condition)).
- **Driver board:** the replica is built and its parts are tested ([replica plan](driver_board.md#replica)).

Stop when a supply reaches its limit, a part gets warm, or a drive line carries more than about 215 mA, the upper end of the [calculated range](core_board.md#temperature-compensation).

## Steps

### 1. Driver board on a substitute load

This step is not in Jones's article. It is here because the core plane cannot be replaced.

In the simulation the driver board runs a cycle without the core board (*calculated*). It needs the control signals and the supplies (+5 V, `VIN_HIGH`, GND) at its contacts, and an adjustable supply at A73 for the drive voltage. The load stands for one X wire and one Y wire, here for address 0 (contacts *traced*):

| Axis | Line contact | Group contact, source | Group contact, sink |
|---|---|---|---|
| X | A51 | A40 | A41 |
| Y | A59 | A67 | A66 |

For each axis: 2 Ω from the line contact to a common point, one diode from the source contact to this point, one from this point to the sink contact. A wire of the plane reads 1.8 to 2.4 Ω (*measured* by the maintainer, test leads included). The load has no inductance, so the edges will be steeper than with the plane.

To check: about 160 to 190 mA per line at 6.5 V, the opposite direction when writing, Y about 118 ns before X when reading, read and write switches never on together, no current after the end of the cycle (all *calculated*).

### 2. The test cycle

- **Slow:** below 1 kHz. Jones did this to protect his SN75325.
- **One address**, always the same. Its old word is lost, the others stay.
- **Always the cycle "write a new word", with ten ones.** It reads first and then writes. So each cycle reads the ones that the cycle before has written, and the cores switch back and forth all the time (*assumed*, as for the cores in the simulation). The cycle "read and write back" is no use at the start: as long as the sense amplifiers see nothing, it writes zeros.

The levels and their order are in [how to drive it](../simulation/netlist_simulation.md#how-to-drive-it).

### 3. Both boards, drive voltage from outside

Jones had an adjustable supply each for X, Y and inhibit. Here a regulator on the core board makes one fixed voltage for X and Y. It reaches the driver board only through A73 (*traced*). If the replica gets no contact at A73, an adjustable supply can take its place there, without soldering on the core board (*assumed*). The temperature compensation is then out of action.

Switch the drive voltage on last and off first (*assumed* to be the safer order). Start at about 5 V, which gives about 100 to 135 mA per line (*calculated*, typical drops). Go no higher than 7 V, the most the regulator could give (*calculated*). Our copy of the SN75325 data sheet names no lower limit for this supply; the SN75327 of the same family is specified from 4.5 V.

### 4. Look for the cores

Oscilloscope with two channels, as a difference, at one pair of inputs of an SN7524: pins 2 and 3 or pins 6 and 7. Not at the wires of the plane.

At first only the edges of the currents show, Y, then X. Raise the drive voltage in small steps. When another pulse follows the X edge, a core switches. Jones measured about 40 mV for a 1. His threshold was adjustable, ours is fixed at about [14 mV](core_board.md#temperature-compensation) (*calculated*).

### 5. Cross-check with one current

Take one of the two currents away. The pulse has to disappear completely. If it only moves, one current alone already switches cores, or the two do not match. Jones saw too much current in two more ways: the pulse got smaller, and another one came after the edge of the first current.

On the replica the resistor pair of an axis could be left open for this test: R16/R17 for X, R18/R19 for Y, both when reading (*traced*). A small current through the 270 Ω at node R remains.

### 6. Inhibit

The inhibit current comes from `VIN_HIGH` through 47 Ω per bit. It should be about as large as the current of one line, which takes about 8 to 10 V (*calculated*). Use the test cycle with ten zeros: the pulse from step 4 must be missing in all ten bits.

After that mixed words, then "read and write back". With this cycle the old content of the other addresses can be read before anything is written there.
