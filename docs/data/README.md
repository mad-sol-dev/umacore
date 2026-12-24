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
