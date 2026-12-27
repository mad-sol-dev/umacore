<!-- UMACORE-RULES: start. Apply to every session, in every chat, for every model. -->

# Rules for every session on this project

1. **Every statement in the docs says where it comes from:** *measured* (by the
   maintainer, on the board), *traced* (from the KiCad project), *read* (seen by the
   maintainer on the part, the board or a photo, for example a marking), *calculated* (simulated from the
   netlist or worked out from part and data sheet values, not checked on the
   board; name any *assumed* value it depends on), *assumed* (Claude's reading,
   not confirmed). A session never writes *measured* or *read* on its own; only
   the maintainer measures and reads. Inside a table, the marker goes on the
   row, not on the table.
2. **One fact, every place.** When a part type, value, net name or reading
   changes, it is changed everywhere it appears, in one commit: board,
   schematic, `docs/*.md`, `docs/driver_board_model.html`,
   `docs/net_highlight/signal_pins.json`, the checks in `tools/`, and the
   README status. Find the places with `grep -rn` first. A value that is
   decided in one file and open in another is the most common fault here
   (example: IC33 as 7411 vs. "series open").
3. **Explore with anything, claim only with something versioned.** Throwaway
   scripts are fine for finding things. A statement marked *traced* or a
   check that "passes" must come from a script in `tools/` (or the KiCad
   project itself), not from `_local/`, which is not in the repository.
4. **The repository is English.** Docs, commit messages, comments, script
   output, new files. The conversation with the maintainer stays German.
5. **This file is an operating manual, not a status report.** The state lives
   in the README (Status) and the open-points sections of the docs. Do not
   copy it here; a second status goes stale.
6. **Session end:** re-run what the change touches (see Checks below), then
   commit. Uncommitted work is lost work.
7. **Hardware safety.** The supply voltages of the backplane are unknown. Do
   not suggest powering any part of the module without known rails, a
   current-limited supply and a stated limit. Measurements on the board are
   the maintainer's; suggest them, never report them as done.

<!-- UMACORE-RULES: end -->

# CLAUDE.md

## Project

Reverse engineering of a Fabri-Tek "UMACORE" magnetic core memory module
(FTI PN 999-3925-00, 1973) from a Vickers UMAC NC control. Two boards: the
driver board and the core board, both traced in KiCad. Aim: bring it back to
life, later use it as a non-volatile frame buffer, built with
period-appropriate logic. Reading out the old content is secondary. Not an aim: a modern
microcontroller replacement.

The repository is first the maintainer's working record and second a public
presentation (GitHub Pages). When the two pull apart, the working record wins.

## Who does what

The maintainer brings photos, scans, caliper and multimeter measurements, part
markings, and traces with continuity checks. Claude writes tools, docs,
timing analysis and the models, and names nets. `docs/how_this_came_about.md`
records this; extend it when a session adds a new kind of contribution. The README
keeps only a short summary, the other pages one line with a link.

Ask for a measurement only when it decides something, and batch the asks:
every probe on the core plane risks its thin enamelled wires and the oxidised
pads. First check whether a reading already taken, a photo or a scan answers
it. Readings in the maintainer's sheets are raw (not corrected for the test
leads); comparisons work best wire end to wire end, with no contact in the path.

Commit messages end with one line on who did what, then the co-author line:

```text
The maintainer's idea; Claude wrote the line.

Co-Authored-By: Claude <noreply@anthropic.com>
```

## KiCad

- `kicad/driver_board/driver_board.kicad_pcb` is the primary record: the traced copper.
  The schematic `kicad/driver_board/driver_board.kicad_sch` is hand-edited by the
  maintainer and is the reference for netlist checks.
- `kicad/core_board/core_board.kicad_sch` was generated from the copper once and
  is hand-edited since: never regenerate it, add connections one by one. A wire
  needs copper on the board; assumed links are dashed orange graphics.
- Scripts read the file on disk, not the open editor. Save in KiCad first.
  Close the schematic editor before a script writes a schematic.
- `*.lck` files mean KiCad has the project open.
- Lines the maintainer draws in KiCad to show Claude something are graphics,
  not tracks: no nets, invisible to `board_nets.py`, no basis for *traced*.
  Check the saved file for real tracks before claiming anything from it.
