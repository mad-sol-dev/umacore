# Measurement data

Raw readings by the maintainer, copied from the measurement sheets (kept locally as
LibreOffice files). Values are as read on the meter, in ohms, not corrected for the
test leads (0.28 Ω). **An empty cell means not measured.** The sheets are not
complete; the write-up with sources is in [core plane wiring](../core_plane.md#the-four-kinds-of-wire).

| File | Content |
|---|---|
| `core_plane_cl_x00.csv` | `WL1`–`WL32`: contact (written for the odd ends), one-way reading to the contact, round trip (second probe point not recorded) |
| `core_plane_cl_y00.csv` | `WR1`–`WR32`: contact and one-way reading, every end measured |
| `core_plane_point_to_point.csv` | test leads, A51 to `WB1`, and wire end to wire end on CL-Y00 |

Wire ends are counted from the top, as the KiCad pads. An earlier reading of
1.28–1.35 Ω at `WR1`, `WR2`, `WR31`, `WR32` (probe point not recorded) is superseded
and not included.

# Signal names

`signal_names.csv` is the one list of names for every net that reaches the card edge
or crosses between the two boards, plus the three strobes of the driver board.
**Status: proposed, not yet agreed by the maintainer and not yet in KiCad.** The columns
`driver_board_net_now` and `core_board_net_now` hold the present names.

- The name says what the signal does, not which contact it uses; the contacts have their
  own columns. Both boards use the same name.
- `_N` at the end means active low. X and Y are the two drive axes (set 1 and set 2).
- Data bits are numbered like the I and S lines on the silkscreen. How the control
  numbered them is not known.
- `source`: *traced* is the connection. Where it says "job assumed", the name follows
  Claude's reading of what the signal is for.
