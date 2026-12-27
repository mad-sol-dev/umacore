#!/usr/bin/env python3
"""check_model_nets.py - check the connections drawn and described in the function model
(simulation/interactive_model.html) against the netlist of the KiCad schematic. Its signals and times come from the
simulation and are checked by check_sim_probe.js.

Usage:
    kicad-cli sch export netlist --format kicadsexpr -o /tmp/sch.net kicad/driver_board/driver_board.kicad_sch
    python3 simulation/tools/check_model_nets.py /tmp/sch.net

Each claim lists pins that must sit on one net. The script prints OK or FAIL per claim, the full
net for every claim, and the pin functions of the parts whose pinout the model relies on.
Written by Claude; the claims are the model's reading of the circuit, the netlist is the reference."""
import re
import sys

s = open(sys.argv[1]).read()
nets, pinnet, pinfunc = {}, {}, {}
for blk in re.split(r'\n\t\t\(net\n', s[s.index('(nets'):])[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)\s*(?:\(pinfunction "([^"]*)"\))?', blk)
    nets[name] = [f'{r}.{p}' for r, p, f in nodes]
    for r, p, f in nodes:
        pinnet[f'{r}.{p}'] = name
        pinfunc[f'{r}.{p}'] = f

def chain(ic, pairs):
    return [[f'{ic}.{b}', f'{ic2}.{c}'] for (b, ic2, c) in pairs]

