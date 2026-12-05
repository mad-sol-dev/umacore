# Driver board

[← Overview](../README.md)

Written by Claude from the maintainer's photos, notes and part readings. Who did what: see [How this came about](../README.md#how-this-came-about).

## Views

<table>
<tr>
<td align="center" valign="top"><a href="../photos/driver_board_top_dirty.jpg"><img src="../photos/thumbs/driver_board_top_dirty.jpg" width="260"></a><br><sub>Component side, as found</sub></td>
<td align="center" valign="top"><a href="../photos/driver_board_top_cleaned.jpg"><img src="../photos/thumbs/driver_board_top_cleaned.jpg" width="260"></a><br><sub>Component side after cleaning (compressed air, then isopropanol and a brush)</sub></td>
<td align="center" valign="top"><a href="../scans/driver_board_bottom.png"><img src="../scans/driver_board_bottom_small.jpg" width="260"></a><br><sub>Solder side, flatbed scan (full resolution PNG, 40 MB). Two blue bodge wires.</sub></td>
</tr>
</table>

Click an image for the full-size version.

## Part numbers

| Item | Value |
|---|---|
| Bottom copper | Fabri-Tek logo, 185-0327-00 REV 00E, 130-1528-00 REV F (`photos/driver_board_part_number.png`) |
| Printed | 190-1357-00 REV 00P (the "5" not certain), HK1267, 185-0327-01 REV (letter not legible) (`photos/driver_board_top_dirty.jpg`) |

## Condition

The solder side is in good shape. The component side lay dusty and partly damp: rust on the IC leads, the tinned copper tracks visibly corroded but not broken through (`photos/driver_board_top_dirty.jpg`). This is the board that needs the work; the core board looks much better. Before the parts could be read, the component side was cleaned: dust blown off with compressed air, then isopropanol and a brush.

## Parts

Markings as read on the parts by the maintainer and entered in the KiCad project (`kicad/driver_board.kicad_pcb`). The assumed functions are Claude's reading of the part types, not traced in the circuit yet.

| Ref | Marking | Part | Assumed function |
|---|---|---|---|
| IC1–IC13, IC19 | SN75325N | 14 × memory core driver | X/Y line drivers (current source/sink) |
| IC14–IC16 | SN7442AN | BCD-to-decimal decoder | address decoding, selects the drivers |
| IC20, IC21 | SW7475-J | 7475, 4-bit latch | probably address latches |
| IC22 | SN75453BP | dual peripheral driver | not known yet |
| IC34 | SN74122N | retriggerable monoflop | timing of the read/write pulses |
| IC17, IC23–IC26 | Sprague US7404A, U97404A | 7404, hex inverter | logic |
| IC32, IC33, IC35 | SN74H04N | 74H04, hex inverter | logic |
| IC27, IC30 | 74H00, 9H00 | 74H00, quad NAND | logic |
| IC28 | SN7437N | quad NAND buffer | logic, higher output drive |
| IC29 | SN74H50N | expandable AND-OR-invert | logic |
| IC18, IC31, IC36 | none legible | 14-pin, grey plastic, only "73" visible | **unidentified** |
| D1–D16 | 1N4150 | switching diode | |

No sense amplifiers and no inhibit drivers on this board; both are on the core board (see [core board](core_board.md)).

The three unidentified ICs sit in the bottom row next to the 74H00/7404 group, so plain TTL gates are likely. "73" is probably the date code (1973), but could also be what is left of a type number. Next step: check whether pin 14/7 go to the same supply tracks as on the neighbours, then work out inputs and outputs.

## Connections to the core board

The driver board is plugged onto stiff pins of the core board (roughly 1 × 2 mm in cross-section, hammer-head shaped, staked into the core board; estimated, not measured yet). The mating spring contacts are soldered one by one into slots milled into the FR4, presumably plated through, without a housing or frame. Two rows, along the top and bottom edge in the photos above. Both boards are screwed together as one stack, with spacers between them. In KiCad the contacts are placed as single pads.

### Open: spring contacts

The type of the spring contacts is not identified. This has to be settled before a replica PCB can be ordered, because slot size, pad layout and the fit on the pins depend on it. Possible routes: identify the original part and find it or an equivalent, or find a current contact that fits the pins and the slots. Taking the contacts out of the original board would work, but means desoldering on the original (see [Desoldering](#desoldering)).

## Replica

Undecided whether the driver board should be replicated, but the layout work is done so that both stay possible: a clean KiCad layout, with the bodge wires, added tracks and cuts of the original worked in, and the schematic derived from the same file.

If it is replicated, it should be 1:1 and not a redesign. In a core memory the layout is part of the circuit: current loops, ground routing and line lengths shape the drive currents and their edges. With the original routing the replica should behave like the original without re-tuning. The critical mechanical parts are the spring contacts and the milled slots for them (see [Open: spring contacts](#open-spring-contacts)).

The original board stays as it is. Whether the original ICs move to the replica or the replica gets old-stock parts is open.

### Desoldering

Kept to a minimum. Rusted leads can break off right at the package when heated and pulled, and the old board should not be stressed more than necessary. The top-side tracks are taken from the backlit images (`stitched/`) and continuity measurements instead of removing parts.

Parts availability for this board: see [parts availability](parts_availability.md).
