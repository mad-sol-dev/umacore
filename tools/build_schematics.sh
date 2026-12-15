#!/bin/sh
# Rebuild the generated schematics and the prediction board from the traced board.
#   kicad/driver_board.kicad_sch            as traced, labels only - only while it is still the
#                                           generated file (hand edits are never overwritten)
#   kicad/readable/                         as traced, gate level (KiCad 74xx symbols)
#   kicad/prediction/                       gate level + kicad/prediction.csv, board copy with
#                                           the predicted nets and the check points of kicad/checks.csv
# Close the schematic editor of the generated files before running; save the board first.
# Written with Claude (Anthropic).
set -e
cd "$(dirname "$0")/../kicad"
LIB74=${KICAD_SYMBOLS:-/usr/share/kicad/symbols}/74xx.kicad_sym
python3 ../tools/board_nets.py driver_board.kicad_pcb
python3 ../tools/make_symbols.py umacore.kicad_sym

stamp=.driver_board.kicad_sch.generated
if [ ! -f driver_board.kicad_sch ] || { [ -f $stamp ] && sha256sum -c --status $stamp; }; then
    python3 ../tools/sch_build.py driver_board_pads.csv parts.csv layout.csv umacore.kicad_sym \
        driver_board.kicad_sch --uuid a0bfe603-9796-4fe8-beff-bd97435106ff --project driver_board \
        --title "UMACORE driver board - as traced"
    sha256sum driver_board.kicad_sch > $stamp
else
    echo "driver_board.kicad_sch was edited by hand - left as it is"
fi

python3 ../tools/sch_readable.py driver_board_pads.csv parts_readable.csv blocks_readable.csv \
    readable/driver_board_readable.kicad_sch --lib 74xx=$LIB74 --lib umacore=umacore.kicad_sym \
    --uuid 56ceeda4-7a4e-4069-9728-f0abb67f9701 --project driver_board_readable \
    --title "UMACORE driver board - as traced, gate level"
python3 ../tools/sch_readable.py driver_board_pads.csv parts_readable.csv blocks_readable.csv \
    prediction/driver_board_predicted.kicad_sch --lib 74xx=$LIB74 --lib umacore=umacore.kicad_sym \
    --overlay prediction.csv --uuid 8966bd99-4100-4808-abaf-a7ce03f640f7 --project driver_board_predicted \
    --title "UMACORE driver board - prediction"
python3 ../tools/mark_board.py driver_board.kicad_pcb checks.csv prediction/driver_board_predicted.kicad_pcb \
    --overlay prediction.csv
for s in readable/driver_board_readable.kicad_sch prediction/driver_board_predicted.kicad_sch; do
    python3 ../tools/check_sch.py $s
done