LINES = ['IC2', 'IC3', 'IC4', 'IC5', 'IC8', 'IC9', 'IC10', 'IC11']
GROUPS = ['IC1', 'IC6', 'IC7', 'IC12']
C = [
 # IC33 (7411)
 ('IC33 gate 1 pin 1 = MODULE_SEL_BUF (A4 twice inverted)', ['IC33.1', 'A1.1', 'IC34.3', 'IC35.10']),
 ('IC33 gate 1 pin 2 = divider R25/R26/C25', ['IC33.2', 'R25.1', 'R26.1', 'C25.2']),
 ('R25 to +5V', ['R25.2', '+5V']), ('R26 to GND', ['R26.2', 'GND']), ('C25 to GND', ['C25.1', 'GND']),
 ('IC33 gate 1 pin 13 = IC34 Q', ['IC33.13', 'IC34.8', 'IC28.1', 'IC28.2', 'IC35.9']),
 ('IC33 pin 12 (enable) to IC28 pins 4 and 13', ['IC33.12', 'IC28.4', 'IC28.13']),
 ('IC33 pins 9/10 = DL3 stage 4 (IC25 pin 10, factory wire)', ['IC33.9', 'IC33.10', 'IC25.10', 'IC25.5']),
 ('IC33 pin 11 = IC36 Q', ['IC33.11', 'IC36.6', 'IC25.1']),
 ('IC33 pin 8 to IC28 pin 12', ['IC33.8', 'IC28.12']),
 # strobes
 ('READ_STROBE_N: IC28 pin 6 to S2 of all line drivers, S1 of IC6/IC12, IC22', ['IC28.6'] + [f'{d}.5' for d in LINES] + ['IC6.4', 'IC12.4', 'IC22.1', 'IC22.7']),
 ('IC28 pin 5 = IC31 Q', ['IC28.5', 'IC31.6', 'IC23.1']),
 ('WRITE_STROBE_N: IC28 pin 11 to S1 of all line drivers, S2 of all group drivers', ['IC28.11'] + [f'{d}.4' for d in LINES] + [f'{d}.5' for d in GROUPS]),
 ('S1 of IC1/IC7 = IC32 pin 4 (IC32B)', ['IC32.4', 'IC1.4', 'IC7.4']),
 ('IC32B input, IC18 B and A7 = DL1 stage 12', ['IC32.3', 'IC24.8', 'IC18.5', 'A7.1']),
 # IC34 (74122) and its inputs
 ('IC34 A1 = A25 = IC30B out, IC29 2B', ['IC34.1', 'IC30.6', 'IC29.3', 'A25.1']),
 ('IC34 A2 = A26 = IC30A out, IC31 B', ['IC34.2', 'IC30.3', 'IC31.5', 'A26.1']),
 ('IC34 B2 = A24, R31', ['IC34.4', 'A24.1', 'R31.2']), ('R31 to GND', ['R31.1', 'GND']),
 ('IC34 clear = IC35 pin 6', ['IC34.5', 'IC35.6']),
 ('IC35C input: C22, R27, CR19', ['IC35.5', 'C22.2', 'R27.2', 'CR19.1']),
 ('R27, CR19 to GND', ['R27.1', 'CR19.2', 'GND']),
 ('C22 from IC29 1Y, R23', ['C22.1', 'IC29.8', 'R23.2']), ('R23 to +5V', ['R23.1', '+5V']),
 ('A4 into IC35B', ['IC35.3', 'A4.1']), ('IC35B out to IC35E in and IC22 B inputs', ['IC35.4', 'IC35.11', 'IC22.2', 'IC22.6']),
 ('A6 into IC35A', ['IC35.1', 'A6.1']), ('IC35A out to IC30A', ['IC35.2', 'IC30.1']),
 ('A5 into IC35F', ['IC35.13', 'A5.1']), ('IC35F out to IC30B', ['IC35.12', 'IC30.4']),
 ('latch enable = IC28A out, also IC30 pins 2 and 5', ['IC28.3', 'IC30.2', 'IC30.5', 'IC19.4', 'IC19.13', 'IC20.4', 'IC20.13', 'IC21.4', 'IC21.13']),
 ('A23 = IC35D out (IC34 Q inverted)', ['IC35.8', 'A23.1']),
 # monoflops
 ('IC31 A1/A2 on GND', ['IC31.3', 'IC31.4', 'GND']),
 ('IC36 B on VCC_TIM', ['IC36.5', 'VCC_TIM']),
 ('IC36 A1/A2 = IC29 2Y', ['IC36.3', 'IC36.4', 'IC29.6']),
 ('IC36 Q-bar to IC27 pin 2', ['IC36.1', 'IC27.2']),
 ('IC18 A1/A2 = A70', ['IC18.3', 'IC18.4', 'A70.1']),
 ('IC18 Q into IC17', ['IC18.6', 'IC17.1']), ('IC18 Q-bar = A72', ['IC18.1', 'A72.1']),
 # IC29 (74H50), IC27 (74H00), IC32
 ('IC29 2A and 1D = IC27 pin 8 = NOT(A9 A10), IC32F in', ['IC29.2', 'IC29.10', 'IC27.8', 'IC32.13']),
 ('IC29 2C and 1B = IC32F out = A9 A10', ['IC29.4', 'IC29.13', 'IC32.12']),
 ('IC29 2D = DL1 stage 11, IC27 pin 13', ['IC29.5', 'IC24.6', 'IC24.9', 'IC27.13']),
 ('IC29 1A = DL3 stage 12 (IC32A out)', ['IC29.1', 'IC32.2']),
 ('IC29 1C = IC27D out', ['IC29.9', 'IC27.11']),
 ('IC27 pin 12 = DL3 stage 11, IC32A in', ['IC27.12', 'IC26.6', 'IC26.9', 'IC32.1']),
 ('IC27 pin 1 = DL3 stage 7', ['IC27.1', 'IC26.2', 'IC26.13']),
 ('IC27A out to IC28C inputs', ['IC27.3', 'IC28.9', 'IC28.10']), ('IC28C out = A12', ['IC28.8', 'A12.1']),
 ('A9 into IC32E', ['IC32.11', 'A9.1']), ('IC32E out to IC32D in', ['IC32.10', 'IC32.9']),
 ('IC32D out = A27, IC27 pin 9', ['IC32.8', 'IC27.9', 'A27.1']), ('A10 to IC27 pin 10', ['IC27.10', 'A10.1']),
 # IC22, TR1
 ('IC22 outputs to TR1 pin 1', ['IC22.3', 'IC22.5', 'TR1.1']), ('TR1 pin 2 on +5V', ['TR1.2', '+5V']),
 ('TR1 pin 3 on GND', ['TR1.3', 'GND']), ('TR1 pin 4 to CR18', ['TR1.4', 'CR18.1']), ('CR18 to A32', ['CR18.2', 'A32.1']),
 # supplies of the timing parts
 ('VCC_TIM supplies IC28, IC31, IC33, IC36', ['IC28.14', 'IC31.14', 'IC33.14', 'IC36.14', 'VCC_TIM']),
 ('IC34, IC18, IC35 on +5V', ['IC34.14', 'IC18.14', 'IC35.14', '+5V']),
]
# inverter chains: (ic, in, out) per stage, the next stage's input must share the net with this output
DL1 = [('IC23', 1, 2), ('IC23', 13, 12), ('IC23', 3, 4), ('IC23', 11, 10), ('IC23', 5, 6), ('IC23', 9, 8),
       ('IC24', 1, 2), ('IC24', 13, 12), ('IC24', 3, 4), ('IC24', 11, 10), ('IC24', 5, 6), ('IC24', 9, 8)]
