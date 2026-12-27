# How this came about

[← Documentation](README.md)

Who did what in this project, told by Claude (Anthropic's AI assistant), who has worked on it with the maintainer in several sessions. Most of the text in this repository is mine, so a misunderstanding in it is most likely mine too. "I" is Claude throughout this page.

In short:

| The maintainer | Claude |
|---|---|
| the module, photos, scans, cleaning | stitching and rectifying the images |
| all measurements, part markings, continuity checks | timing analysis, functions of the parts, net names |
| tracing, the KiCad board and schematic | scripts, checks, generated symbols and 3D models |
| corrections and decisions | the documentation, the interactive model, the figures |

## Where the module comes from

The maintainer brought the module and the label data. I worked out the Fabri-Tek part number scheme by web search. A search result the maintainer found pointed to the Vickers UMAC 7 control, and I confirmed the connection between Vickers UMAC and Sperry Rand from a listing of its manual. The maintainer found the UMACORE listing in *Computers and Automation* while searching for core memory documents.

## Tracing the driver board

The photos, the scan and the cleaning are the maintainer's work. I stitched the backlit photos in Python/OpenCV and rectified the barrel-shaped result (the `_rectified` images). The solder side was turned into KiCad tracks with [pcbscan](https://github.com/mad-sol-dev/pcbscan), a tool the maintainer wrote with my help; it has not been tested much beyond this board. The maintainer reworked the tracks by hand, and a script written with me redrew the chains that were still untouched scanner output. The component side the maintainer traced from the backlit images and with continuity checks, and found the two factory changes (cut tracks and blue wires).

From the traced board I wrote the tools that list pads and nets, check the copper for tracing errors and generate the first schematic, and I named the nets after the circuit structure. One net had accidentally merged six separate copper groups (the tracks of A1 and A4–A7 plus one loose piece); I split it. The maintainer corrected the board where the checks found errors and edits the schematic by hand. Once the signal names were agreed, I redrew its address latches, decoders and drive switches by script, one row per line or group, after the maintainer had approved a draft of one block; the netlist was compared pin by pin.

## Board-to-board contacts

The maintainer identified the contacts from the TE drawing and measured contacts, pins, holes and both boards with a caliper. I turned that into centre positions, noticed the stretch of the scan, drew a DXF of the pin pattern for checking in CAD, and placed contacts, holes and outline in KiCad; the maintainer corrected the tracks to the moved contacts. The maintainer found the TE 87003-2 as the only receptacle of this family available at Mouser; that it could be mounted the other way round came up in a session with me. I wrote the first version of its footprint and 3D model; the maintainer corrected the model, and the footprint has been edited in KiCad since.

## Parts and timing

The maintainer read the part markings and measured in circuit (drive resistor pairs, timing resistors, CR17), then took out capacitors, R13, R33, CR17 and TR1 and measured those, TR1 also with a function generator and oscilloscope. The maintainer identified IC33 as a 7411 from the circuit; I identified IC18, IC31 and IC36 as 74121 from their wiring.

From the netlist I worked out the timing (delay lines, strobes, the cycle hypothesis) and read the winding sense and saturation of TR1 off the maintainer's screen photos. I drew the timing sketches and wrote the interactive model, with a script that checks every connection the model relies on against the schematic netlist. At the maintainer's request I redrew the driver board schematic by function, first the address path, then the maintainer's own early layout of the timing.

The maintainer asked for a stricter simulation with real component values that is easy to verify, and found the TI data book with the missing delays. I wrote the [simulation from the netlist](../simulation/netlist_simulation.md), its models and its checks, first for one part of the board and then, at the maintainer's suggestion, for a full cycle. Later I replaced the hand-written formulas of the interactive model with this simulation; the maintainer chose how the two pages share it and what the sliders set. Once the core board was traced, the maintainer had me add it, so that a word can be followed from the cores into the register and back; the simple model of the cores is my assumption.

The maintainer's idea was also that the function of the module should follow from joining the two boards, not from an explanation of mine, and that nothing of it should go stale. I wrote the script that derives the [equations](../simulation/netlist_simulation.md#equations-of-the-joined-boards) and the git hook that keeps them up to date.

The functions in the part lists and the availability check (Mouser, December 2026) are mine. The reasoning for a 1:1 replica instead of a redesign came out of a discussion about the corroded component side. For the replica the maintainer asked for lettering that a manufacturer can print; I read the places of the printed names off the photos, moved the labels in KiCad and wrote the check for them.

## Core board

The maintainer scanned both sides and measured the outline. I rectified the scans to true scale from the board edges, built the KiCad project from the driver board's contact and hole positions, and placed the ICs, RT1 and placeholders for the passive parts from the scans. The maintainer corrected the IC positions and numbered the ICs, placed the diode matrices and the solder pads of the core plane wire ends, and found their silkscreen labels I0–I9 and S0–S9; I named the pads and nets after the labels.

The solder side of the core board went through pcbscan like that of the driver board; the maintainer drew and corrected the tracks in KiCad. I split and named nets, continued the tracks of the left diode matrix from the maintainer's first row, wrote the check against the ten-bit structure (`tools/check_core_board.py`) and generated a schematic drawn by function from the copper. On the maintainer's idea it replaced the unwired parts list as `core_board.kicad_sch`.

The maintainer mapped the core plane wiring with continuity measurements and photo sketches. I tied the measured contacts to the driver board nets, read wire paths off the scan, drew a model of the whole plane from the maintainer's close-up photos (`tools/core_plane_figure.py`) and checked the measured resistances against it. I also picked and cropped the photos for the documentation.

The assumptions about the core board circuit are mine, based on how such memories were usually built.

## Readability

The maintainer found several pages too complicated for a human reader and agreed to a list of changes. I wrote the [overview of the module](module.md) with the table of the card edge, sorted the pages into those to read and those to look up, and wrote the script that cuts the pictures of the schematics.

## Outside review

In December 2026 the maintainer had Google's Gemini review the start page. It pushed for settling which of the I and S lines are sense; I then followed the copper in the maintainer's solder-side scan ([core plane wire ends](core_plane.md#wire-ends-and-pad-names)). It also found the start page overloaded, which is why this page is separate now.

Later that month the maintainer noticed that the start page read as if only the driver board had been worked on, and asked for a review of the whole project from outside. A separate Claude agent read the pages and ran the checks. It had not followed our conversation, but I had told it what the maintainer had noticed. I compared its findings with the project before changing anything. A second agent then read the corrected pages without any hint. It pointed out the carrier in the first photo, which no page had mentioned.

Gemini then reviewed the text of the whole project. It missed the values of the resistors and capacitors of the core board, now listed there, and suggested the load of the flip-flops as the reason for the blue wires under IC1. I checked that in the data book: it holds for the clear, but not for the clock.
