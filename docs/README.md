# Documentation

[← Overview](../README.md)

The module is a stack of two boards: the driver board, which is traced, and the core board, which is not yet. The pages below are written by Claude from the maintainer's photos, measurements and tracing; who did what is in [How this came about](../README.md#how-this-came-about).

## Where to start

- To see how the driver board works: open the [interactive model](driver_board_model.html) (download the file and open it in a browser) and play one cycle, then read [findings and hypotheses](driver_board_findings.md).
- To work on the hardware: [driver board](driver_board.md) for parts, contacts and the replica plan, then [circuit structure](driver_board_circuit.md) for the traced circuit and the open points.

## Pages

| Page | Content |
|---|---|
| [Driver board](driver_board.md) | photos, part numbers, condition, part list, board-to-board contacts, replica plan |
| [Driver board, circuit structure](driver_board_circuit.md) | the traced circuit block by block: address path, drive switches, timing, net names, connector, open points in the tracing, schematics |
| [Driver board, findings and hypotheses](driver_board_findings.md) | running notes on how the timing works: supply of the timing parts, delay lines, the factory wire at IC26/IC33, strobes, the cycle hypothesis, LTspice result, open questions |
| [Interactive model](driver_board_model.html) | one memory cycle animated: block diagram, timing traces, adjustable address, cycle type and pulse widths |
| [Core board](core_board.md) | part numbers, part list, condition, temperature compensation |
| [Parts availability](parts_availability.md) | which parts are still made, replacements |
| [Parts sourcing](parts_sourcing.md) | old stock bought, search for SN75325 alternatives |

Figures: `driver_board_timing_ic36.svg` and `driver_board_timing_cycle.svg`, made by `tools/timing_sketch_ic36.py` and `tools/timing_sketch_cycle.py`.

## Markers

The circuit pages say where each statement comes from:

- *measured*: by the maintainer, on the board
- *traced*: from the KiCad board
- *assumed*: Claude's reading, not confirmed