- Own symbols, footprints and 3D models, shared by both boards:
  `kicad/driver_board/umacore.kicad_sym`, `kicad/driver_board/umacore.pretty/`,
  `kicad/driver_board/umacore.3dshapes/`. The symbol library is written by
  `tools/make_symbols.py`; change the script, never the library by hand.
  Generated 3D models: `tools/fix_tht_models.py` (through-hole parts),
  `tools/make_common_anode_models.py` (common-anode diode arrays from the
  common-cathode ones).
- The Konnect MCP server (KiCad) and the LTspice MCP server may be available
  as deferred tools: load the schema with ToolSearch before the first call.
  Test with a cheap call before saying a server is unreachable.

## Checks

Run what the change touches:

| Changed | Run |
|---|---|
| board copper or net names | `python3 tools/board_nets.py kicad/driver_board/driver_board.kicad_pcb` (copper vs. stored nets; works on `kicad/core_board/core_board.kicad_pcb` too) |
| core board copper | `python3 tools/check_core_board.py kicad/core_board/core_board.kicad_pcb` (copper against the assumed structure of the ten bits; must show 0 conflicts, "open" is a place to look at) |
| core board copper or schematic | `kicad-cli sch export netlist --format kicadsexpr -o /tmp/core.net kicad/core_board/core_board.kicad_sch` then `python3 tools/check_core_schematic.py /tmp/core.net kicad/core_board/core_board.kicad_pcb` (pin by pin, and the part types; after new tracks the "COPPER ONLY" lines are what to add to the schematic) |
| net names at the contacts, either schematic; `docs/data/signal_names.csv` | export both netlists with `kicad-cli` as in the rows for the schematics, then `python3 tools/check_signal_names.py --core /tmp/core.net --driver /tmp/sch.net` (contacts against the list of names; one board alone: give only its option) |
| either board, anything visible; `docs/data/signal_names.csv`; `docs/module_nets.html` | `python3 tools/net_highlight.py` (both boards, regenerates `docs/net_highlight/`; with `--stills` also the pictures in the docs), then open the page once |
| front tracks of the driver board moved | `python3 tools/align_photo.py` (puts the photo of the driver board under them, `docs/net_highlight/driver_board_parts.jpg`) |
| schematic or the diagram of the model | `kicad-cli sch export netlist --format kicadsexpr -o /tmp/sch.net kicad/driver_board/driver_board.kicad_sch` then `python3 tools/check_model_nets.py /tmp/sch.net` |
| copper, values or net names of either board; `docs/sim_probe.html` | `python3 tools/sim_netlist.py --inline docs/sim_probe.html` (rewrites both netlists in the page), `node tools/share_engine.js` (copies netlists and simulator into the model), then `node tools/check_sim_probe.js` (simulation against sums by hand, times of the model against the simulation; expected values change with the timing parts R22–R30, C21–C24, on the core board R12, R13, C3, the delays in `LIB` and the assumed core plane `PROBE.plane`) |
| `docs/driver_board_model.html`, `docs/net_highlight/signal_pins.json` | `node tools/check_sim_probe.js`, then open the page once |
| timing assumptions | `tools/timing_sketch_ic36.py`, `tools/timing_sketch_cycle.py` (figures in `docs/`) |
| own symbols | `python3 tools/make_symbols.py kicad/driver_board/umacore.kicad_sym`, then the schematic check above |
| either schematic; `LIB` or `VALUE_MODEL` in `docs/sim_probe.html` | `node tools/module_equations.js` (writes `docs/module_equations.md`, never edit that page by hand; read the diff, it shows what the change does to the logic; new findings go into `docs/netlist_simulation.md`) |
| either schematic, anything visible | `python3 tools/schematic_svg.py` (writes the pictures `docs/schematics/*.svg`; finds a block by its heading, list `BLOCKS` in the script; moving or resizing anything on the sheet can make KiCad write the elements in another order, so a huge diff is normal: leave pictures without a visible change out of the commit) |
| core plane model | `python3 tools/core_plane_figure.py docs` (figures `docs/core_plane_*.svg`) |
| common-cathode diode array models | `uv run --no-project --python 3.12 --with cadquery python tools/make_common_anode_models.py` (`--offline` works from the uv cache) |

