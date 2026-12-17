# Documentation

[← Overview](../README.md)

The module is a stack of two boards: the driver board, which is traced, and the core board, which is not yet. The pages below are written by Claude from the maintainer's photos, measurements and tracing; who did what is in [How this came about](../README.md#how-this-came-about).

## Where to start

- To see how the driver board works: open the [interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html) (from github.com: download [driver_board_model.html](driver_board_model.html) and open it in a browser) and play one cycle, then read [findings and hypotheses](driver_board_findings.md).
- To work on the hardware: [driver board](driver_board.md) for parts, contacts and the replica plan, then [circuit structure](driver_board_circuit.md) for the traced circuit and the open points.

## Pages

| Page | Content |
|---|---|
| [Driver board](driver_board.md) | photos, part numbers, condition, part list, board-to-board contacts, replica plan |
| [Driver board, circuit structure](driver_board_circuit.md) | the traced circuit block by block: address path, drive switches, timing, net names, connector, open points in the tracing, schematics |
| [Driver board, findings and hypotheses](driver_board_findings.md) | running notes on how the timing works: supply of the timing parts, decoupling, delay lines, IC33 and the factory wire, strobes, the cycle hypothesis, inputs and outputs of the timing contacts, open questions |
| [Interactive model](driver_board_model.html) | one memory cycle animated: block diagram, timing traces; address, cycle type, input contacts, factory wire and pulse widths adjustable |
| [Core board](core_board.md) | part numbers, part list, condition, temperature compensation |
| [Parts availability](parts_availability.md) | which parts are still made, replacements |
| [Parts sourcing](parts_sourcing.md) | old stock bought, search for SN75325 alternatives |

Figures: `driver_board_timing_ic36.svg` and `driver_board_timing_cycle.svg`, made by `tools/timing_sketch_ic36.py` and `tools/timing_sketch_cycle.py`.

## Markers

The circuit pages say where each statement comes from:

- *measured*: by the maintainer, on the board
- *traced*: from the KiCad project (board and schematic)
- *read*: marking read off the part by the maintainer
- *assumed*: Claude's reading, not confirmed
