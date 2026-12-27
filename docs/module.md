# The whole module

[← Documentation](README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

The module is a memory for 1024 words of 10 bits (*assumed* from the address lines and photos), made of magnetic cores that keep their content without power. It consists of two boards screwed together. The core board carries the cores, the electronics for the data and the card edge to the control. The driver board on its back holds the address, makes the timing and switches the drive currents.

The connections below are *traced*. What they are for is Claude's interpretation (*assumed*); the module has not been powered yet.

## Block diagram

```mermaid
flowchart TB
  EDGE["Card edge P1, to the control"]
  subgraph DRV["Driver board"]
    TIM["Timing<br>read, then write"]
    ADR["Address<br>latches and decoders"]
    SW["Drive switches<br>X and Y"]
  end
  subgraph CB["Core board"]
    CORE["Core plane<br>with diode matrices"]
    SA["Sense amplifiers"]
    REG["Data register<br>10 bits"]
    INH["Inhibit drivers"]
    REGU["Regulator of the<br>drive voltage"]
  end
  EDGE -->|address| ADR
  EDGE -->|control| TIM
  TIM -->|busy| EDGE
  EDGE -->|data in| REG
  REG -->|data out| EDGE
  EDGE -->|supply| REGU
  REGU --> SW
  ADR --> SW
  TIM --> SW
  SW -->|X and Y currents| CORE
  CORE -->|sense wires| SA --> REG --> INH -->|inhibit wires| CORE
```

*Simplified: the control logic of the core board and the smaller supplies are left out.*

## What goes in and out

The control puts a 10-bit address and a few control levels on the card edge and gives a start edge. The module runs the cycle by itself and reports that it is busy. Ten data lines go in, ten others come out. An address selects one X wire and one Y wire. Ten cores sit where they cross, one per bit.

In these pages `P1.n` is contact n of the card edge, and an `A` with a number, such as A24, is one of the 73 contacts between the two boards. Names such as `CYCLE_START` are [ours](data/README.md#signal-names), not printed on the boards; `_N` at the end means active low. Both boards count their parts from 1, so a part number needs its board: IC31 is a voltage regulator on the core board and a pulse generator on the driver board.

## A read cycle

1. `CYCLE_START` rises. The driver board holds the address, and `CYCLE_BUSY_N` goes low.
2. The X and Y currents push all ten cores to 0. A core that held a 1 gives a small pulse on its sense wire.
3. The sense amplifiers put the word into the data register, and from there it goes to the card edge. `DATA_VALID_N` gives a short low pulse.
4. Reading has erased the word, so it is written back: the currents run the other way and push the cores to 1. Where a 0 belongs, the inhibit wire holds the core back.
5. `CYCLE_BUSY_N` goes high after about 980 ns (*calculated*), and the register is cleared. The control has to take the word before that.

For this cycle `READ_EN_N` and `WRITE_EN_N` are low, `SEQ_A`, `SEQ_B` and `MODULE_SEL` high and `DATA_FROM_EDGE` low.

## A write cycle

The same cycle, but with `DATA_FROM_EDGE` high. The read half only erases the old word; the sense amplifiers stay off. The register holds the new word from the card edge, and the second half writes it.

The register takes the new word when the first of `WRITE_EN_N` and `READ_EN_N` goes low while no cycle is running; if they stay low, it does so at the end of the cycle before (from the *traced* gates). So the data has to be there before the start edge. A write directly after a read needs one step more and a pause of about 1 µs (*calculated*), see [control logic](core_board.md#control-logic).

More on this: [core board](core_board.md), [one cycle of the driver board](driver_board_findings.md) and the [interactive model of both boards](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html).

## The card edge

P1 has 96 contacts, 48 per side, 2.54 mm pitch (from the KiCad footprint). In the [photo on the start page](../README.md) it is plugged into the green connector of the carrier, which leads on to a card edge of its own (*assumed*, from the photos). Whether the parts on the carrier change the signals on the way is not known; the table describes P1 itself. 58 are connected, 38 have no copper. The names are ours, not Vickers' or Fabri-Tek's; `_N` at the end means active low. In the last column, *traced* is where the contact leads. *Job assumed* means that the sentence is Claude's reading of the circuit.

**Can you tell what the control put on these contacts?** Hints are welcome as [issues on GitHub](https://github.com/mad-sol-dev/umacore/issues). The voltages matter most: only +5 V is clear, from the logic parts it feeds, and nothing has been measured yet.

### Supply

| Contacts | Name | What it does | Source |
|---|---|---|---|
| P1.1, 2, 4, 94, 95, 96 | `GND` | Ground. | traced |
| P1.85, 86, 87, 88 | `+5V` | Supplies the logic on both boards. | traced |
| P1.89, 90, 91, 92 | `VIN_HIGH` | Feeds the drive voltage regulator, the inhibit lines and the supply of the timing parts. **Voltage unknown**; the currents on the core board suggest 9 to 10 V (*assumed*, see [temperature compensation](core_board.md#temperature-compensation)). | traced |

### Address

X and Y are the two drive axes. Per axis, three bits select one of eight lines and two bits one of four groups. How the control numbered the bits is not known.

| Contact | Name | What it does | Source |
|---|---|---|---|
| P1.33 | `ADDR_X_L0` | X address, line bit 0. | traced |
| P1.39 | `ADDR_X_L1` | X address, line bit 1. | traced |
| P1.41 | `ADDR_X_L2` | X address, line bit 2. | traced |
| P1.49 | `ADDR_X_G0` | X address, group bit 0. | traced |
| P1.47 | `ADDR_X_G1` | X address, group bit 1. | traced |
| P1.51 | `ADDR_Y_L0` | Y address, line bit 0. | traced |
| P1.57 | `ADDR_Y_L1` | Y address, line bit 1. | traced |
| P1.35 | `ADDR_Y_L2` | Y address, line bit 2. | traced |
| P1.61 | `ADDR_Y_G0` | Y address, group bit 0. | traced |
| P1.59 | `ADDR_Y_G1` | Y address, group bit 1. | traced |

### Data in

Each contact goes to one bit of the data register. The bits are numbered like the wires on the silkscreen; how the control numbered them is not known.

| Contact | Name | What it does | Source |
|---|---|---|---|
| P1.77 | `DIN0` | Bit 0 of the word to be written. | traced |
| P1.81 | `DIN1` | Bit 1 of the word to be written. | traced |
| P1.65 | `DIN2` | Bit 2 of the word to be written. | traced |
| P1.63 | `DIN3` | Bit 3 of the word to be written. | traced |
| P1.43 | `DIN4` | Bit 4 of the word to be written. | traced |
| P1.45 | `DIN5` | Bit 5 of the word to be written. | traced |
| P1.25 | `DIN6` | Bit 6 of the word to be written. | traced |
| P1.27 | `DIN7` | Bit 7 of the word to be written. | traced |
| P1.8 | `DIN8` | Bit 8 of the word to be written. | traced |
| P1.7 | `DIN9` | Bit 9 of the word to be written. | traced |

### Data out

Open collector outputs without a pull-up on the module, switched on by `MODULE_SEL`. Low is a 0; for a 1 the output lets go. The pull-ups have to be outside the module, perhaps on the carrier (*assumed*).

| Contact | Name | What it does | Source |
|---|---|---|---|
| P1.79 | `DOUT0` | Bit 0 of the data register. | traced |
| P1.78 | `DOUT1` | Bit 1 of the data register. | traced |
| P1.56 | `DOUT2` | Bit 2 of the data register. | traced |
| P1.55 | `DOUT3` | Bit 3 of the data register. | traced |
| P1.54 | `DOUT4` | Bit 4 of the data register. | traced |
| P1.53 | `DOUT5` | Bit 5 of the data register. | traced |
| P1.15 | `DOUT6` | Bit 6 of the data register. | traced |
| P1.17 | `DOUT7` | Bit 7 of the data register. | traced |
| P1.10 | `DOUT8` | Bit 8 of the data register. | traced |
| P1.9 | `DOUT9` | Bit 9 of the data register. | traced |

### Control

| Contact | Name | What it does | Source |
|---|---|---|---|
| P1.69 | `CYCLE_START` | The rising edge starts a cycle. | traced, job assumed |
| P1.3 | `MODULE_SEL` | High selects the module: cycles can start and the data outputs are on. | traced, job assumed |
| P1.11 | `READ_EN_N` | Low: the cycle has a read half. | traced, job assumed |
| P1.5 | `WRITE_EN_N` | Low: the cycle has a write half. | traced, job assumed |
| P1.21 | `SEQ_A` | High together with `SEQ_B`: the write half follows the read half. | traced, job assumed |
| P1.23 | `SEQ_B` | See `SEQ_A`. | traced, job assumed |
| P1.64 | `DATA_FROM_EDGE` | High: the register takes the word from the card edge. Low: it takes the word read from the cores. | traced, job assumed |

### Status

| Contact | Name | What it does | Source |
|---|---|---|---|
| P1.67 | `CYCLE_BUSY_N` | Low while a cycle runs. | traced, job assumed |
| P1.66 | `DATA_VALID_N` | Short low pulse when reading, perhaps "data valid". | traced, job assumed |
| P1.31 | `INHIBIT_EN_N` | Low while the inhibit drivers may switch on. | traced, job assumed |

### Unused

| Contacts | Name | What it does | Source |
|---|---|---|---|
| P1.19 | `SPARE_A8` | Goes to the driver board and ends there. | traced |
| P1.29 | `SPARE_A11` | Goes to the driver board and ends there. | traced |
| P1.83, 84 | `SPARE_A28` | Goes to the driver board and ends there. | traced |
| P1.6, 12, 13, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 37, 38, 40, 42, 44, 46, 48, 50, 52, 58, 60, 62, 68, 70, 71, 72, 73, 74, 75, 76, 80, 82, 93 | none | No copper on the core board. | traced |

The 73 contacts between the two boards are in the [connector summary](driver_board_circuit.md#connector-summary) and, with all names, in the [list of signal names](data/README.md#signal-names).

Next: the [core board](core_board.md).
