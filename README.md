# UMACORE

[The whole module](docs/module.md) · [Core board](docs/core_board.md) · [Driver board](docs/driver_board.md) · [Interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html) · [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html) · [Repository on GitHub](https://github.com/mad-sol-dev/umacore)

A magnetic core memory module from the control of an old NC (numerically controlled) machine tool, a milling machine or an automatic lathe. Core memory was the working memory of computers before memory chips: every bit is a tiny magnetic ring that keeps its state without power ([how it works](docs/core_board.md#how-the-core-plane-works)). Of the rest of the control the backplane is gone. Many of its other boards still exist, among them a "Letterprocessor", but probably few of them can be saved. The memory module looks salvageable: the core plane was covered by an aluminium shield and a plexiglass lid and still looks clean.

<img src="photos/umacore_module.jpg" width="500" alt="UMACORE memory module, shield over the core plane in place">

*The module seen from the core board side, with the aluminium shield over the core plane. The driver board is on its back.*

<a href="https://mad-sol-dev.github.io/umacore/docs/module_nets.html?net=X_LINE3"><img src="docs/net_highlight/both_boards_x_line3.jpg" width="800" alt="Core board and driver board side by side with the traced copper over their pictures, one wire lit on both"></a>

*Both boards, opened like a book: left the core board with the core plane, right the driver board. Lit is one line from the driver board across contact A48 to the core plane (`X_LINE3`). [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html) lights one net after another.*

The aim is to understand the module well enough to bring it back to life and eventually make it visibly do something. What is still stored in it is probably just a few numbers from a machine tool, so reading that out is secondary. One idea is to use it as the frame buffer of an LED matrix: draw a picture, pull the plug, and the picture is still there days later. If that ever gets built, it should be with period-appropriate logic rather than a modern microcontroller.

Both boards are traced track by track in KiCad, a program for drawing circuit boards, and most of how the module works has been worked out from that ([status](#status)). Still missing are a few part values, the supply voltages and the proof on the running module: it has not been powered yet. The driver board is corroded on its component side and will be rebuilt as a replica; old-stock parts are being bought ([parts sourcing](docs/parts_sourcing.md)).

New here? Start with [the whole module](docs/module.md).

Help is welcome, especially with:

- the maker or type of the pulse transformer TR1, marked `0514-00`: 4 pins on a 6.35 mm grid, 1:1, about 1.2 mH per winding; it is measured well enough to be rewound ([timing in detail](docs/driver_board_timing.md#tr1-the-pulse-transformer))
- experience with the TE 87003-2 receptacle (AMP MODU I), our candidate for new spring contacts between the two boards
- the backplane side of the card edge: which voltages and signals the control put on it, above all on P1.89 to P1.92. That feed needs at least 8.5 V for the LM300 regulator, and the hints range from 9 to 15 V (*assumed*, see [open points](docs/core_board.md#open)). The board side is traced: [what each contact does](docs/module.md#the-card-edge), as far as we understand it
- anything known about Fabri-Tek modules for Vickers UMAC controls

Hints, questions and corrections are welcome as [issues on GitHub](https://github.com/mad-sol-dev/umacore/issues).

## The module

| Item | Value |
|---|---|
| Label | Fabri-Tek Inc., FTI PN 999-3925-00, Rev 00D |
| Name | "UMACORE MEMORY" is the lettering on the carrier of the control, in which the module sat; these pages use UMACORE for the module as well |
| Lettering in the handle | Vickers UMAC Division |
| Logic ICs | TTL, 74 and 74H series, date codes around 1973 |
| Other electronics | core drivers SN75325, sense amplifiers SN7524, inhibit drivers SN75453, diode matrices, a voltage regulator |

The module is a sandwich of two boards, screwed together back to back. The core board carries the core plane, the electronics for the data and the card edge that leads to the control. The driver board plugs onto 73 pins of the core board; it holds the address, makes the timing and switches the drive currents. Details per board are on separate pages, see [Documentation](#documentation).

In the first photo this sandwich sits in a carrier with the handle. The green connector on the card edge leads through wires to a second card edge on the carrier, and there are parts on the carrier, too: a trimmer, several transistors and a few ICs (the maintainer). The carrier and other boards of the control still exist, in rather poor condition; they are not described in these pages yet.

## Status

The reverse engineering of both boards is nearly complete. Each board is drawn in KiCad as a layout and as a schematic, and the two agree (*traced*). The module has not been powered yet: what the circuits do is worked out from the tracing, not observed. Words in italics such as *traced* or *assumed* say where a statement comes from ([markers](docs/README.md#markers)).

Done:

- **[Core board](docs/core_board.md):** traced, no missing connection known: sense amplifiers, data register and inhibit drivers for all ten bits, the control logic, and the regulator that makes the drive voltage.
- **[Core plane](docs/core_plane.md):** the diode matrices are traced; the paths of the wires are mostly understood from measurements and photos.
- **[Driver board](docs/driver_board_circuit.md):** traced, no missing connection known: address latches and decoders, the switches for the drive currents, and the timing, including two later changes with cut tracks and blue wires.
- **Connections:** for all 96 contacts of the card edge ([table](docs/module.md#the-card-edge)) and the 73 between the boards ([list](docs/data/README.md#signal-names)) it is known where they lead (*traced*).
- **One memory cycle:** after one start edge the driver board seems to read a word and write it back by itself (*assumed*, see [one cycle](docs/driver_board_findings.md)). A [simulation](simulation/netlist_simulation.md) of both boards, built from the traced connections, does so in about 980 ns (*calculated*): the word goes through the register and back, and a new word can be written. The cores in it are a simple model (*assumed*).
- **Pulse transformer TR1:** measured well enough to be rewound ([details](docs/driver_board_timing.md#tr1-the-pulse-transformer)).

Open:

- **Supply voltages:** which contacts feed which part is traced, but not which voltages the control put there. Only the +5 V of the logic ICs is clear; for the main feed the hints range from 9 to 15 V ([open points](docs/core_board.md#open)).
- **Carrier:** what its parts do between the module and the control.
- **Repair, core board:** two diodes in the diode matrices have splintered glass and have to be replaced, five more are suspect or to be watched ([condition](docs/core_board.md#condition)).
- **Part values, driver board:** C21, C23 and C24 (not measured, *assumed* 100 pF), R25 (faded bands, only measured in circuit), C5 (marked 33 µF, *measured* 22.59 µF), and whether IC33 is a 7411, 74H11 or 74LS11 ([parts](docs/driver_board.md#parts), [open points](docs/driver_board_circuit.md#open-points-in-the-tracing)).
- **Part values, core board:** five large tantalum capacitors and part of the marking of a sixth, all between a supply and ground, RT1, presumably the temperature sensor, and the nominal value of R9 ([open points](docs/core_board.md#open)).
- **Core plane:** the contacts of every second X wire are not measured yet, and the exact order of some wires is open; it only decides where a bit sits in the plane ([open points](docs/core_plane.md#open-points)).
- **Contacts for the replica:** whether the TE 87003-2 grips the pins of the core board ([candidate](docs/driver_board.md#candidate-replacement-te-87003-2)); samples and a test plate are next.

Later: the interactive model is to grow into a simulator of the whole memory. Write an image into the core plane, switch off, read it back.

## Not confirmed yet

- **Size:** 1024 words × 10 bits = 10 240 bits (*assumed*). Ten address bits select one of 32 × 32 combinations of X and Y drive lines (*traced*), and the core plane looks like 10 fields of 32 × 32 cores, one field per bit (*assumed*, from photos).
- **How it works:** the connections of both boards are *traced*; what the circuits are for is *assumed*, from how core memories of the early 1970s usually work. One example: the silkscreen names ten S and ten I lines (*read*). The S lines lead to the sense amplifiers and the I lines to the SN75453 drivers (*traced*), so "I" probably stands for "inhibit" (*assumed*, see [core plane](docs/core_plane.md#wire-ends-and-pad-names)).
- **Machine:** *Computers and Automation*, Sept. 1970, p. 52, lists "UMACORE Memory" by Vickers UMAC Division of Sperry Rand as a planar core memory for N/C systems, for use with UMAC 6 controls. Whether this module belongs to a UMAC 6 or a later control, such as the UMAC 7 a search result pointed to, is open.

## Documentation

**To read:**

- [The whole module](docs/module.md): both boards in one picture, what a read and a write cycle do, and a table of the card edge. Start here
- [Core board](docs/core_board.md): how the core plane works, the parts and the schematic, the control logic, the regulator of the drive voltage
- [Driver board: one cycle and findings](docs/driver_board_findings.md): what happens in one memory cycle, what else was found, open points
- [Interactive model](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html): the same cycle on both boards, step by step in the browser, also [with the pictures of the boards beside it](https://mad-sol-dev.github.io/umacore/simulation/interactive_model.html?nets=1), where the active nets light up. The [simulation page](https://mad-sol-dev.github.io/umacore/simulation/sim_probe.html) shows the same run signal by signal and the cause of each edge
- [Nets on the copper](https://mad-sol-dev.github.io/umacore/docs/module_nets.html): follow each connection on pictures of both boards, one after another (a "net" is everything joined by the same track)

**To look up:**

- [Driver board](docs/driver_board.md): part numbers, condition, part list, connections, replica plan
- [Driver board, circuit structure](docs/driver_board_circuit.md): the traced circuit block by block, schematic, net names, connector
- [Driver board, timing in detail](docs/driver_board_timing.md): strobes, delay lines, factory changes, TR1 measurements, VCC_TIM
- [Simulation](simulation/README.md): one full cycle of both boards with data sheet delays, and [how to drive the module](simulation/netlist_simulation.md#how-to-drive-it)
- [Core plane](docs/core_plane.md): wiring in detail, measurements, diode matrices
- [First run](docs/first_run.md): draft of how to power the module for the first time, nothing tried yet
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
| [`kicad/`](https://github.com/mad-sol-dev/umacore/tree/main/kicad) | KiCad projects of both boards, each with layout and schematic: [core board](https://github.com/mad-sol-dev/umacore/tree/main/kicad/core_board) and [driver board](https://github.com/mad-sol-dev/umacore/tree/main/kicad/driver_board). The driver board folder also holds the symbols, footprints and 3D models used by both, and lists of its pads and nets as CSV. `stamp/`: the inspection stamps, redrawn |
| [`tools/`](https://github.com/mad-sol-dev/umacore/tree/main/tools) | scripts that check the tracing and draw symbols, schematics and figures; each one starts with a description |
| [`docs/`](https://github.com/mad-sol-dev/umacore/tree/main/docs) | documentation, the nets page and the timing figures, see the [documentation index](docs/README.md) |
| [`simulation/`](https://github.com/mad-sol-dev/umacore/tree/main/simulation) | the interactive model, the simulation page and their scripts, see [simulation](simulation/README.md) |
| [`_config.yml`](https://github.com/mad-sol-dev/umacore/blob/main/_config.yml), [`_includes/`](https://github.com/mad-sol-dev/umacore/tree/main/_includes) | GitHub Pages: site title, and an include that renders the mermaid diagrams |

## References

None of these documents are in the repository; they are linked instead.

- Computers and Automation, September 1970 (UMACORE listing on p. 52): <https://bitsavers.org/magazines/Computers_And_Automation/197009.pdf>
- Computers and Automation, January 1971 (annual index, entry "UMACORE Memory"): <https://bitsavers.org/magazines/Computers_And_Automation/197101.pdf>
- Fabri-Tek Model 8 Add-On Core Memory, Technical Manual 400-0226-00 (1973/74). A different Fabri-Tek product, but useful for driver, sense and timing principles: <https://bitsavers.org/pdf/fabritek/model_8/400-0226-00_Model_8_PDP-8_24kCore_197401.pdf>
- Fabri-Tek, *Ferrite Cores*, sample card (1972) with cores from 80 to 14 mil, their years and times; Computer History Museum, object 102643016: <https://www.computerhistory.org/revolution/memory-storage/8/253/976>
- Ed Thelen, *magnetic core*, page with notes by two former Fabri-Tek employees (2012 and 2018) on the company's cores and plants: <https://ed-thelen.org/comp-hist/vs-magnetic-core.html>
- James R. Jones, *Coincident Current Ferrite Core Memories*, Byte, July 1976, from p. 6: how a core memory with four wires per core works, and how to get an unknown core stack to run with SN75325 and SN7524. Text and figures: <https://ed-thelen.org/comp-hist/Byte/76jul.html>, whole issue: <https://www.worldradiohistory.com/Archive-Byte/70s/Byte-1976-07.pdf>
- Electronic Memories, *Core Summary* (no date), data of ferrite cores from 18 to 32 mil: <https://archive.computerhistory.org/resources/access/text/2023/03/102646625-05-01-acc.pdf>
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
