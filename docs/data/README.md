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
**Status: agreed by the maintainer (27 December 2026), in KiCad on both boards,
schematic and board.** The columns `driver_board_net_now` and `core_board_net_now` hold
the names there. They differ from `name` at two pairs of contacts only: A31 and A68, A35
and A69 are one net each on the driver board and two on the core board. The old names of
the driver board are in `kicad/driver_board/net_names.csv`.
`tools/check_signal_names.py` compares the schematics with this list.

- The name says what the signal does, not which contact it uses; the contacts have their
  own columns. Both boards use the same name.
- `_N` at the end means active low. X and Y are the two drive axes.
- Data bits are numbered like the I and S lines on the silkscreen. How the control
  numbered them is not known.
- KiCad puts a `/` in front of a name that comes from a local label (`/DIN0`); it is not
  part of the name.
- `source`: *traced* is the connection. Where it says "job assumed", the name follows
  Claude's reading of what the signal is for.