The hook `.githooks/pre-commit` runs `sim_netlist.py`, `share_engine.js`,
`check_sim_probe.js` and `module_equations.js` on the staged files and adds what it refreshed (once per
clone: `git config core.hooksPath .githooks`). Commit with `git add` and
`git commit`, without naming paths. The other checks are still run by hand.

The hook does not touch the simulated times quoted in the docs. When the
expected values in `check_sim_probe.js` change, correct those times in the same
commit: `netlist_simulation.md`, `core_board.md` (control logic), `driver_board_findings.md`,
`driver_board_timing.md`, `driver_board_model.html` (block texts and open points)
and the README. `grep -rn` for the old value finds them.

Each IC is described once, in `LIB` in `docs/sim_probe.html`: no second part
library and no second simulator. The copy in `docs/driver_board_model.html` is
written by `tools/share_engine.js`: never edit it there.

`/umacare` (`.claude/skills/umacare/`) is the caretaker: it looks for statements
that newer commits have overtaken, repairs the clear ones in its own commit and
lists the rest. Only the maintainer starts it; the hook `.githooks/post-commit`
says when it is due, pass that on. Project knowledge belongs in this
file, not in the skill.

A check that prints nothing or "all OK" proves only as much as its claims
cover. When adding a claim to `check_model_nets.py` or `check_sim_probe.js`,
make it fail once on purpose to see that it can.

## Docs and site

- Pages: `docs/README.md` is the index, then `module.md` (overview of both
  boards, table of the card edge: change it by hand together with
  `docs/data/signal_names.csv`), `driver_board.md`,
  `driver_board_circuit.md` (traced circuit, open points),
  `driver_board_findings.md` (entry page: one cycle, open points),
  `driver_board_timing.md` (timing in detail, TR1 measurements),
  `driver_board_model.html` (interactive cycle model of both boards; the name is older
  than its content), `netlist_simulation.md` and `sim_probe.html` (one cycle of both
  boards, simulated from the netlists, the cores as an assumed model), `module_equations.md` (generated check record: equations of the
  joined boards; linked only from `netlist_simulation.md`), `module_nets.html` (nets on the
  copper, both boards; `driver_board_nets.html` only forwards to it),
  `core_board.md` (entry page: how it works, parts), `core_plane.md` (core
  plane wiring, measurements, diode matrices, model of the plane),
  `parts_availability.md`, `parts_sourcing.md`,
  `how_this_came_about.md` (who did what).
- Images in the docs are cropped, downscaled copies (about 1600 px, JPEG):
  photos in `photos/<topic>/` (core plane: `photos/core_plane/`), scan
  excerpts in `scans/` (exception: the solder side of the driver board, 4800 px).
  Raw phone photos and full-size scans are not linked
  from the docs.
- Where a number in the model or the findings depends on an unknown part
  value (C21, C23, C24, C3 of the core board) or on the assumed core plane, say so.
- Built by GitHub Pages with Jekyll from `main`. Mermaid via
  `_includes/head-custom.html`. Local preview of `docs/`:
  `python3 -m http.server 8765 --bind 127.0.0.1 --directory docs`
  (also in `.claude/launch.json`).

## Local only

`_local/` and `_to_delete/` are gitignored: reference PDFs (linked from the
README instead), raw video, commit message drafts, one-off update scripts,
the schematic generator in `_local/schematic_tools/`. Nothing in the
repository may depend on them. If something there becomes part of the
workflow, move it to `tools/` first.

Board snapshots `kicad/*.zip` are local too. Prefer a git tag for a state
worth returning to.

Also gitignored, the maintainer's raw material: raw photos (`photos/core/`,
`photos/*.zip`, `photos/signal-*`), full-size core board scans, GIMP files in `pcbscan/`, and
the measurement sheets `docs/*.ods` (German). What the sheets hold goes into
`docs/data/*.csv` in English, empty cell = not measured; update the CSV when
the maintainer reports new readings. The maintainer's in-progress KiCad edits
stay out of commits until the maintainer says so. A file the maintainer made
for the task at hand (e.g. a new footprint) goes into the task's commit, and
the commit message says whose it is.
