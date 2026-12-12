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

*Assumed reading, to be checked once the component side is complete.*

- **IC34 (74122)**: cycle monoflop. Triggered from the connector (A25 on A1, A24 on B2 with pull-down R31) or from IC30 pin 3. Its Q output closes the address latches (via IC28 pin 3) and drives A1/A23 through two paralleled inverters of IC35. Clear comes from IC35 pin 6, an edge pulse formed by C22/R27/CR19 from IC29 pin 8.
- **IC18, IC31, IC36**: the three unmarked 14-pin parts. Their wiring matches a **74121** monoflop: timing capacitor between pins 10 and 11, timing resistor on pin 11, input on 5 (B) and 3/4 (A1/A2), outputs on 6 (Q) and 1 (Q̄), supply on 14/7.
- **Inverter delay lines**: IC23 → IC24 (12 inverters in series, triggered by IC31 Q), IC17 (6 inverters, triggered by IC18 Q, output to A71), IC25 → IC26 (triggered by IC36 Q). Taps go to IC27 (74H00), IC29 (74H50) and IC32 (74H04).
- **Chain**: IC31 starts delay line 1; its end (IC24 pin 8) goes to A7, triggers IC18 and, inverted by IC32, becomes the source strobe S1 of IC1/IC7. IC36 is triggered from a tap combination in IC29 and starts delay line 3.
- **IC22 (75453)** drives transistor TR1 with both outputs in parallel; TR1 reaches A32 through CR18.

## Supply nets

Found from the supply pins; on the board still split into several nets until the tracing is complete:

| Function | Board nets (current names) | Connector |
|---|---|---|
| GND | `Net-(IC25-Pad7)`, `Net-(CR19-Pad2)` | A2, A3, A34 |
| +5 V | `Net-(A29-Pad1)`, `Net-(C20-Pad2)`, `Net-(IC1-Pad9)`, `Net-(IC36-Pad14)` | A29, A35 |
| VCC2 (driver supply) | `Net-(A73-Pad1)` | A73 |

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

Found while working out the structure; each is either a missing track or a net name to check.

- IC1 pin 13 and R1 pin 2 are on the +5 V net. All other drivers have node R on its own resistor to VCC2, so this is probably a wrong net assignment.
- IC13 pin 1 (decoder output 0) is on the ground net. A TTL output is not tied to ground; probably a wrong net assignment.
- IC1 pin 2 (W) and IC7 pin 7 (Y) go nowhere, A42 and A43 are open: presumably these belong together (group switch outputs 7 and 8).
- IC4 pin 10 / CR10 do not reach A54.
- IC12 pin 11 (D) is open; expected on IC16 output 3 together with IC6 pin 14.
- Strobes: S1 and S2 are only partly connected (e.g. S2 of IC1/IC7, S1 of IC3/IC9 open).
- IC28 has no ground yet; IC28 pin 1, IC27 pins 4/5, IC29 pins 3/10 are open.
- IC35 pins 8 and 10 (two outputs) are paralleled, but input pin 11 is open; expected on pin 9.
- IC31 inputs A1/A2 and IC36 A2 are open.
- R14, R15, R17, R18, R21: second end not traced.
- Board values: IC13 is entered as SN75325N (is SN7442AN), IC19 as SN75325N (is SN7475N).

## Schematics

Both schematics are generated from the board by `tools/build_schematics.sh` and are rebuilt from scratch on every run, so they are not edited by hand.

- `kicad/driver_board.kicad_sch`, **as traced**: every pin carries a label with the net name from the board, nothing added or corrected. The KiCad netlist of this sheet matches the board net for net.
- `kicad/prediction/driver_board_predicted.kicad_pro`, **prediction**: the same sheet with `kicad/prediction.csv` applied on top: supply nets merged and named, control nets named after their assumed function, the probable tracing errors above corrected, IC18/IC31/IC36 drawn as 74121. Each line of that file is one assumption and is listed on the sheet.

Inputs: `kicad/parts.csv` (symbol and marking per IC), `kicad/layout.csv` (blocks on the sheet), symbols from `kicad/umacore.kicad_sym` (written by `tools/make_symbols.py`, all pins visible). Parts whose reference appears twice on the board (C6, C8, C23, R24) are left out until the board is fixed.
