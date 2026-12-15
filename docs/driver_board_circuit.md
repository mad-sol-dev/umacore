# Driver board: circuit structure

[← Driver board](driver_board.md)

Written by Claude from the traced KiCad board (`kicad/driver_board.kicad_pcb`, state of 12 December 2026) and the part markings read by the maintainer. The tracing of the component side is not finished; open points are listed at the end. Statements marked *assumed* are Claude's reading of the circuit, not confirmed.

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
  CYC["A24, A25<br>cycle start"] --> M34["IC34 74122<br>cycle monoflop"]
  M34 -->|latch enable via IC28| LAT
  M34 --> TIM["IC31, IC18, IC36 74121<br>+ inverter delay lines"]
  TIM -->|strobes| G1
```

## Address path

Ten address lines come in on A13–A22 and are held in three 7475 latches (IC19: 2 bits, IC20 and IC21: 4 bits each). All latch enables share one net, driven by IC28 pin 3 (7437 NAND buffer).

The latched bits feed four 7442 decoders, with the unused high inputs tied to ground:

| Decoder | Inputs | Outputs used | Drives |
|---|---|---|---|
| IC13 | IC19 1Q, 2Q (2 bit) | 1–3 (0 see open points) | IC1 + IC7 |
| IC14 | IC20 3Q, 2Q, 1Q (3 bit) | 0–7 | IC3 + IC9 (0–3), IC2 + IC8 (4–7) |
| IC15 | IC21 2Q, 1Q, IC20 4Q (3 bit) | 0–7 | IC5 + IC11 (0–3), IC4 + IC10 (4–7) |
| IC16 | IC21 4Q, 3Q (2 bit) | 0–3 | IC6 + IC12 |

That is 5 bits for each of two drive directions: 32 × 32 = 1024 addresses. *Assumed:* IC13/IC14 drive one axis (X or Y) and IC15/IC16 the other.

## Drive switches (SN75325)

The twelve SN75325 work in pairs. Each decoder output goes to a source-select input of one chip and a sink-select input of its partner, so one address selects one line end as source in one chip and as sink in the other. Which of the two is switched on is set by the source strobe S1 and the sink strobe S2, i.e. the direction of the current (read or write).

- **Line switches** (IC2/IC8, IC3/IC9, IC4/IC10, IC5/IC11): each output pin pair drives one connector line, the sink output directly, the source output through a diode (CR1–CR16). 16 lines on A44–A59.
- **Group switches** (IC1/IC7, IC6/IC12): outputs go straight to the connector, A36–A43 and A60–A67. No diodes on this board; *assumed:* the diode matrix of the plane is on the core board.

Supply of the drivers: VCC1 (pin 9) on +5 V, VCC2 (pin 16) on the drive supply (A73). Node R (pin 13) of every driver goes through its own resistor R1–R12 to VCC2, and Rint (pin 12) is left open everywhere. Per the data sheet this is the external base-drive setting for source currents above 375 mA. The source collectors (pin 1) of a pair are tied together and fed from VCC2 through one resistor (R16: IC1/IC7, R19: IC6/IC12, R20: IC5/IC11; R14, R15, R17, R18, R21 are on VCC2 with their other end not yet traced, presumably the remaining pairs).

## Timing

*Assumed reading, to be checked once the component side is complete.* Findings, measurements and hypotheses on the timing are collected in [Findings and hypotheses](driver_board_findings.md).

- **IC34 (74122)**: cycle monoflop. Triggered from the connector (A25 on A1, A24 on B2 with pull-down R31) or from IC30 pin 3. Its Q output closes the address latches (via IC28 pin 3) and drives A1/A23 through two paralleled inverters of IC35. Clear comes from IC35 pin 6, an edge pulse formed by C22/R27/CR19 from IC29 pin 8.
- **IC18, IC31, IC36**: the three unmarked 14-pin parts. Their wiring matches a **74121** monoflop: timing capacitor between pins 10 and 11, timing resistor on pin 11, input on 5 (B) and 3/4 (A1/A2), outputs on 6 (Q) and 1 (Q̄), supply on 14/7.
- **Inverter delay lines**: IC23 → IC24 (12 inverters in series, triggered by IC31 Q), IC17 (6 inverters, triggered by IC18 Q, output to A71), IC25 → IC26 (triggered by IC36 Q). Taps go to IC27 (74H00), IC29 (74H50) and IC32 (74H04).
- **Chain**: IC31 starts delay line 1; its end (IC24 pin 8) goes to A7, triggers IC18 and, inverted by IC32, becomes the source strobe S1 of IC1/IC7. IC36 is triggered from a tap combination in IC29 and starts delay line 3.
- **IC22 (75453)** drives transistor TR1 with both outputs in parallel; TR1 reaches A32 through CR18.

## Net names

The board nets are named after the structure above where it follows from copper and data sheets alone; the old names are kept in `kicad/net_names.csv`. Names that depend on an assumed function (LATCH_EN, CYCLE, DELAY…) are only used in the prediction.

| Name | Meaning | Connector |
|---|---|---|
| GND | ground pins of all ICs | A2, A3, A34 |
| +5V | VCC of the TTL parts, VCC1 of the SN75325 | A29, A35 |
| VCC2 | driver supply, pin 16 of all SN75325 | A73 |
| ADR1_G0, G1 / ADR1_L0…L2 | latched address bits, set 1 (decoders IC13 / IC14) | |
| ADR2_L0…L2 / ADR2_G0, G1 | latched address bits, set 2 (decoders IC15 / IC16) | |
| ADR…_IN | the same bits before the latches | A13–A22 |
| SEL1_G…_N, SEL1_L…_N, SEL2_… | decoder outputs (active low) to the driver select inputs | |
| LINE1_0…7, LINE2_0…7 | line switch outputs; `_SRC` is the source side before the diode | A51…A44, A59…A52 |
| GRP1_…, GRP2_…_SRC / _SNK | group switch outputs, source and sink end on neighbouring contacts | A36–A43, A60–A67 |
| S1_…, S2_…, SRCCOL_… | strobes and source collectors of a driver pair | |

The supply nets consist of several copper pieces on the board until the component side is traced; KiCad shows the missing links as ratsnest lines.

The contact order is regular: LINE1_0…7 on A51 down to A44, LINE2_0…7 on A59 down to A52, and every group uses two neighbouring contacts (set 2: group 3 on A60/A61 up to group 0 on A66/A67; set 1: group 3 on A36/A37, 1 on A38/A39, 0 on A40/A41, 2 presumably on A42/A43).

## Connector summary

| Contacts | Function |
|---|---|
| A13–A22 | address in |
| A24, A25 | cycle start (IC34 trigger) |
| A4, A5, A6, A9, A10, A70 | control inputs (IC35, IC32, IC27, IC18) |
| A1, A23, A7, A12, A26, A27, A71, A72 | control/timing outputs |
| A32 | output of TR1 via CR18 |
| A31 – A68 | connected to each other on this board |
| A36–A43, A60–A67 | group switch outputs |
| A44–A59 | line switch outputs |

## Open points in the tracing

Found by checking the traced netlist against the circuit (state of 13 December 2026). Each point is marked with its number on the prediction board (`kicad/prediction/driver_board_predicted.kicad_pcb`, layer User.Comments); the list is `kicad/checks.csv`.

Probable errors in the traced copper:

1. IC35 pins 8 and 10 (two outputs) are paralleled while input pin 11 is open; open it is high, so output 10 is low and works against output 8. Expected: pin 11 on pin 9.
2. IC25 pin 10 and IC33 pin 10 are both inverter outputs on one net and carry opposite levels; two track ends near IC26 pin 10 stop just short of each other.

Missing connections (component side not yet traced):

3. IC31 (74121): A1/A2 open. A 74121 triggers on B only while an A input is low, so they are expected on ground.
4. IC28 ground pin not connected.
5. IC28 pins 1 and 4 open, although both gates are used.
6. IC12 pin 11 (D) open; expected on SEL2_G3_N together with IC6 pin 14.
7. LINE2_5 (IC4 pin 10, CR10) does not reach A54.
8. IC1 pin 2 and IC7 pin 7 (group 2 of set 1) go nowhere; A42 and A43 are open.
9.–14. Strobes: each driver pair has one strobe net between its two chips without a driver, the other strobe is open. Only S1 of IC1/IC7 is driven (IC32 pin 4).
15. Source collectors: IC9 pin 1 alone; R14, R15, R17, R18, R21 with their second end open.
16. Outputs driving nothing: IC34 pin 6, IC28 pin 11, IC35 pin 12; IC33 pin 2 only drives R25/R26/C25. A latch-enable track ends near a track of IC34 pin 6.
17. Track ends 0.1–0.3 mm short of A37–A41.
18. Duplicate references C6, C8, C23, R24; `Cxx` not annotated; values of IC13 (SN7442AN) and IC19 (SN7475N) entered as SN75325N.

Corrected by the maintainer on 12 December 2026: decoder output 0 of IC13 (SEL1_G0_N) and node R of IC1 had been joined to GND and +5V by front tracks; IC22 inputs 1B/2A are now driven by IC35 pin 4.

## Schematics

Generated from the board by `tools/build_schematics.sh`:

- `kicad/readable/driver_board_readable.kicad_pro`, **as traced, gate level**: KiCad 74xx symbols, one symbol per gate, supply units in their own block. Chains of gates (the inverter delay lines) are found automatically and drawn as wired rows. Same netlist and net names as the board (checked with the KiCad netlist export).
- `kicad/prediction/driver_board_predicted.kicad_pro`, **prediction**: the gate-level sheet and a copy of the board with `kicad/prediction.csv` applied: control nets named after their assumed function, missing connections filled in (shown on the board copy as ratsnest lines), IC18/IC31/IC36 as 74121, and the check points of `kicad/checks.csv` marked. Each line of the overlay is one assumption and is listed on the sheet.
- `kicad/driver_board.kicad_sch`: the project's own schematic. It started as a generated label-only sheet and is now edited by hand; the build script leaves it alone once it differs from the generated file.

Inputs: `kicad/parts_readable.csv` (symbol and marking per IC), `kicad/blocks_readable.csv` (blocks on the sheet), symbols from the KiCad 74xx library and `kicad/umacore.kicad_sym` (SN75325, SN75453, 7450, passives, contacts; written by `tools/make_symbols.py`). Parts whose reference appears twice on the board (C6, C8, C23, R24) are left out until the board is fixed.
