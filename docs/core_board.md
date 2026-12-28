# Core board

[← Overview](../README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

The core board holds the memory itself: the core plane with its 10 240 ferrite cores (*assumed*, counted on photos), and the electronics that read and write it. The [driver board](driver_board.md) sits on its back and supplies the drive currents. Its tracks are traced, with no missing connection known; what is left is under [open points](#open). What the circuits are for is mostly interpretation (*assumed*), not confirmed on the running board.

<img src="../photos/module_overview.jpg" width="700" alt="Core plane with the shield removed">

*Core plane with the shield removed, diode matrices left and right.*

## What is on it

```mermaid
flowchart TB
  DRV["Driver board<br>X and Y currents"] --> DIO["Diode matrices<br>CL-X00, CL-Y00"]
  DIO --> CORE["Core plane<br>10 fields of 32 × 32 cores"]
  DRV --> CORE
  CORE -->|S lines| SA["5 × SN7524<br>sense amplifiers"]
  SA --> REG["5 × 74H74<br>data register"]
  REG --> INH["10 × SN75453<br>inhibit drivers"]
  INH -->|I lines| CORE
```

*The signal path. From the sense amplifiers through the register to the inhibit drivers it is traced; the logic ICs around it are left out.*

In KiCad the nets of the ten bits are named alike, here for bit 0: the sense wires `S0_A` and `S0_B`, the output of the sense amplifier `SENSE0`, behind the inverter `SET0_N` to the set input of the flip-flop, the register `REG0` and `REG0_N`, the inhibit winding `I0+` and `I0-`, at the card edge `DIN0` and `DOUT0`. The connections are *traced*. All names at the contacts and the card edge are in the [list of signal names](data/README.md#signal-names).

<div style="overflow-x:auto"><a href="schematics/core_board_data_path.svg"><img src="schematics/core_board_data_path.svg" alt="Schematic of the data path, bits 0 and 1" style="max-width:none"></a></div>

*The data path of bits 0 and 1 from the KiCad schematic, the other eight are alike. Scroll sideways, or click it to open it alone. The [whole schematic](schematics/core_board.svg) is large; zoom in there.*

Five small logic ICs (IC1 to IC5) turn the timing signals of the driver board into the strobe of the sense amplifiers and the clear and clock of the data register. One signal, `DATA_FROM_EDGE` (P1.64), seems to decide whether the register takes the word read from the cores or a new one from the card edge (*assumed*). After reading, the word stays in the register only until the end of the cycle. In detail: [control logic](#control-logic).

A supply section with IC31, Q1 and Q2 makes the drive voltage VCC2 of the driver board (*traced*), see [temperature compensation](#temperature-compensation).

## How the core plane works

A core is a small ferrite ring. It can be magnetised in one of two directions and stays that way without power, so each core holds one bit.

- **Selecting:** every core has one X wire and one Y wire through it, and each carries only half the current needed to switch a core. Only the core where the two active wires cross gets the full current.
- **Words:** the same X and Y wire pass through all ten fields, one core in each. One address therefore reaches ten cores at once, one word of 10 bits.
- **Reading:** the currents switch all ten cores to 0. A core that held a 1 gives a small pulse in the sense wire of its field.
- **Writing:** the currents run the other way and would switch all ten cores to 1. Where a 0 belongs, the inhibit wire of that field cancels part of the current. As reading clears the word, it has to be written back afterwards.

This is how such memories work in general; that this module does the same is *assumed*. The [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) shows one cycle for a word of ten bits; the cores in it are a simple model (*assumed*), the rest is [simulated](../simulation/netlist_simulation.md).

<img src="core_plane_model.svg" width="680" alt="Model of the core plane">

*Claude's model of the plane (assumed); schematic, not to scale.*

| Wire | Looks like | Runs to | Job (*assumed*) | Source of the path |
|---|---|---|---|---|
| X | black | A44–A51 and the left diode matrix CL-X00 | drive, one column per field | *measured* for every second wire end |
| Y | copper | A52–A59 and the right diode matrix CL-Y00 | drive, one row per field | *measured* |
| S0–S9 | green | the SN7524 | sense, one per field | *traced* from the pads on, see [wire ends](core_plane.md#wire-ends-and-pad-names) |
| I0–I9 | copper, twisted pairs (seen at I9 and I8) | the SN75453 | inhibit, one per field | *traced* from the pads on, see [wire ends](core_plane.md#wire-ends-and-pad-names) |

The diode matrices save switches: with 8 line switches and 4 groups per axis, 12 switch pairs are enough for 32 wires (*assumed*).

Paths, measurements and reasoning in detail: [core plane](core_plane.md).

## Open

- The supply voltages. Which contact of the card edge goes where is *traced* for all 96 ([table](module.md#the-card-edge)): 58 are connected, among them GND, +5V (P1.85 to P1.88) and the feed A31/A68 (P1.89 to P1.92); 38 have no copper. What the backplane puts on them is not measured. For A31/A68 there are two hints that disagree: the currents on the board suggest [9 to 10 V](#temperature-compensation), while the Fabri-Tek Model 8, a different product of the same years, runs its drive lines from +15 V and −15 V ([manual](../README.md#references), p. 1-3 and section 3) (*assumed*). C4 sits on this feed (*traced*) and is rated 20 V by its [marking](#parts) (*assumed*, read from the scan by Claude). That excludes anything above 20 V, but not 15 V; the maker also put 20 V parts on the drive supply of the driver board, which carries only about [6 to 7 V](#temperature-compensation) (*calculated*). The [carrier](../README.md#the-module) of the control has a trimmer, several transistors and a few ICs (the maintainer); they may make this voltage (*assumed*). Following P1.89 to P1.92 on the carrier would show it.
- The values of the large tantalum capacitors C2, C6, C17, C18 and C38; C4 and C20 can be read on the scan, C20 only in part ([parts](#parts)). The maintainer has not taken them out, so none is measured. All of them sit between a supply rail and GND (*traced*), none of them sets a time. KiCad has "C?" for them; the numbers in brackets there, for example "(0.08)", mean nothing.
- The nominal value of R9 ([table](#nominal-and-measured-values)). The last line of its marking would settle it without a probe, if it can be seen, and also give the resistance of RT1 at room temperature.
- More on the wiring of the plane: [open points](core_plane.md#open-points).

## Condition

Much better than the driver board, but several diodes in the diode matrices are visibly damaged, mostly in the outermost rows of the left matrix, CL-X7 at the board edge and CL-X0 at the core plane (*seen by the maintainer*, 27 December 2026).

<img src="../photos/core_board/diodes_cl_x7.jpg" width="700" alt="Four glass diodes of the outermost row, the glass of the second and the fourth splintered">

*Diodes 5 to 8 of CL-X7, from left to right, seen from the board edge.*

Judged by Claude from the maintainer's photos (*assumed*), the maintainer agrees with the list. Diodes are counted from the top as the board lies in KiCad; the pad numbers are those of the KiCad footprint.

| Diode | Pad | State |
|---|---|---|
| CL-X7, 6 | 4 | glass splintered, replace |
| CL-X7, 8 | 2 | glass splintered over a large area, replace |
| CL-X7, 7 | 3 | bright spots in the glass, suspect |
| CL-X7, 1 | 9 | cloudy, suspect |
| CL-X0, 6 | 4 | chip at the top of the glass, suspect |
| CL-X0, 7 | 3 | pale, suspect |
| CL-Y0, 8 | 9 | lower half cloudy, watch |

The inner rows are mostly hidden in the photos, and fibres cover diodes 4 to 6 of CL-Y4. None of the diodes has been tested yet. A diode test with the module unpowered works between the common strip and the lower solder joint, without touching the wires of the plane.

**Type:** the maintainer reads "FOH 600" or "EOH 600" (*read*, not certain). That is probably the Fairchild FDH600 (*assumed*). The Fairchild Diode Data Book of 1978 (p. 3-28 and 3-67, summary table) gives it the same values as the 1N4150: 75 V breakdown, 1.0 V at most at 200 mA, 4 ns, 2.5 pF, DO-35. So the 1N4150, which is [still made](parts_availability.md), should do as a replacement (*assumed*).

## Parts

The markings were read off the parts by the maintainer, the functions are Claude's interpretation (*assumed*). The values of the resistors and capacitors are in the KiCad board, except for the large tantalum capacitors ([open](#open)); most were read off the parts, some measured, and which ones is recorded only for the [1 % resistors](#nominal-and-measured-values) and [R13](#control-logic). Values that set times or currents get checked separately. Availability: [parts availability](parts_availability.md).

| Ref | Marking | Part | Assumed function |
|---|---|---|---|
| IC6, IC8, IC9, IC11, IC12 | SN7524N | 5 × dual sense amplifier | reading the cores |
| IC21–IC30 | SN75453BP on the one legible part, the rest hard to read | 10 × 8-pin, dual peripheral driver | the inhibit drivers, one per bit, see [wire ends](core_plane.md#wire-ends-and-pad-names). In each one both channels are in parallel, inputs and outputs (*traced*), probably so that they share the [inhibit current](#temperature-compensation) (*assumed*): a [Byte article of 1976](core_plane.md#sources-on-making-core-planes) does the same with the SN75452 and gives this reason |
| IC13, IC14, IC16, IC17 | SN74H74N | dual D flip-flop | data register, see [control logic](#control-logic) |
| IC18, IC19, IC20 | SN74H01N (IC18 not certain) | quad NAND, open collector | output gates to the card edge, one per bit, enabled by A1 |
| IC2, IC7, IC10 | ITT 74H04N (IC2, IC10), TI SN74H04N (IC7) | hex inverter | IC2: control logic; IC7, IC10: between sense amplifiers and data register |
| IC4 | SN7404N | hex inverter | all six in a row: delay that sets the length of the sense strobe, with slow parts also its start |
| IC3 | SN74H10N (read as "SN74H010N", not certain) | triple 3-input NAND | control logic: clock gate, sense strobe |
| IC5 | SN74121N (as far as legible) | monoflop | delay from A7 to the sense strobe |
| IC1 | "9H00/74H00", second line "PC F 73" (*read* by the maintainer from the photo) | 74H00, quad NAND | control logic: clear, clock, P1.66 |
| IC15 | TI SN74H74N | dual D flip-flop | data register, with IC13, IC14, IC16, IC17 |
| IC31 | LM300; 8-pin round metal can, partly hidden behind a capacitor | LM300 voltage regulator | set point of the drive voltage (*assumed*, see [temperature compensation](#temperature-compensation)) |
| Q1 | 2N1132 | PNP transistor, TO-39 metal can | driver stage between IC31 and Q2, see [temperature compensation](#temperature-compensation) |
| Q2 | Motorola 2N4919, also "339" (rest of that line not read); TO-126, screwed down | power transistor | pass transistor of the drive voltage, see [temperature compensation](#temperature-compensation) |
| CR2 | 1N4003 | rectifier diode | from the collector of Q2 back to A68 (*traced*), protects Q2 when A68 drops first |
| RT1 | no marking found; silkscreen "RT1" | barrel-shaped body with radial leads, lead pitch about 2.5 mm (pitch *measured* by the maintainer), lying at the top edge of the core plane; two tinned tracks run from it to the right, towards IC31 (*read* by the maintainer) | presumably an NTC for temperature compensation (*assumed*) |
| C1, C3 | "CM05ED470J03", "47 ±5% 500V" (*read* by the maintainer) | dipped mica capacitor, 47 pF ±5 %, 500 V (pF from the usual mica marking, *assumed*) | C1 compensates IC31, between pins 6 and 7; C3 sets the pulse of IC5 together with R12 and R13 (both *traced*) |
| C2 | hermetically sealed, value not read (*read* by the maintainer) | tantalum capacitor (*read* by the maintainer) | buffer at A68, the input of IC31; the value follows from the circuit if it is ever needed, so it stays soldered in |
| C4 | "CS13B", "E 156 K +" ([scan](../photos/core_board/c4_marking.jpg), read by Claude, *assumed*) | tantalum capacitor (*read* by the maintainer), 15 µF ±10 %, 20 V by the [CS13 code](driver_board.md#parts) (*assumed*), left soldered in | buffer on `VIN_HIGH` (*traced*) |
| C20 | only "…3B", "…6 K", "10V" in view (scan, read by Claude, *assumed*) | tantalum capacitor (*read* by the maintainer), 10 V, perhaps 33 µF like C1 and C5 of the driver board (*assumed*), left soldered in | buffer on +5V (*traced*) |
| C6, C17, C18, C38 | value not in view; C17 and C18 show "CS13B" (scan, read by Claude, *assumed*) | large tantalum capacitors (*read* by the maintainer), left soldered in | buffers: C17, C18 on `VIN_HIGH`, C6 and C38 on `VCC_SENSE` (nets *traced*) |
| L1, L3 | green cylindrical body, the same colour bands on both: broad silver, grey, a faint greenish one, red, silver (Claude's reading of the scan, *assumed*; the faint band also seen by the maintainer) | inductor, probably 8.2 µH ±10 %, taking the faint band as gold = decimal point (*assumed*). In circuit at 1 kHz: L1 1 µH, 0.65 Ω; L3 7.1 µH, 0.716 Ω (*measured* by the maintainer); at 1 kHz the reactance is far below the resistance, so the inductances are only a rough check | L1 filters +5V for the sense amplifiers, L3 the supply of their threshold dividers from A69 (both *traced*) |
| RN1–RN3 | "CGW", "RN55D", "1210F" (Claude's reading of the maintainer's photo of RN2, *assumed*; RN1 and RN3 not in the photo) | 4 (RN1) or 8 (RN2, RN3) standing metal film resistors on a common bus wire, 121 Ω ±1 % each (*assumed*, from the marking) | presumably the termination of the sense lines at the SN7524 inputs (*assumed*) |
| L2 | silkscreen "L2"; green cylindrical body without colour bands | presumably a 0 Ω link, judged by the shape (the maintainer's assumption, not measured) | link from A32 to the negative supply of the five SN7524 (*traced*) |
| CL-I1, CL-X_00, CL-Y_00 | three white wire links (names in KiCad: it needs a digit at the end, and reads CL-X00 as the diode array CL-X0, hence the underscore); silkscreen beside them "C?-I" (partly under the wire), "CL-X00", "CL-Y00" (Claude's reading of the scan, *assumed*) | wire links in series with the inhibit line of bit 8, the X wire at `WL32` and the Y wire at `WR32` (*traced*) | probably places to clip on a current probe (*assumed*), see [below](#wire-links-and-jumpers) |
| J1–J20, J22 | — | via jumpers, ring 1.63 mm and drilled-out hole 0.8 mm (*measured* by the maintainer); in some the plating is drilled out, which separates the two sides (*read* by the maintainer): drilled J2, J4, J5, J7, J9, J11, J13, J15, J17, J19; plated J1, J3, J6, J8, J10, J12, J14, J16, J18, J20, J22 | J1–J20: a pair per bit that sets whether the data come out true or inverted (*traced*), see [below](#wire-links-and-jumpers). J22 joins the driver of bit 4 to its inhibit line (*traced*) |
| — | three blue wires on the solder side under IC1 (*read* by the maintainer, 27 December 2026) | wire links, IC1 pin 1 to 13, 2 to 12 and 3 to 11; there is no etched track between these pins. In KiCad the maintainer drew them as tracks in place of the wires | with them two gates of IC1 work in parallel for the clear of the register, see [control logic](#control-logic); why, see [below](#wire-links-and-jumpers) |

### Resistors and small capacitors

Values as in KiCad, where the maintainer entered them: *read* where the marking could be read, otherwise *measured* in circuit. Parts in parallel make a reading in circuit lower than the part itself; what the 1 % resistors were made as stands [below](#nominal-and-measured-values). They stay soldered in, as lifting the stiff leads could tear off tracks; on this board only the damaged [diodes](#condition) are to be replaced (the maintainer's decision, 28 December 2026). Connections *traced*, jobs *assumed*. The supply filters and the large tantalum capacitors are in the table above.

| Ref | Value | Where | Job (*assumed*) |
|---|---|---|---|
| R22, R23, R25, R26, R30, R31, R33, R34, R38, R39 | 47 Ω 1 %, 2.5 W | from `VIN_HIGH` to the I winding, one per bit (0, 1, 3, 2, 4, 5, 6, 7, 8, 9) | set the inhibit current |
| R20, R21, R24, R27, R28, R29, R32, R35, R36, R37 | 75 Ω | across the I winding (for bits 4 and 8 through J22 and CL-I1), one per bit (0, 1, 3, 2, 4, 5, 6, 7, 8, 9) | damping when the current is switched off |
| R14 with R15, R16 with R17, R18 with R19 | 3.32 kΩ 1 % (*calculated*, see [below](#nominal-and-measured-values)) with 10 Ω | dividers from A69 behind L3 to GND: the first for IC6 and IC8, the second for IC9 and IC11, the third for IC12 | threshold of the sense amplifiers |
| C25, C29, C31, C35, C36 | 100 nF, 10 V | from these thresholds to GND | keep the threshold steady |
| C23, C27, C28, C34, C39 | 120 pF 10 %, 1 kV | at pin Cext of the five SN7524 | the data sheet gives its times for at least 100 pF there (TI Memory Interface Data Book 1977, p. 43) |
| R12, R13 | 1 kΩ 1 %, 820 Ω | in series from `VCC_TIM` to IC5, with C3 | delay to the sense strobe, see [control logic](#control-logic) |
| R3 | 1 Ω 5 % | from A68 to the emitter of Q2 | series resistor of Q2 |
| R2, R4 | 1 kΩ, 100 Ω | emitter of Q2 to base of Q2; IC31 pin 2 to base of Q1 | base circuits of Q2 and Q1 |
| R1 | 150 Ω 5 % | collector of Q1 to GND | collector load of Q1 |
| R5 | 1 kΩ | IC31 pins 1 (current limit) and 8 (regulated output), joined, to GND | load of the LM300 itself; its current limit seems not to be used |
| R9 with RT1, R7, R8, R6 | 1.95 kΩ together (*measured* in circuit by the maintainer), 10.0 kΩ 1 %, 110 kΩ, 4.32 kΩ 1 % (R7 and R6 *calculated*, see [below](#nominal-and-measured-values)) | divider from the output to IC31 pin 6 | set the drive voltage |
| J21, R11 | 0 Ω; J21 is a green 0 Ω link (*read* by the maintainer) | in the path from Q2 to the output and from there to R9 | links |
| C21; C24, C30, C40 | 10 nF, 50 V | +5V; `VCC_SENSE` | decoupling |

### Nominal and measured values

How the circuit behaves depends on what a part really has; to build the board again one needs the value it was made as. Both are kept: KiCad holds the nominal value, this table the readings.

The resistors marked 1 % in KiCad are, as a rule, metal film types of the RN55 kind (the maintainer's statement); the 47 Ω ones with 2.5 W are larger parts. An RN55 is marked with three digits and a multiplier, for example 1211F for 1.21 kΩ ±1 % ([data sheet](https://www.vishay.com/docs/31027/cmfmil.pdf), p. 4). So 4177, 9174 or 1118 Ω cannot be printed on one, and with ±1 % the values usually come from the E96 series.

| Ref | Reading in circuit | In parallel with it (*traced*) | The part alone (*calculated*) | Nominal value |
|---|---|---|---|---|
| R6 | 4.177 kΩ, *measured* by the maintainer | R7 with R8 | 4.33 kΩ | 4.32 kΩ, E96 (*calculated*) |
| R7 | 9.174 kΩ, *measured* by the maintainer | R6 with R8 | 9.98 kΩ | 10.0 kΩ, E96 (*calculated*) |
| R9 | 1.95 kΩ, *measured* by the maintainer | RT1 | open, as RT1 is not known | open, 1.96 kΩ or more (*calculated*); KiCad keeps the reading, with a question mark |
| R12 | 0.9975 and 1.0010 kΩ with the leads swapped, *measured* by the maintainer | nothing | the same | 1.00 kΩ, E96 (*calculated*) |
| R14, R16, R18 | 1.118 kΩ each, also with the leads swapped, *measured* by the maintainer | the other two dividers, through the common node at L3 and GND | 3.33 kΩ | 3.32 kΩ, E96 (*calculated*) |

The figures come from `tools/drive_current.py`.

**R14 to R19:** six resistors of the same style in a row. R15, R17 and R19 are white, and on one of them "10R0" can be read (*read* by the maintainer): 10.0 Ω in the code of the data sheet (p. 2); the other two are *assumed* to be the same. On R14, R16 and R18 no value can be read, at most "CGW" (*read* by the maintainer).

Why the reading is only a third of the part: from one end of R14 to the other there is a second way, through R15 to GND, up through the other two dividers side by side and back at the common node. That is about 1.7 kΩ across 3.3 kΩ. A check needs only two contacts, with the core board apart from the driver board: A69 leads through L3 to the three dividers and nowhere else (*traced*), so A69 to GND should read about 1.11 kΩ. If the three parts were 1.118 kΩ themselves, it would be about 0.38 kΩ (*calculated*).

### Wire links and jumpers

**Blue wires under IC1:** they put a second gate in parallel for the clear of the ten flip-flops. By the data sheet that is just enough: a clear input of the 74H74 draws up to 4 mA, ten make 40 mA, and one gate of a 74H00 is rated for 20 mA (*calculated*, TI TTL Data Book, pp. 6-50 and 6-2). It cannot be the whole reason, though: the clock inputs draw just as much, and the clock comes from one gate only, IC1 pin 8 (*traced*). Why only the clear got a second gate is open.

**White links CL-I1, CL-X_00, CL-Y_00:** "CL" probably stands for "current loop", a place to clip a current probe around the inhibit, X and Y current (*assumed*). Leaving one out makes no useful variant: without CL-X_00 or CL-Y_00 the 32 words of X or Y address 0 are dead, without CL-I1 bit 8 can no longer be written to 0 (follows from the *traced* nets; that `WL32` belongs to X line 0 is *assumed*). They are not needed to cross other tracks either: only CL-Y_00 has any under it, two on the solder side (*traced*).

**Jumpers J1–J20:** J1/J2 belong to bit 0, J3/J4 to bit 1 and so on up to J19/J20 for bit 9; only bits 4 and 5 (J11/J12, J9/J10) and bits 6 and 7 (J15/J16, J13/J14) are swapped. Each pair decides whether the output gate of the bit gets Q or Q̄ of its flip-flop. In all ten bits Q̄ is connected (for bit 0 `REG0_N` through J1) and Q is drilled out (`REG0` at J2) (*traced*). The output gate inverts, so the word appears on the card edge as it stands in the register; the other way round it would come out inverted (from the *traced* gates). Presumably an option set at the factory (*assumed*).

### Part numbers

| Item | Value |
|---|---|
| Top copper | 256-0230-00 REV (letter handwritten, possibly "W"), 184-0109-01 REV B (`photos/256-0230-00REV.jpg`) |
| Bottom copper | 184-0109-00 REV D, 050-0320-00 REV with "00F" added in black (*read* by the maintainer, [photo](../photos/core_board/part_numbers_bottom.jpg)) |
| Printed, solder side | 256-0230-00 REV.00T, HK 1418 (*read* by the maintainer, same photo) |
| Ink stamp, solder side | octagon with FTI, R, I, 5, MECH, LOT ACCEPT (*read* by the maintainer, 27 December 2026); an inspection stamp, *assumed* from the words. The [driver board](driver_board.md#part-numbers) has the same one with a 4. Drawn at its original size in [`kicad/stamp/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/stamp) |

## Connections

The core board carries the card edge that leads to the control, P1 in KiCad (Claude's choice, not printed on the board). The driver board is connected through 73 stiff, hammer-head shaped pins staked into the core board (about 0.84 × 1.65 mm, 1.67 mm in a [second series](driver_board.md#contact-and-hole-geometry), pitch 3.175 mm, measured by the maintainer), which go into AMP MODU I spring contacts on the driver board. Pin and mounting hole positions: [driver board, connections to the core board](driver_board.md#connections-to-the-core-board).

## Control logic

IC1 to IC5 turn the timing signals of the driver board into strobe, clear and clock for the data register. The equations are *traced*, what they are for is *assumed*.

<div style="overflow-x:auto"><a href="schematics/core_board_control_logic.svg"><img src="schematics/core_board_control_logic.svg" alt="Schematic of the control logic, IC1 to IC5" style="max-width:none"></a></div>

| Signal | Made from (*traced*) | Job (*assumed*) |
|---|---|---|
| Sense strobe, IC2 pin 10 | IC5 (74121) is started by A7 while P1.64 is low. IC3C combines its Q̄ with its Q after the six inverters of IC4; IC2E inverts the result. Reaches all ten sense amplifiers | a pulse of about six gate delays that starts when the IC5 pulse ends |
| Clear, IC1 pins 3 and 11 (two gates in parallel, joined by the three [blue wires](#parts)) | low while P1.64 and A26 are both low. A26 is P1.11 OR IC34 Q on the driver board, so with P1.64 and P1.11 low the clear is on at rest, is released during the cycle and comes back about three gates after P1.67 rises. Reaches all ten flip-flops (IC17 *traced*, IC13 to IC16 *measured* by the maintainer, continuity, 26 December 2026) | holds the register cleared between read cycles; a word that was read stays in it only until the end of the cycle |
| Read or write, A70 | P1.64 behind two inverters, IC2A and IC2F (part of the track runs hidden under IC3). Goes to IC5, to the clock gate IC3A and over A70 to IC18 on the driver board | low = read: IC5 can make the sense strobe and IC18 the pulse on P1.66; high = write: the clock gate is open instead |
| IC1 pin 8 | NOT(A25) OR (P1.64 AND A27 AND NOT A26); reaches all ten flip-flops, IC13 to IC17 (*measured* by the maintainer, continuity, 26 December 2026) | clock: takes over the data from the card edge before a write, when the first of P1.5 and P1.11 goes low while no cycle runs. If they stay low, that happens at the end of the cycle before, but only if P1.64 is high by then: after a read cycle the clear wins, and raising P1.64 later gives no clock while both are low. See "Write after a read" below. The start edge itself gives no clock |
| Output enable, A1 | P1.3 behind two inverters of the driver board (A4 to A1). Reaches all ten output gates IC18 to IC20 (A1 to IC18 pin 1 *measured* by the maintainer, continuity, 26 December 2026; the tracks to IC20 pins 4 and 10 run hidden under IC20) | puts the register on the card edge while P1.3 is high. With P1.3 low the driver board also starts no cycle and blocks its strobes, so P1.3 looks like a module select |
| P1.66 | NAND of A71 and A72 | a short low pulse after IC18 on the driver board has ended, perhaps "data valid". It is low from 360 to 415 ns after the start edge; the data outputs are settled by about 361 ns (*calculated*), so its end is the safe moment to take the word |

**Write after a read:** the end of the read cycle clears the register, and if `READ_EN_N` and `WRITE_EN_N` stay low, raising `DATA_FROM_EDGE` (P1.64) afterwards gives no clock. The write cycle would then write only zeros. One order that works: both enables high, then `DATA_FROM_EDGE` high, then the enables low again (*calculated*, in the [simulation](../simulation/netlist_simulation.md) too). After the enables have gone high, the next start edge has to wait about 1 µs, because `READ_EN_N` going high sets the monoflops of the driver board off once, without a current ([how to drive it](../simulation/netlist_simulation.md#how-to-drive-it)). How the control did it is not known.

Where the equations come from: [equations of the joined boards](../simulation/netlist_simulation.md#equations-of-the-joined-boards). The signal names of the P1 contacts: [the card edge](module.md#the-card-edge).

**When the sense strobe comes** (*calculated*). The pulse of IC5 is set by R12, R13 and C3. R12 reads 0.9975 kΩ and 1.0010 kΩ with the leads swapped, R13 0.8291 kΩ (*measured* by the maintainer in circuit, 26 December 2026); R12 is one of the 1 % resistors, so 1.00 kΩ. With C3 = 47 pF (*assumed* from the marking) the pulse is ln 2 × 1.83 kΩ × 47 pF ≈ 60 ns. Counted from the start edge on A24, with typical delays:

| Step | Time |
|---|---|
| both read currents on ([one cycle](../simulation/netlist_simulation.md#one-cycle)) | 229 ns |
| A7 rises at 188 ns, IC5 Q̄ follows after 40 ns and ends its pulse 60 ns later | 288 ns |
| sense strobe, through IC3C and IC2E, about 55 ns long | 300 to 355 ns |
| word in the register | 341 ns |
| read currents off | 395 ns |

So the sense amplifiers look 70 to 125 ns after both currents have been switched on, and are done 40 ns before they go off. At these small values a 74121 can be off by about a third (70 to 150 ns at the test point 80 pF / 2 kΩ in the data sheet); the strobe then comes at 295 to 335 ns or at 320 to 375 ns, and it still fits. With all delays at their maximum at once it comes too late: 516 to 576 ns, while the read currents go off at 469 ns. The six inverters of IC4 are the reason. The strobe can only start when Q of IC5 has passed them, and with slow parts that takes longer than the pulse of IC5 itself; with typical parts it is ready 5 ns before the pulse ends.

Read this way P1.64 low means read and restore, P1.64 high means write new data. With P1.64 low the clock gate IC3A is shut. A low P1.5 still gives a clock edge at the end of the cycle, but the clear follows about one gate later and wins (from the *traced* equations). P1.66 only pulses when reading. Whoever reads has to take the word from the card edge before the cycle ends; P1.66 may be the pulse for that.

## Temperature compensation

The connections of the regulator are *traced*; what they are for is *assumed*, Claude's reasoning from how such memories usually work.

The switching threshold of ferrite cores drops as they warm up. In a coincident-current memory the selected core gets the full current and has to switch, while every other core on the same X or Y line gets half the current and must not. If the stack warms up and the current stays the same, half-selected cores start to switch and data is lost; if it is cold, the full current may not be enough. So the drive current is usually reduced as the temperature rises.

The SN75325 on the driver board only switch; the current follows from the drive voltage VCC2 (A73) and the source resistor pairs R14–R21 on the driver board (*traced*, see [circuit](driver_board_circuit.md#drive-switches-sn75325)). To track the temperature, the drive voltage has to be regulated. The parts on the core board fit this:

- RT1, a barrel-shaped part with radial leads at the top edge of the core plane, presumably an NTC (resistance not measured).
- IC31, an LM300: a voltage regulator of the LM100/LM200/LM300 family, which drives an external pass transistor for larger currents; here the set point and control amplifier.
- Q2 (2N4919), screwed down, as the pass transistor carrying the drive current.
- Q1 (2N1132) as the driver stage between IC31 and Q2.

<div style="overflow-x:auto"><a href="schematics/core_board_supplies.svg"><img src="schematics/core_board_supplies.svg" alt="Schematic of the supplies and the drive voltage regulator" style="max-width:none"></a></div>

The whole control loop can be followed on the board (*traced*): A68 feeds IC31 and, through R3, the emitter of Q2. IC31 pin 2 drives Q1 through R4, Q1 drives the base of Q2. From the collector of Q2 the way goes through J21 and R11 (both entered as 0 Ω in KiCad) to R9 with RT1 in parallel, then through R7 to the feedback input, IC31 pin 6; R8 and R6 go to GND, C1 sits between pins 6 and 7. RT1 is in the upper part of the divider: if it is an NTC, a warmer stack gives a lower voltage, the direction needed here (*assumed*). The output is taken between J21 and R11 and goes to A73, so this regulator makes VCC2 for the drivers on the driver board (*traced*; part of the track runs hidden under R11). IC31 pin 5 (reference bypass) is not connected, as the maintainer confirmed on the board (26 December 2026). That is a normal way to use the LM300: the pin only takes an optional capacitor against noise. The data sheet gives the output noise for both cases, 0.005 % without and 0.002 % with 0.1 µF (typical), and its circuits with an external PNP transistor leave the pin open. C1 with 47 pF between pins 6 and 7 is the value of those circuits, too.

What the values give:

| Quantity | Result | Source |
|---|---|---|
| Output of the regulator | 6.2 to 6.9 V, typically 6.5 V, with R7 = 10.0 kΩ and R6 = 4.32 kΩ ([nominal values](#nominal-and-measured-values)) and the 1.95 kΩ *measured* across R9 and RT1 in circuit; the range is the feedback voltage of the LM300 (1.63 to 1.81 V, data sheet). It falls towards 5.6 V when RT1 goes to 0 Ω | calculated |
| Current of one drive line | about 160 to 190 mA, through the source resistor pairs R14–R21 of the driver board. With small or large drops *assumed* for switches and diodes: 120 to 215 mA | calculated |
| Base drive of the drivers through R1–R12 (270 Ω) | good for about 120 to 175 mA, from the formula in the SN75325 data sheet, which counts on the lowest VCC2. The resistor of 575 Ω inside the IC would only do for 60 to 85 mA at this voltage | calculated |
| Inhibit current through 47 Ω | 150 to 180 mA, as much as a drive line, needs about 8 to 10 V on A31 (5 Ω for the winding and 0.3 V for the switch *assumed*); 12 to 15 V would give 220 to 280 mA | calculated |
| Threshold of the sense amplifiers | about 14 mV from the 3.32 kΩ / 10 Ω dividers at 4.6 V on A69, 15 mV at 5.0 V; the data sheet of the SN7524 allows 15 to 40 mV. The 3.32 kΩ follow from [readings in circuit](#nominal-and-measured-values). The other reference input, pin 4, is on GND at all five (IC12 *traced*, the other four *measured* by the maintainer, continuity, 26 December 2026) | calculated |

The figures come from `tools/drive_current.py`. The regulator and the two sets of resistors on the driver board agree with each other: this divider cannot give more than about 7 V, and all three are made for well under 250 mA per line. The inhibit current only fits with a lower supply: it should be about as large as the current of one drive line. So A31 may carry nearer 9 to 10 V than 12 to 15 V (*assumed*; the LM300 needs at least 8.5 V at its input, which is A68 and joined to A31 on the driver board). The voltage on A31 will tell.

Checks that need no desoldering: read across R9 while gently warming RT1; if RT1 is an NTC, the reading falls. Later, in operation, watch the drive voltage while warming RT1.

## KiCad project and scans

The project is `kicad/core_board/`, drawn from the component side. The tracks are drawn, with no missing connection known.

<a href="https://mad-sol-dev.github.io/umacore/docs/module_nets.html?board=core"><img src="net_highlight/core_board_copper_small.jpg" width="520" alt="Traced copper of the core board over the scan of the component side"></a>

*The traced copper over the scan of the component side, shield and lid removed: front copper red, back copper blue, pads ochre. Drawn from the board file by `tools/net_highlight.py --stills` (written by Claude). The interactive version, one net at a time: [nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html?board=core).*

- **Tracks:** the solder side was converted from the scan with [pcbscan](https://github.com/mad-sol-dev/pcbscan) and corrected by hand. `tools/check_core_board.py` compares the copper with the regular structure of the ten data bits: all 262 links are drawn, none is open. The three straight tracks on the solder side under IC1 (pins 1 to 13, 2 to 12, 3 to 11) are not etched copper: the maintainer drew them in place of the blue wires. On the board the `CLK` track to IC1 pin 8 runs straight under the wires (Claude's reading of the scan, *assumed*); in KiCad it is led around these tracks.
- **Schematic:** `core_board.kicad_sch`, drawn by function. It started as a draft generated by Claude from the copper and is not generated again: the maintainer edits it by hand, Claude changes it by script when asked to. Wires are joined in copper on the board (*traced*), except the three blue wires under IC1. No *assumed* links (dashed orange lines, graphics without a connection) are left. `tools/check_core_schematic.py` compares schematic and copper pin by pin, and the part types.
- **Outline:** 152.71 × 152.54 mm (an earlier measurement: 152.68 × 152.45 mm), edge connector tab 123.4 × 10.15 mm (*measured* by the maintainer); the tab is centred on the outline (*assumed*).
- **Pins and holes:** A1–A73 and H1–H4 are taken over from the driver board, transposed because the two boards sit back to back.
- **Scans:** both sides at 1200 dpi, kept locally because they are too large for the repository. The board lay on its pins and parts on the scanner glass, which shrinks it across the scan line and leaves it slightly trapezoidal; `tools/rectify_scan.py` maps a scan to true scale from the four board corners. The rectified solder side is embedded as reference image for [pcbscan](https://github.com/mad-sol-dev/pcbscan).
- **ICs:** placed from the hole pattern in the scans, positions corrected and numbered by the maintainer.
- **Resistors and capacitors:** placed from the scans, with the values the maintainer entered; positions and pitches are still to be checked. The maintainer marked 16 positions as not fitted, in KiCad as DNP: C7–C16 (one per inhibit line), C5, C22, C26, C33 and C37 (on the negative supply of the sense amplifiers, *traced*) and R10. The empty places on the negative supply fit [TR1](driver_board_timing.md#tr1-the-pulse-transformer), which seems to make this supply only as a pulse during the read: capacitors there would load the pulse (*assumed*).
- **Placed by the maintainer:** the diode matrices, IC31 (LM300), Q1 (2N1132, TO-39), Q2 (2N4919, TO-126), CR2 and the solder pads for the wire ends of the core plane.
- **RT1:** placed by Claude on the two leads visible in the solder-side scan, a placeholder footprint with the pitch of about 2.5 mm from the [parts table](#parts). The position is *assumed*, to be checked.
- **Diode arrays:** the silkscreen reads CL-X00 at the left matrix and CL-Y00 at the right one (*read* by the maintainer). In KiCad CL-X0–CL-X7 are on the left, CL-X0 next to the core plane; CL-Y0–CL-Y3 in the upper and CL-Y4–CL-Y7 in the lower row on the right, each row counted from the core plane outwards. This numbering is Claude's choice, not printed on the board. The same two labels stand right beside two white wire links, which are CL-X_00 and CL-Y_00 in KiCad; the print probably means the links, as both sit in the wire of address 0 of their axis (*assumed*). In these pages CL-X00 and CL-Y00 stand for the matrices.
- **Solder pads `WV1`–`WV16`:** the pads on the solder side below them are `WVB1`–`WVB16`, on the same nets.

Next: [driver board: one cycle and findings](driver_board_findings.md).