DL2 = [('IC17', 1, 2), ('IC17', 13, 12), ('IC17', 3, 4), ('IC17', 11, 10), ('IC17', 5, 6), ('IC17', 9, 8)]
DL3 = [('IC25', 1, 2), ('IC25', 13, 12), ('IC25', 3, 4), ('IC25', 11, 10), ('IC25', 5, 6), ('IC25', 9, 8),
       ('IC26', 1, 2), ('IC26', 13, 12), ('IC26', 3, 4), ('IC26', 11, 10), ('IC26', 5, 6), ('IC32', 1, 2)]
for name, dl, first, last in (('DL1', DL1, 'IC31.6', 'IC32.3'), ('DL2', DL2, 'IC18.6', 'A71.1'), ('DL3', DL3, 'IC36.6', 'IC29.1')):
    C.append((f'{name} stage 1 input from the monoflop', [first, f'{dl[0][0]}.{dl[0][1]}']))
    for k in range(len(dl) - 1):
        C.append((f'{name} stage {k+1} out -> stage {k+2} in', [f'{dl[k][0]}.{dl[k][2]}', f'{dl[k+1][0]}.{dl[k+1][1]}']))
    C.append((f'{name} stage {len(dl)} output', [f'{dl[-1][0]}.{dl[-1][2]}', last]))

fails = 0
for desc, pins in C:
    names = set()
    for p in pins:
        names.add(p if p in nets else pinnet.get(p, f'<{p} not in netlist>'))
    ok = len(names) == 1 and not next(iter(names)).startswith('<')
    fails += not ok
    net = next(iter(names))
    members = nets.get(net, [])
    shown = f'{len(members)} pins' if len(members) > 14 else ' '.join(members)
    print(f"{'OK  ' if ok else 'FAIL'} {desc}\n       {net if ok else names}: {shown if ok else ''}")
print(f'\n{len(C)} claims, {fails} failed')
print('\nPin functions from the schematic symbols:')
for ic, pins in (('IC34', range(1, 15)), ('IC29', range(1, 15)), ('IC31', range(1, 15)), ('IC18', [1, 3, 4, 5, 6]), ('IC1', [4, 5]), ('IC2', [4, 5]), ('IC22', range(1, 9)), ('CR18', [1, 2]), ('CR19', [1, 2]), ('CR17', [1, 2])):
    print(ic, ' '.join(f'{p}:{pinfunc.get(f"{ic}.{p}", "-")}' for p in pins))
