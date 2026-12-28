# Documentation

[← Overview](../README.md)

The module is a stack of two boards: the driver board and the core board, both traced in KiCad. The pages are written by Claude with the maintainer, see [How this came about](how_this_came_about.md).

## To read

In this order, if you are new here:

| Page | Content |
|---|---|
| [The whole module](module.md) | both boards in one picture, what goes in and out, a read and a write cycle, table of the card edge |
| [Core board](core_board.md) | how the core plane works, what is on the board, schematic, parts, control logic, temperature compensation |
| [Driver board: one cycle and findings](driver_board_findings.md) | one memory cycle in five steps, what else was found, open points |
| [Interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) | the same cycle animated, driver board and core board together: a word is read, held and written back, or a new one written; address, words, cycle type, contacts and timing capacitors adjustable; one click shows [both boards beside it](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html?nets=1), with the active nets lit (from github.com: download [interactive_model.html](../simulation/interactive_model.html) and open it in a browser) |
| [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html) | each connection on pictures of both boards, one after another, with its name, job and pins (a "net" is everything joined by the same track) |

## To look up

| Page | Content |
|---|---|
| [Driver board](driver_board.md) | photos, part numbers, condition, part list, board-to-board contacts, replica plan |
| [Driver board, circuit structure](driver_board_circuit.md) | the traced circuit block by block: address path, drive switches, timing, net names, connector, open points in the tracing, schematic |
| [Driver board, timing in detail](driver_board_timing.md) | the reasoning and measurements behind the findings: strobes, inputs and outputs, delay lines, factory changes, TR1, VCC_TIM, decoupling |
| [Simulation](../simulation/README.md) | its own folder: one full cycle of both boards with data sheet delays, the cores as a simple model; how to drive the module; what the factory changes did |
| [Core plane](core_plane.md) | wiring in detail: model of the plane, wire paths, measurements, diode matrices |
| [First run](first_run.md) | draft: what has to be settled before the module is powered, and in which order to test it |
| [Parts availability](parts_availability.md) | which parts are still made, replacements |
| [Parts sourcing](parts_sourcing.md) | old stock bought, search for SN75325 alternatives |
| [Signal names and measurement data](data/README.md) | one list of names for both boards, raw readings of the core plane |
| [How this came about](how_this_came_about.md) | who did what, the maintainer and Claude |

## Markers

The pages say where a statement comes from:

- *measured*: by the maintainer, on the board
- *traced*: from the KiCad project (board and schematic)
- *read*: seen by the maintainer on the part, the board or a photo, for example a marking
- *calculated*: simulated from the netlists or worked out from part and data sheet values, not checked on the board
- *assumed*: an interpretation, not confirmed; Claude's unless it says otherwise

## For maintenance: scripts and figures

Checks, all in `tools/`; each script says at its top how it is run:

- `board_nets.py`: copper against the stored nets, both boards
- `check_core_board.py`, `check_core_schematic.py`: copper of the core board against the structure of its ten bits and against the schematic
- `check_signal_names.py`: both schematics against the list of signal names
- `check_silkscreen.py`: lettering of the driver board, size, distances and which part each label belongs to

`drive_current.py`, also in `tools/`, is a calculation, not a check: nominal values behind the readings on the core board, drive voltage, drive currents and sense threshold.

The simulation has its own scripts, see [checking it](../simulation/netlist_simulation.md#checking-it).

Schematics: `schematics/*.svg` are made by `tools/schematic_svg.py` from the two KiCad schematics; re-run it after a change to either.

Figures: `driver_board_timing_ic36.svg` and `driver_board_timing_cycle.svg`, made by `tools/timing_sketch_ic36.py` and `tools/timing_sketch_cycle.py`. `core_plane_model.svg` and `core_plane_details.svg`, made by `tools/core_plane_figure.py` (`python3 tools/core_plane_figure.py docs`).

Nets on the copper (`module_nets.html`, before `driver_board_nets.html`, which forwards): both boards seen from their component side, opened like a book. Which nets belong together is worked out from the contacts A1–A73. By default the tour shows long nets; it can be limited to those on both boards. The supply nets glow slowly and flow away from their contacts (GND back to them); pointer and tour light them like every other net. With the mouse over a board the tour pauses and the net under the pointer lights up; a click keeps it. One board alone, another background (light from behind, solder side), brightness, glow and flow can be chosen; the supply nets can also be shown as a steady highlight or just like the other nets. The contacts of the card edge P1 lie back to back, odd numbers on the solder side, even ones on the component side (*traced*); a strip above the edge shows the solder side once more, folded up, so that each contact can be pointed at. Buttons on the picture reset the view, fill the browser window or the whole screen.

Both pages side by side: “Play a memory cycle on the boards” on the nets page, or “Show both boards beside the model” in the [interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html), opens the boards next to the block diagram ([direct link](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html?nets=1)). The nets that are active at the time marker light up on both boards: green the read path, blue the write path, amber the control of the cycle, white the rest, red read and write current at once. Dashed lines in the same colours join the contacts through which an active net passes from one board to the other. On the core board these are the strobe, the ten bits from the sense wires to the data outputs, the inhibit currents, and the drive current as far as the wire ends of the core plane. The levels and times are *calculated* by the simulation, the core plane in it is *assumed*. The nets page also follows a model that runs in another tab or window of the same browser, for example on a second screen.

Net highlight: the files `net_highlight/*.js` and the pictures there are generated by `tools/net_highlight.py` from the two KiCad boards; re-run it after every change to a board (`python3 tools/net_highlight.py`, both boards). The backgrounds and their placement come from the reference images on the user layers of the boards, named in `BOARDS` at the top of the script: for another background, align it in KiCad and name its layer there. The photo of the driver board in normal light is the exception: `tools/align_photo.py` puts it under the tracks and writes `driver_board_parts.jpg`. The supply nets and where each is fed from are in `BOARDS` too (the direction of the flow is Claude's reading, *assumed*). What a signal is for comes from [`data/signal_names.csv`](data/README.md#signal-names). Which model signal is which pin is kept in one place, `net_highlight/signal_pins.json`, for both boards (Claude's reading of the model, *assumed*); which wire end belongs to which line comes from the [measurements of the core plane](core_plane.md), for every second X wire it is *assumed*. The strip of the card edge, `core_board_edge.jpg`, is cut from the solder side picture by the same script. With `--stills` the script renders the still images of the start page and the two board pages from the page itself (list `STILLS`, the picture of the start page is the maintainer's choice). The same script writes a poster of one board as SVG and PDF: `kicad/driver_board/driver_board.kicad_pcb --poster _local/driver_board_poster.svg --hires stitched/driver_board_backlit_rectified.jpg --pdf`.
