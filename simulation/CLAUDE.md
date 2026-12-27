# Simulation: rules for this folder

The rules in the main `CLAUDE.md` hold here too (source markers, one fact in every
place, English, hardware safety). This file adds what only concerns the simulation.
Commands are run from the repository root.

## What is here

- `README.md`: entry page. `netlist_simulation.md`: method, results, how to drive
  the module, limits.
- `sim_probe.html`: the simulation page; it holds the part library, the simulator
  and the netlists. `interactive_model.html`: the same run as a block diagram.
  Its button “Show both boards beside the model” (`?nets=1`) opens `docs/module_nets.html` in a
  frame; `netState()` sends it the active signals. A signal added to the model for that page needs
  its pin in `signal_pins.json`.
- `module_equations.md`: generated check record, equations of the joined boards;
  linked only from `README.md` and `netlist_simulation.md`.
- `tools/`: the scripts for all this.

From outside the folder the simulation needs only the KiCad files, `tools/board_nets.py`
(reads a board) and `docs/net_highlight/signal_pins.json` (which signal of the model is
which pin, shared with the nets page). Keep it that way, so that the folder can become
a project of its own later.

## Rules

- Each IC is described once, in `LIB` in `sim_probe.html`: no second part library and
  no second simulator. The copy in `interactive_model.html` is written by
  `share_engine.js`: never edit it there. Both pages work as single files.
- Never invent a delay. What the data sheet does not give is marked *assumed*.
- The core plane is an assumed model (`PROBE.plane`); say so wherever it shows.
- If the simulation contradicts the docs, correct the docs, do not bend the simulation.

## Checks

| Changed | Run |
|---|---|
| copper, values or net names of either board; `sim_probe.html` | `python3 simulation/tools/sim_netlist.py --inline simulation/sim_probe.html` (rewrites both netlists in the page), `node simulation/tools/share_engine.js` (copies netlists and simulator into the model), then `node simulation/tools/check_sim_probe.js` (simulation against sums by hand, times of the model against the simulation; expected values change with the timing parts R22–R30, C21–C24, on the core board R12, R13, C3, the delays in `LIB` and the assumed core plane `PROBE.plane`) |
| `interactive_model.html`, `docs/net_highlight/signal_pins.json` | `node simulation/tools/check_sim_probe.js`, then open the page once |
| schematic or the diagram of the model | `kicad-cli sch export netlist --format kicadsexpr -o /tmp/sch.net kicad/driver_board/driver_board.kicad_sch` then `python3 simulation/tools/check_model_nets.py /tmp/sch.net` |
| either schematic; `LIB` or `VALUE_MODEL` in `sim_probe.html` | `node simulation/tools/module_equations.js` (writes `module_equations.md`, never edit that page by hand; read the diff, it shows what the change does to the logic; new findings go into `netlist_simulation.md`) |

The hook `.githooks/pre-commit` runs `sim_netlist.py`, `share_engine.js`,
`check_sim_probe.js` and `module_equations.js` on the staged files and adds what it
refreshed. `check_model_nets.py` is still run by hand.

The hook does not touch the simulated times quoted in the docs. When the expected
values in `check_sim_probe.js` change, correct those times in the same commit:
`netlist_simulation.md` and `interactive_model.html` (block texts and open points) here,
`core_board.md` (control logic), `driver_board_findings.md` and `driver_board_timing.md`
in `docs/`, and the main README. `grep -rn` for the old value finds them.
