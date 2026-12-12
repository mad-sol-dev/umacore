#!/bin/sh
# Rebuild both driver board schematics from the traced board.
#   kicad/driver_board.kicad_sch                     as traced: board nets only
#   kicad/prediction/driver_board_predicted.kicad_sch  as traced + kicad/prediction.csv
# Close the schematic editor before running; save the board first.
# Written with Claude (Anthropic).
set -e
cd "$(dirname "$0")/../kicad"
python3 ../tools/board_nets.py driver_board.kicad_pcb
python3 ../tools/make_symbols.py umacore.kicad_sym
python3 ../tools/sch_build.py driver_board_pads.csv parts.csv layout.csv umacore.kicad_sym \
    driver_board.kicad_sch --uuid a0bfe603-9796-4fe8-beff-bd97435106ff --project driver_board \
    --title "UMACORE driver board - as traced"
python3 ../tools/sch_build.py driver_board_pads.csv parts.csv layout.csv umacore.kicad_sym \
    prediction/driver_board_predicted.kicad_sch --overlay prediction.csv \
    --uuid 8966bd99-4100-4808-abaf-a7ce03f640f7 --project driver_board_predicted \
    --title "UMACORE driver board - prediction"
python3 ../tools/check_sch.py driver_board.kicad_sch
