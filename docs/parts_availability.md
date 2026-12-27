# Parts availability

[← Overview](../README.md)

Written by Claude with the maintainer, see [How this came about](how_this_came_about.md). What *measured*, *traced*, *read*, *calculated* and *assumed* stand for: [markers](README.md#markers).

Parts of the [driver board](driver_board.md) and the [core board](core_board.md).

As of December 2026, checked at Mouser by Claude. Old stock bought so far, and old stock found in shops: see [parts sourcing](parts_sourcing.md). Pinouts of the replacements are from the TI *TTL Data Book*, 2nd ed. 1976, section 5 (pin assignments; see [References](../README.md#references)).

| Part | Original still made? | Replacement in stock |
|---|---|---|
| SN75325N | no, not listed | old stock only |
| SN74H50N | no, not listed | 7450: same pinout (TTL Data Book p. 5-16), standard speed; old stock at e44 |
| SN75453BP | yes, in stock | |
| SN7404N | yes, in stock | |
| 1N4150 | yes, plenty | |
| FDH600 (diode matrices, type *assumed*) | no, listed as obsolete at DigiKey | 1N4150, same values in the data book ([core board](core_board.md#condition)) |
| SN74H04N | no | SN74S04N |
| 7411 / 74H11 (IC33; series open) | no, neither SN7411N nor SN74H11N listed | SN74LS11N in stock; SN74S11N not listed; old stock 74H11 and 7411 at e44 |
| 74H00 | no | SN74S00N, or SN7400N |
| SN7442AN | listed, not orderable | SN74LS42N |
| SN7437N | no | SN74LS37N listed but without stock in DIP; the SMD version is available |
| 7475 | no | SN74LS75N |
| SN74122N | no | SN74LS122N |
| SN74121N (IC18, IC31, IC36; also IC5 on the core board) | yes, in stock | |
| TR1, pulse transformer `0514-00` | no, type not found, *assumed* a house number | to be wound: 1:1, about 1.2 mH, bifilar; see [replacement data](driver_board_timing.md#tr1-the-pulse-transformer) |
| **Core board** | | |
| SN7524N | no, not listed | old stock only |
| SN74H01N | no | 7403 or 74S03: same pinout as the 74H01 (TTL Data Book pp. 5-6, 5-7); old stock at e44. Not the 7401 or 74LS01: different pinout |
| SN74H74N | no | SN74S74N |
| 74H00 (IC1) | no | SN74S00N, same rated output of 20 mA. Not the 7400: it is rated for 16 mA, and with 74H74 the clock and the clear need up to 40 mA each ([why](core_board.md#wire-links-and-jumpers), *calculated*) |
| SN74H10N | no | SN74S10N |
| 2N1132 | not listed | to be checked |
| **Board-to-board** | | |
| AMP MODU I female contact, TE 963846-1 (driver board, 73 pcs.) | listed, bulk only: minimum order 24 000 pcs. (checked by the maintainer) | TE 87003-2 at Mouser, from 1 pc.; top entry and different hole layout, mounted reversed in plated slots, fit not checked. See [driver board, candidate replacement](driver_board.md#candidate-replacement-te-87003-2) |

Notes on the replacements, in case they are used:

- The 74H series was the fast, power-hungry TTL of the time. 74S comes closest; 74LS is slower and drives less, so 74S is the better choice in the timing path.
- For IC33 Mouser has only the 74LS11. It sits in the path of both strobes, so its longer delay shifts them; measure the write strobe after swapping. Old stock 74H11 (the fast original series) is available at e44.
- The 74LS37 drives considerably less than the 7437 buffer. IC28 drives the strobes of all twelve SN75325 plus IC22 and the six latch enables (*traced*), so an old-stock 7437 is the safer choice.
- With a 74LS122 the pulse width can differ for the same RC values. The 74122 is the cycle monoflop that holds the address, so measure its pulse after swapping.
- For the 74H50 the 7450 is the direct replacement: the TTL Data Book shows both in one pin diagram. They differ only at the expander inputs X/X̄ (pins 11, 12: the 7450 takes a 7460, the 74H50 a 74H60/74H62), and on IC29 these pins are unconnected (*traced*). The 7450 is standard TTL, slower than the 74H50. IC29 starts IC36 (*traced*), which *assumed* sets the write pulse, so measure when IC36 fires after swapping. The 7451 and 74S51 fit too: the data book marks their pins 11 and 12 "make no external connection", which IC29 meets, and all other pins match the 74H50. The 74LS51 does not: it has 2-wide 3-input gates and a different pinout.

The critical parts are the 12 core drivers and the 74H50 on the driver board, and the five SN7524 sense amplifiers and the 74H01 on the core board. If the SN75325 ever runs out, a fallback would be a small adapter board in DIP-16 format with discrete transistors. That needs the drive currents and edges of the original measured first. This is only worth working out if it comes to that.
