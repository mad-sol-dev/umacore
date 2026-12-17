# Parts availability

[← Overview](../README.md)

Written by Claude from the maintainer's photos, notes and part readings. Who did what: see [How this came about](../README.md#how-this-came-about).

Parts of the [driver board](driver_board.md) and the [core board](core_board.md).

As of December 2026, checked at Mouser by Claude. Old stock bought so far: see [parts sourcing](parts_sourcing.md).

| Part | Original still made? | Replacement in stock |
|---|---|---|
| SN75325N | no, not listed | old stock only |
| SN74H50N | no, not listed | no direct replacement; old stock |
| SN75453BP | yes, in stock | |
| SN7404N | yes, in stock | |
| 1N4150 | yes, plenty | |
| SN74H04N | no | SN74S04N |
| 7411 / 74H11 (IC33; series open) | no, neither SN7411N nor SN74H11N listed | SN74LS11N in stock; SN74S11N not listed |
| 74H00 | no | SN74S00N, or SN7400N |
| SN7442AN | listed, not orderable | SN74LS42N |
| SN7437N | no | SN74LS37N listed but without stock in DIP; the SMD version is available |
| 7475 | no | SN74LS75N |
| SN74122N | no | SN74LS122N |
| SN74121N (IC18, IC31, IC36; also IC5 on the core board) | yes, in stock | |
| **Core board** | | |
| SN7524N | no, not listed | old stock only |
| SN74H01N | no | none found; 74LS01 not listed either, and the 7401 has a different pinout from the 7403 |
| SN74H74N | no | SN74S74N |
| SN74H10N | no | SN74S10N |
| 2N1132 | not listed | to be checked |
| **Board-to-board** | | |
| AMP MODU I female contact, TE 963846-1 (driver board, 73 pcs.) | listed, bulk only: minimum order 24 000 pcs. (checked by the maintainer) | TE 87003-2 at Mouser, from 1 pc.; top entry and different hole layout, mounted reversed in plated slots, fit not checked. See [driver board, candidate replacement](driver_board.md#candidate-replacement-te-87003-2) |

Notes on the replacements, in case they are used:

- The 74H series was the fast, power-hungry TTL of the time. 74S comes closest; 74LS is slower and drives less, so 74S is the better choice in the timing path.
- For IC33 only the 74LS11 is in stock. It sits in the path of both strobes, so its longer delay shifts them; measure strobe A after swapping.
- The 74LS37 drives considerably less than the 7437 buffer. IC28 drives the strobes of all twelve SN75325 plus IC22 and the six latch enables (*traced*), so an old-stock 7437 is the safer choice.
- With a 74LS122 the pulse width can differ for the same RC values. The 74122 is the cycle monoflop that holds the address, so measure its pulse after swapping.
- For the 74H50 a 74S51/74LS51 might do: the expander pins (11, 12) are unused (*traced*); pinout to be checked against the datasheet.

The critical parts are the 12 core drivers and the 74H50 on the driver board, and the five SN7524 sense amplifiers and the 74H01 on the core board. If the SN75325 ever runs out, a fallback would be a small adapter board in DIP-16 format with discrete transistors. That needs the drive currents and edges of the original measured first. Let's come back to this if it gets that far.
