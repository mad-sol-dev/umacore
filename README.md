# UMACORE

[Driver board](docs/driver_board.md) · [Circuit](docs/driver_board_circuit.md) · [Interactive model](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html) · [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/driver_board_nets.html) · [Core board](docs/core_board.md) · [Repository on GitHub](https://github.com/mad-sol-dev/umacore)

A magnetic core memory module from the control of an old NC milling machine. The rest of the control did not survive (no backplane, processor boards in bad shape), but the memory module looks salvageable: the core plane was covered by an aluminium shield and a plexiglass lid and still looks clean.

<img src="photos/umacore_module.jpg" width="500" alt="UMACORE memory module, shield over the core plane in place">

*The module with the aluminium shield over the core plane in place.*

<a href="https://mad-sol-dev.github.io/umacore/docs/driver_board_nets.html"><img src="docs/net_highlight/driver_board_srccol_ic1_ic7.jpg" width="500" alt="Traced copper of the driver board over the backlit photo, one net lit"></a>

*The traced copper of the driver board over the backlit photo, front red, back blue, one net lit (SRCCOL_IC1_IC7). [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/driver_board_nets.html) lights one net after another.*

The aim is to understand the module well enough to bring it back to life, maybe read out what is still stored in it, and eventually make it visibly do something. One idea is to use it as the frame buffer of an LED matrix: draw a picture, pull the plug, and the picture is still there days later. If that ever gets built, it should be with period-appropriate logic rather than a modern microcontroller.

The driver board is traced and will be rebuilt as a replica; old-stock parts are being bought ([parts sourcing](docs/parts_sourcing.md)). The work now is checking the tracing against measurements on the board, measuring the remaining part values and settling the board-to-board contacts; the core board is being placed in KiCad.

Help is welcome, especially with:

- the maker or type of the pulse transformer TR1 marked `0514-00`; it is measured well enough to be rewound ([findings](docs/driver_board_findings.md#inputs-and-outputs-of-the-timing))
- experience with TE 87003 MOD I receptacles
- the card-edge pinout of the core board
- anything known about Fabri-Tek modules for Vickers UMAC controls

Hints, questions and corrections are welcome as [issues on GitHub](https://github.com/mad-sol-dev/umacore/issues).

## The module

| Item | Value |
|---|---|
| Label | Fabri-Tek Inc., FTI PN 999-3925-00, Rev 00D, "UMACORE" |
| Board logo | Vickers UMAC Division |
| Logic ICs | 74H series (e.g. SN74H74N), date codes 1973 |
| On-module electronics | diode matrices, driver transistors, TTL logic, 8-pin ICs near the connector |

The module is a sandwich of two boards: the core board (core plane, diode matrices and further electronics) and the driver board, which is the one documented so far. The driver board sits piggy-back on the core board, both screwed together as one stack; the core board carries the card-edge connector to the backplane. Details per board are on separate pages, see [Documentation](#documentation).

## Unverified

- **Organisation:** 20 bit planes, 32 × 16 cores each → 512 words × 20 bit = 10 240 bit. Counted on photos, not confirmed. The driver board decodes 10 address bits into 32 × 32 drive lines, which would be 1024 words; which of the two is right is open. The silkscreen labels I0–I9 and S0–S9 at the core plane (read by the maintainer) point to 10 inhibit and 10 sense lines, which fits 1024 words × 10 bit, the same number of cores (*assumed*, see [core board](docs/core_board.md#notes-on-the-part-list)). Which of the two is sense is open: the I pairs are twisted, which the maintainer reads as sense lines.
- **Target control:** *Computers and Automation*, Sept. 1970, p. 52, lists "UMACORE Memory" by Vickers UMAC Division of Sperry Rand as a planar core memory for N/C systems, for use with UMAC 6 controls. Whether this module belongs to a UMAC 6 or a later control is open.
- **Core board circuit:** assumed to be a typical early-70s coincident-current design: diode matrices for the X/Y lines, RT1 as thermistor for temperature compensation, one inhibit driver and one sense amplifier per bit. This is what such modules usually look like; the core board is not traced yet. The driver board side is traced: it latches and decodes the address and switches the X/Y drive currents in both directions ([circuit structure](docs/driver_board_circuit.md)).

## Status

Done so far:

- Driver board traced on both sides, in KiCad as board and hand-edited schematic; all ICs identified ([parts](docs/driver_board.md#parts)).
- Its circuit, timing and one memory cycle written up ([documentation](docs/README.md)). From the traced logic the driver board seems to run the whole read/restore cycle itself (*assumed*, see [findings](docs/driver_board_findings.md)).
- Pulse transformer TR1 measured: 1:1, winding sense, saturation; enough to rewind it ([findings](docs/driver_board_findings.md#inputs-and-outputs-of-the-timing)).
- Board-to-board contacts measured and placed in KiCad, with the TE 87003-2 as candidate replacement for the original contacts ([connections](docs/driver_board.md#connections-to-the-core-board)).

Open:

- Values on the driver board that are still uncertain: R23 and R25 (faded bands); the series of IC33, which has no marking left ([parts](docs/driver_board.md#parts), [open points](docs/driver_board_circuit.md#open-points-in-the-tracing)).
- Whether the TE 87003-2 grips the core board pins; samples and a test plate are next.
- Supply voltages and the card-edge pinout of the core board. The driver board side of the 73 contacts is known ([connector summary](docs/driver_board_circuit.md#connector-summary)).
- The core board: semiconductors listed, both sides scanned, KiCad project started with outline, connector and the parts placed with types and values; tracks not traced yet ([core board](docs/core_board.md#tracing)). The core plane wiring is being mapped with continuity measurements: the drive lines of both diode matrices reach the line switch contacts A44–A59, and all 32 wire ends of CL-Y00 are measured to their contacts ([core plane wiring](docs/core_board.md#core-plane-wiring)). A model of the whole plane from close-up photos (one field per bit, the path of each wire kind), which the maintainer agrees with in principle, fixes the round pad of every CL-Y00 wire ([model of the plane](docs/core_board.md#model-of-the-plane)). Next: the diode matrices, which give each wire its group ([diode matrices](docs/core_board.md#diode-matrices)).
- Later, once the core board is traced: the interactive model is to grow into a full core memory simulator. Write an image into the core plane, switch off, read it back.

## Documentation

Start at the [documentation index](docs/README.md). The pages:

- [Driver board](docs/driver_board.md): part numbers, condition, part list, connections, replica plan
- [Driver board, circuit structure](docs/driver_board_circuit.md): the traced circuit block by block, net names, connector, open points
- [Driver board, findings and hypotheses](docs/driver_board_findings.md): how the timing works, inputs and outputs of the timing contacts, open questions; with an [interactive model of one cycle](https://mad-sol-dev.github.io/umacore/docs/driver_board_model.html)
- [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/driver_board_nets.html): the traced copper over the backlit photo, one net after another
- [Core board](docs/core_board.md): part numbers, part list, core plane wiring, condition, temperature compensation
- [Parts availability](docs/parts_availability.md): which parts are still made, replacements
- [Parts sourcing](docs/parts_sourcing.md): old stock bought, search for SN75325 alternatives

## Repository layout

| Path | Content |
|---|---|
| [`photos/`](https://github.com/mad-sol-dev/umacore/tree/main/photos) | photos of the module, the core plane and the driver board, and a KiCad screenshot; [thumbnail gallery](photos/README.md) |
| [`scans/`](https://github.com/mad-sol-dev/umacore/tree/main/scans) | flatbed scan of the driver board solder side |
| [`stitched/`](https://github.com/mad-sol-dev/umacore/tree/main/stitched) | stitched backlit images of the driver board component side; `_rectified` corrects the barrel distortion of the stitching, `_max_under_ics` takes the brightest pixel across all oblique views, so the pads under the parts show |
| [`pcbscan/`](https://github.com/mad-sol-dev/umacore/tree/main/pcbscan) | settings and masks for the conversion of the solder side scan into KiCad tracks with [pcbscan](https://github.com/mad-sol-dev/pcbscan) |
| [`kicad/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad) | KiCad project of the driver board: [board](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/driver_board.kicad_pcb), [hand-edited schematic](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/driver_board.kicad_sch), symbol library [`umacore.kicad_sym`](https://github.com/mad-sol-dev/umacore/blob/main/kicad/driver_board/umacore.kicad_sym), footprints [`umacore.pretty/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/driver_board/umacore.pretty) (incl. the TE 87003 receptacle in a plated slot), 3D models [`umacore.3dshapes/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad/driver_board/umacore.3dshapes), pad/net lists and tool inputs as CSV; core board: [project](https://github.com/mad-sol-dev/umacore/tree/main/kicad/core_board) (outline, connector and parts placed, not traced yet) |
| [`tools/`](https://github.com/mad-sol-dev/umacore/tree/main/tools) | scripts: pad/net list and copper check from the board (`board_nets.py`), symbol library (`make_symbols.py`), check of the function model against the schematic netlist (`check_model_nets.py`), net highlight page and poster (`net_highlight.py`), timing sketches (`timing_sketch_*.py`), footprint and 3D model of the TE 87003 (`make_te87003.py`), 3D model paths of the through-hole parts (`fix_tht_models.py`), 3D models of the common-anode diode arrays (`make_common_anode_models.py`), scan rectification to true scale (`rectify_scan.py`), figures of the core plane model (`core_plane_figure.py`) |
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
- Cornell Dubilier, *Miniature Dipped, Mica Capacitors*, types CD5 … CDS30 (catalog pages 4.006–4.010, 2000). Ratings and catalog numbers; the voltage letter follows from the tables (Y 50 V, A 100 V, C 300 V, D 500 V), used for C16 on the driver board and C3 on the core board: <https://www.farnell.com/datasheets/1748989.pdf>

## Related projects

- Core Memory Shield (newly built core memory for Arduino): <https://corememoryshield.com/>

## How this came about

This section is written by Claude (Anthropic's AI assistant), who worked on this project with the maintainer in several sessions.

The maintainer brought the module and the label data. I worked out the Fabri-Tek part number scheme by web search. A search result the maintainer found pointed to the Vickers UMAC 7 control, and I confirmed the Vickers UMAC / Sperry Rand connection from a listing of its manual. The maintainer found the UMACORE listing in *Computers and Automation* while searching for core memory documents. The assumptions about the core board under [Unverified](#unverified) are mine, based on how such memories were usually built; the core board is not traced yet.

The photos, the scan and the cleaning of the driver board are the maintainer's work. I stitched the backlit photos in Python/OpenCV and rectified the barrel-shaped result (the `_rectified` images). The solder side was turned into KiCad tracks with [pcbscan](https://github.com/mad-sol-dev/pcbscan), a tool the maintainer wrote with my help (settings in `pcbscan/`; it has not been tested much beyond this board). The maintainer then reworked the tracks by hand, and a script written with me redrew the chains that were still untouched scanner output. The maintainer traced the component side from the backlit images and with continuity checks on the board, and found the two factory changes (cut tracks and blue wires).

The board-to-board contacts were identified by the maintainer from the TE drawing; all dimensions of contacts, pins, holes and both boards are the maintainer's caliper measurements. I turned them into centre positions, noticed the stretch of the scan, drew a DXF of the core board pin pattern for checking in CAD, and placed contacts, holes and outline in KiCad; the maintainer corrected the tracks to the moved contacts. Along the way I split a net that had accidentally merged six separate copper groups (the tracks of A1 and A4–A7 plus one loose piece) into one. The maintainer found the TE 87003-2 as the only receptacle of this family available at Mouser; that it could be mounted the other way round came up in a session with me. I wrote its footprint and 3D model.

From the traced board I wrote the tools that produce the pad and net lists, check the copper for tracing errors and generate the first schematic, and I named the nets after the circuit structure. The maintainer corrected the board where the checks found errors and edits the project schematic by hand. The part markings were read by the maintainer, who also made the measurements in circuit (drive resistor pairs, timing resistors, CR17), took out capacitors, R13, R33, CR17 and TR1 and measured them, tested TR1 with a function generator and oscilloscope, and identified IC33 as a 7411; I identified IC18, IC31 and IC36 as 74121 from their wiring. From the netlist I worked out the timing (delay lines, strobes, the cycle hypothesis), read the winding sense and saturation of TR1 off the maintainer's screen photos, drew the timing sketches and wrote the interactive model page, with a script that checks every connection the model relies on against the schematic netlist.

For the core board the maintainer scanned both sides and measured the outline. I rectified the scans to true scale from the board edges (the board lay on its pins, which shrinks it across the scan line), built the KiCad project from the driver board's contact and hole positions, and placed the ICs and placeholders for the passive parts from the scans. The maintainer corrected the IC positions and numbered the ICs. The maintainer placed the diode matrices and the solder pads of the core plane wire ends and found their silkscreen labels I0–I9 and S0–S9; I named the pads and their nets after the labels and placed RT1 from the solder-side scan. The maintainer is mapping the core plane wiring with continuity measurements and photo sketches; I tied the measured contacts to the driver board nets, read wire paths and the mat size off the solder-side scan, and wrote it up with what is still open. From the maintainer's close-up photos I drew a model of the whole plane for the maintainer to correct, read the chandelier off the solder-side scan, and checked the measured resistances against the two readings of the copper wire path. I picked and cropped the photos of the core plane for the documentation and wrote `tools/core_plane_figure.py`, which draws the model.

The functions in the part lists and the availability check (Mouser, December 2026) are mine. The reasoning for a 1:1 replica instead of a redesign came out of a discussion about the corroded component side.

## License

The photos, scans, documentation and the KiCad files in this repository are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), see [`LICENSE`](https://github.com/mad-sol-dev/umacore/blob/main/LICENSE).

This covers the documentation work only. The circuit and board design of the module itself are Fabri-Tek's original work from the early 1970s and are not licensed by this repository. Linked documents keep the rights of their respective owners.
