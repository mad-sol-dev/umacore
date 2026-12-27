# UMACORE

[The whole module](docs/module.md) · [Core board](docs/core_board.md) · [Driver board](docs/driver_board.md) · [Interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html) · [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html) · [Repository on GitHub](https://github.com/mad-sol-dev/umacore)

A magnetic core memory module from the control of an old NC milling machine. The rest of the control did not survive (no backplane, processor boards in bad shape), but the memory module looks salvageable: the core plane was covered by an aluminium shield and a plexiglass lid and still looks clean.

<img src="photos/umacore_module.jpg" width="500" alt="UMACORE memory module, shield over the core plane in place">

*The module with the aluminium shield over the core plane in place.*

<a href="https://mad-sol-dev.github.io/umacore/docs/module_nets.html?net=X_LINE3"><img src="docs/net_highlight/both_boards_x_line3.jpg" width="800" alt="Core board and driver board side by side with the traced copper over their pictures, one wire lit on both"></a>

*Both boards, opened like a book: left the core board with the core plane, right the driver board. Lit is one line from the driver board across contact A48 to the core plane (`X_LINE3`). [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html) lights one net after another.*

The aim is to understand the module well enough to bring it back to life and eventually make it visibly do something. What is still stored in it is probably just a few numbers from a machine tool, so reading that out is secondary. One idea is to use it as the frame buffer of an LED matrix: draw a picture, pull the plug, and the picture is still there days later. If that ever gets built, it should be with period-appropriate logic rather than a modern microcontroller.

The driver board is traced and will be rebuilt as a replica; old-stock parts are being bought ([parts sourcing](docs/parts_sourcing.md)). The work now is checking the tracing against measurements on the board, measuring the remaining part values and settling the board-to-board contacts; the core board is traced in KiCad as well, with no missing connection known.

Help is welcome, especially with:

- the maker or type of the pulse transformer TR1, marked `0514-00`: 4 pins on a 6.35 mm grid, 1:1, about 1.2 mH per winding; it is measured well enough to be rewound ([timing in detail](docs/driver_board_timing.md#tr1-the-pulse-transformer))
- experience with TE 87003 MOD I receptacles
- the backplane side of the card edge: which voltages and signals the control put on it. The board side is traced: [what each contact does](docs/module.md#the-card-edge), as far as we understand it
- anything known about Fabri-Tek modules for Vickers UMAC controls

Hints, questions and corrections are welcome as [issues on GitHub](https://github.com/mad-sol-dev/umacore/issues).

## The module

| Item | Value |
|---|---|
| Label | Fabri-Tek Inc., FTI PN 999-3925-00, Rev 00D, "UMACORE" |
| Board logo | Vickers UMAC Division |
| Logic ICs | 74H series (e.g. SN74H74N), date codes 1973 |
| On-module electronics | diode matrices, driver transistors, TTL logic, 8-pin ICs near the connector |

The module is a sandwich of two boards: the core board (core plane, diode matrices and further electronics) and the driver board. The driver board sits piggy-back on the core board, both screwed together as one stack; the core board carries the card-edge connector to the backplane. Details per board are on separate pages, see [Documentation](#documentation).

## Unverified

- **Organisation:** 1024 words × 10 bit = 10 240 bit (*assumed*). The driver board decodes 10 address bits into 32 × 32 drive lines (*traced*), the silkscreen names ten I and ten S lines (*read*), and the core plane looks like 10 fields of 32 × 32 cores (*assumed*, from photos). An earlier count of 20 fields of 32 × 16 is the same number of cores, two fields per bit. The S lines go to the sense amplifiers and the I lines to the SN75453 drivers (*traced*), so I should be inhibit (*assumed*, see [core plane](docs/core_plane.md#wire-ends-and-pad-names)).
- **Target control:** *Computers and Automation*, Sept. 1970, p. 52, lists "UMACORE Memory" by Vickers UMAC Division of Sperry Rand as a planar core memory for N/C systems, for use with UMAC 6 controls. Whether this module belongs to a UMAC 6 or a later control is open.
- **Core board circuit:** assumed to be a typical early-70s coincident-current design: diode matrices for the X/Y lines, RT1 as thermistor for temperature compensation, one inhibit driver and one sense amplifier per bit. This is what such modules usually look like; the connections of the [core board](docs/core_board.md) are traced by now, what the circuits are for is mostly a reading. The driver board side is traced: it latches and decodes the address and switches the X/Y drive currents in both directions ([circuit structure](docs/driver_board_circuit.md)).

## Status

Done so far:

- Driver board traced on both sides, in KiCad as board and hand-edited schematic; all ICs identified ([parts](docs/driver_board.md#parts)).
- Its circuit, timing and one memory cycle written up ([documentation](docs/README.md)). From the traced logic the driver board seems to run the whole read/restore cycle itself (*assumed*, see [findings](docs/driver_board_findings.md)); a [simulation from the netlist](docs/netlist_simulation.md) with all its ICs does so in about 980 ns after one start edge.
- Pulse transformer TR1 measured: 1:1, winding sense, saturation; enough to rewind it ([timing in detail](docs/driver_board_timing.md#tr1-the-pulse-transformer)).
- Board-to-board contacts measured and placed in KiCad, with the TE 87003-2 as candidate replacement for the original contacts ([connections](docs/driver_board.md#connections-to-the-core-board)).

Open:

- Values on the driver board that are still uncertain: R25 (faded bands, only measured in circuit), C21, C23 and C24 (not measured, *assumed* 100 pF), C5 (marked 33 µF, measured 22.59 µF) and the TTL family of IC33: it works as a triple 3-input AND, but whether it is a 7411, 74H11 or 74LS11 is open ([parts](docs/driver_board.md#parts), [open points](docs/driver_board_circuit.md#open-points-in-the-tracing)).
- Whether the TE 87003-2 grips the core board pins; samples and a test plate are next.
- The supply voltages. The contacts of the card edge ([table](docs/module.md#the-card-edge)) and the 73 contacts between the boards ([connector summary](docs/driver_board_circuit.md#connector-summary)) are traced.
- The core board: parts are placed and the tracks are drawn in KiCad, including the [control logic](docs/core_board.md#control-logic) around IC1–IC5; what is left is under [open points](docs/core_board.md#open). The path of all ten bits is closed from the sense amplifiers through the register to the card edge. The regulator of the drive voltage is closed in copper and feeds VCC2 of the driver board. The wiring of the core plane is mostly understood from measurements and photos ([core plane](docs/core_plane.md)); the diode matrices are traced and every bar fits its contact ([bars and contacts](docs/core_plane.md#bars-and-contacts)).
- Later: the interactive model is to grow into a full core memory simulator. Write an image into the core plane, switch off, read it back.

## Documentation

**To read:**

- [The whole module](docs/module.md): both boards in one picture, what a read and a write cycle do, and a table of the card edge. Start here
- [Core board](docs/core_board.md): how the core plane works, what is on the board, its schematic
- [One cycle of the driver board](docs/driver_board_findings.md): what happens in one memory cycle, what else was found, open points
- [Interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html): the same cycle, step by step in the browser
- [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html): the traced copper of both boards over their pictures, one net after another

**To look up:**

- [Driver board](docs/driver_board.md): part numbers, condition, part list, connections, replica plan
- [Driver board, circuit structure](docs/driver_board_circuit.md): the traced circuit block by block, schematic, net names, connector
- [Driver board, timing in detail](docs/driver_board_timing.md): strobes, delay lines, factory changes, TR1 measurements, VCC_TIM
- [Simulation from the netlist](docs/netlist_simulation.md): one full cycle with data sheet delays, and how to drive the board
- [Core plane](docs/core_plane.md): wiring in detail, measurements, diode matrices
- [Parts availability](docs/parts_availability.md) and [parts sourcing](docs/parts_sourcing.md): what is still made, what was bought
- [Signal names](docs/data/README.md#signal-names) and measurement data
- [How this came about](docs/how_this_came_about.md): who did what, the maintainer and Claude

The [documentation index](docs/README.md) explains the markers (*measured*, *traced*, *assumed* …).

## Repository layout

| Path | Content |
|---|---|
| [`photos/`](https://github.com/mad-sol-dev/umacore/tree/main/photos) | photos of the module, the core plane and the two boards; [thumbnail gallery](photos/README.md) |
| [`scans/`](https://github.com/mad-sol-dev/umacore/tree/main/scans) | flatbed scans of the solder sides, driver board in full, core board as excerpts |
| [`stitched/`](https://github.com/mad-sol-dev/umacore/tree/main/stitched) | stitched backlit images of the driver board component side; `_rectified` corrects the barrel distortion of the stitching, `_max_under_ics` takes the brightest pixel across all oblique views, so the pads under the parts show |
| [`pcbscan/`](https://github.com/mad-sol-dev/umacore/tree/main/pcbscan) | settings and masks for the conversion of the solder side scans of both boards into KiCad tracks with [pcbscan](https://github.com/mad-sol-dev/pcbscan) |
| [`kicad/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad) | KiCad project of the driver board: [board](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/driver_board.kicad_pcb), [hand-edited schematic](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/driver_board.kicad_sch), symbol library [`umacore.kicad_sym`](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/umacore.kicad_sym), footprints [`umacore.pretty/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/driver_board/umacore.pretty) (incl. the TE 87003 receptacle in a plated slot), 3D models [`umacore.3dshapes/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/driver_board/umacore.3dshapes), pad and net lists and net names as CSV; core board: [project](https://github.com/mad-sol-dev/umacore/tree/main/kicad/core_board) (parts placed, tracks drawn, hand-edited schematic `core_board.kicad_sch`) |
| [`tools/`](https://github.com/mad-sol-dev/umacore/tree/main/tools) | scripts: pad/net list and copper check from the board (`board_nets.py`), symbol library (`make_symbols.py`), check of the function model against the schematic netlist (`check_model_nets.py`), core board schematic against its copper (`check_core_schematic.py`), netlist and check of the simulation page (`sim_netlist.py`, `check_sim_probe.js`), equations of the joined boards (`module_equations.js`), page with the nets on the copper and poster (`net_highlight.py`), its photo of the driver board (`align_photo.py`), timing sketches (`timing_sketch_*.py`), first footprint and draft 3D model of the TE 87003 (`make_te87003.py`; in use is the model corrected by the maintainer), 3D model paths of the through-hole parts (`fix_tht_models.py`), 3D models of the common-anode diode arrays (`make_common_anode_models.py`), scan rectification to true scale (`rectify_scan.py`), figures of the core plane model (`core_plane_figure.py`), pictures of the schematics (`schematic_svg.py`), check of the core board copper against the structure of its ten bits (`check_core_board.py`), check of the net names at the contacts against the list of signal names (`check_signal_names.py`) |
| [`docs/`](https://github.com/mad-sol-dev/umacore/tree/main/docs) | documentation, the interactive model, the nets page and the timing figures, see the [documentation index](docs/README.md) |
| [`_config.yml`](https://github.com/mad-sol-dev/umacore/blob/main/_config.yml), [`_includes/`](https://github.com/mad-sol-dev/umacore/tree/main/_includes) | GitHub Pages: site title, and an include that renders the mermaid diagrams |

## References

None of these documents are in the repository; they are linked instead.

- Computers and Automation, September 1970 (UMACORE listing on p. 52): <https://bitsavers.org/magazines/Computers_And_Automation/197009.pdf>
- Computers and Automation, January 1971 (annual index, entry "UMACORE Memory"): <https://bitsavers.org/magazines/Computers_And_Automation/197101.pdf>
- Fabri-Tek Model 8 Add-On Core Memory, Technical Manual 400-0226-00 (1973/74). A different Fabri-Tek product, but useful for driver, sense and timing principles: <https://bitsavers.org/pdf/fabritek/model_8/400-0226-00_Model_8_PDP-8_24kCore_197401.pdf>
- Texas Instruments, *Memory Drivers and Sense Amplifiers* (System 74, 1973): <https://corememoryshield.com/ti-core-mem-1973.pdf>
- Texas Instruments, *Memory Interface Data Book* (1977), includes the SN75325 datasheet: <https://bitsavers.org/components/ti/_dataBooks/1977_TI_Memory_Interface_Data_Book.pdf>
- Texas Instruments, *The TTL Data Book for Design Engineers*, 2nd ed. (1976); section 5 has the pin assignments of the 54/74 families, used to check the replacement types: <https://bitsavers.org/components/ti/_dataBooks/1976_TI_The_TTL_Data_Book_2ed/05.pdf>
- Cornell Dubilier, *Miniature Dipped, Mica Capacitors*, types CD5 … CDS30 (catalog pages 4.006–4.010, 2000). Ratings and catalog numbers; the voltage letter follows from the tables (Y 50 V, A 100 V, C 300 V, D 500 V), used for C16 on the driver board and C1 and C3 on the core board: <https://www.farnell.com/datasheets/1748989.pdf>

## Related projects

- Core Memory Shield (newly built core memory for Arduino): <https://corememoryshield.com/>

## How this came about

The maintainer does the hands-on work: photos, scans, measurements, tracing, the KiCad files, and the decisions. Claude (Anthropic's AI assistant) writes the scripts, the timing analysis, the interactive model and most of the text. What is not confirmed is marked *assumed*. The longer version, topic by topic: [How this came about](docs/how_this_came_about.md).

## License

The photos, scans, documentation and the KiCad files in this repository are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), see [`LICENSE`](https://github.com/mad-sol-dev/umacore/blob/main/LICENSE).

This covers the documentation work only. The circuit and board design of the module itself are Fabri-Tek's original work from the early 1970s and are not licensed by this repository. Linked documents keep the rights of their respective owners.
