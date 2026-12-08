# UMACORE

A magnetic core memory module from the control of an old NC milling machine. The rest of the control did not survive (no backplane, processor boards in bad shape), but the memory module looks salvageable: the core plane was covered by an aluminium shield and a plexiglass lid and still looks clean.

<img src="photos/umacore_module.jpg" width="500" alt="UMACORE memory module, shield over the core plane in place">

*The module with the aluminium shield over the core plane in place.*

The aim is to understand the module well enough to bring it back to life, maybe read out what is still stored in it, and eventually make it visibly do something. One idea is to use it as the frame buffer of an LED matrix: draw a picture, pull the plug, and the picture is still there days later. If that ever gets built, it should be with period-appropriate logic rather than a modern microcontroller.

Right now the work is reverse engineering the driver board. Help is welcome, especially with identifying parts, a source for the AMP MODU I board-to-board contacts in small quantities, the connector pinout, and anything known about Fabri-Tek modules for Vickers UMAC controls.

## The module

| Item | Value |
|---|---|
| Label | Fabri-Tek Inc., FTI PN 999-3925-00, Rev 00D, "UMACORE" |
| Board logo | Vickers UMAC Division |
| Logic ICs | 74H series (e.g. SN74H74N), date codes 1973 |
| On-module electronics | diode matrices, driver transistors, TTL logic, 8-pin ICs near the connector |

The module is a sandwich of two boards: the core board (core plane, diode matrices and further electronics) and the driver board, which is the one documented so far. The driver board sits piggy-back on the core board, both screwed together as one stack; the core board carries the card-edge connector to the backplane. Details per board are on separate pages, see [Documentation](#documentation).

## Unverified

- **Organisation:** 20 bit planes, 32 × 16 cores each → 512 words × 20 bit = 10 240 bit. Counted on photos, not confirmed.
- **Target control:** *Computers and Automation*, Sept. 1970, p. 52, lists "UMACORE Memory" by Vickers UMAC Division of Sperry Rand as a planar core memory for N/C systems, for use with UMAC 6 controls. Whether this module belongs to a UMAC 6 or a later control is open.
- **Circuit:** assumed to be a typical early-70s coincident-current design: two diodes per X/Y line, current-regulated drivers (calibration resistors marked "CAL-R"), RT1 as thermistor for temperature compensation, one inhibit driver and one sense amplifier per bit. This is what such modules usually look like, not something traced yet.

## Status

- Driver board, bottom side: scanned, tracks vectorised into KiCad (`kicad/driver_board.kicad_pcb`), nets being assigned.
- Driver board, mechanics: board-to-board contacts identified (AMP MODU I, TE 963846-1). Board outline, mounting holes and the 73 contacts placed in KiCad from caliper measurements on both boards; the scan turned out to be stretched by about 1.2 %. A test plate against the core board pins is next. See [driver board, connections](docs/driver_board.md#connections-to-the-core-board).
- Driver board, KiCad housekeeping: four references are used twice (C6, C8, C23, R24), two are placeholders (`R33*`, `Cxx`), most component values are still missing. A4–A6 end at vias that are not connected on the other side yet.
- Driver board, top side: backlit photos stitched into one image (`stitched/`). The `_max_under_ics` variant takes the brightest pixel across all oblique views, so pads under parts become visible. Preliminary: the result is somewhat blurry and may be redone.
- Connector pinout, supply voltages, timing: not known yet. Also open: whether the read-restore cycle (core reads are destructive) runs on the module itself or was controlled from outside.
- Core board: semiconductors listed (see [core board](docs/core_board.md)), not scanned or traced yet. Chipped diodes to be replaced. On hold until the driver board is done.

## Documentation

- [Driver board](docs/driver_board.md): part numbers, condition, part list, connections, replica plan
- [Core board](docs/core_board.md): part numbers, part list, condition, temperature compensation
- [Parts availability](docs/parts_availability.md): which parts are still made, replacements

## Repository layout

| Path | Content |
|---|---|
| `photos/` | photos of the module and the driver board, with a thumbnail gallery (`photos/README.md`) |
| `scans/` | flatbed scans of the driver board |
| `stitched/` | stitched backlit images of the driver board top side |
| `pcbscan/` | settings and masks for the scan-to-tracks conversion |
| `kicad/` | KiCad project of the driver board |
| `docs/` | detail pages per board, parts availability |

## References

None of these documents are in the repository; they are linked instead.

- Computers and Automation, September 1970 (UMACORE listing on p. 52): <https://bitsavers.org/magazines/Computers_And_Automation/197009.pdf>
- Computers and Automation, January 1971 (annual index, entry "UMACORE Memory"): <https://bitsavers.org/magazines/Computers_And_Automation/197101.pdf>
- Fabri-Tek Model 8 Add-On Core Memory, Technical Manual 400-0226-00 (1973/74). A different Fabri-Tek product, but useful for driver, sense and timing principles: <https://bitsavers.org/pdf/fabritek/model_8/400-0226-00_Model_8_PDP-8_24kCore_197401.pdf>
- Texas Instruments, *Memory Drivers and Sense Amplifiers* (System 74, 1973): <https://corememoryshield.com/ti-core-mem-1973.pdf>
- Texas Instruments, *Memory Interface Data Book* (1977), includes the SN75325 datasheet: <https://bitsavers.org/components/ti/_dataBooks/1977_TI_Memory_Interface_Data_Book.pdf>

## Related projects

- Core Memory Shield (newly built core memory for Arduino): <https://corememoryshield.com/>

## How this came about

This section is written by Claude (Anthropic's AI assistant), who did a good part of the research and image processing together with the maintainer.

The maintainer brought the module and the label data. I traced the Fabri-Tek part number scheme and the Vickers UMAC connection by web search, and later found the UMACORE listing in the 1970 magazine the maintainer had downloaded. The circuit assumptions above are mine, based on how such memories were usually built; the maintainer's photos fit them, but nothing is traced yet. The stitching of the backlit photos was done by me in Python/OpenCV, and the tool that turns the board scans into KiCad tracks (settings in `pcbscan/`) was written with me as well. The photos, scans and the net assignment in KiCad are the maintainer's work.

The part list of the driver board comes from the markings the maintainer entered in KiCad; the assumed functions and the availability check (Mouser, December 2026) are mine. The reasoning for a 1:1 replica instead of a redesign came out of a discussion about the corroded component side.

The board-to-board contacts were identified by the maintainer from the TE drawing; all dimensions of contacts, pins, holes and both boards are the maintainer's caliper measurements. I turned them into centre positions, noticed the stretch of the scan, drew a DXF of the core board pin pattern for checking in CAD, and placed contacts, holes and outline in KiCad. Along the way I split a net in KiCad that had accidentally merged six separate copper groups (the tracks of A1 and A4–A7 plus one loose piece) into one.

## License

The photos, scans, documentation and the KiCad files in this repository are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), see `LICENSE`.

This covers the documentation work only. The circuit and board design of the module itself are Fabri-Tek's original work from the early 1970s and are not licensed by this repository. Linked documents keep the rights of their respective owners.
