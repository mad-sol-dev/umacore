#!/usr/bin/env node
/*
check_sim_probe.js - runs the simulation of simulation/sim_probe.html without a browser
and compares it with times added up by hand from the data sheet delays.

Usage: node simulation/tools/check_sim_probe.js [simulation/sim_probe.html]

The expected values are written out as sums below, so they can be checked against
the data sheet tables without reading the simulator. This proves that the simulator
adds up what it is given, not that the board behaves this way.

First the driver board alone, with the level at A70 set by hand, then both boards joined at A1-A73,
with whole cycles: read a word and get it back, write a new one. What the cores do there is the
assumed core plane of the page (PROBE.plane), so these checks show that the logic closes the loop,
not that the real plane fits it.

The last part looks at simulation/interactive_model.html (in the same folder): it has to carry the
same netlists and engine (simulation/tools/share_engine.js), and the times it shows have to be those of
the simulation.

Written by Claude (Anthropic) for the maintainer.
*/
'use strict';
const fs = require('fs'), path = require('path');
const PAGE = process.argv[2] || 'simulation/sim_probe.html';
const html = fs.readFileSync(PAGE, 'utf8');
const read = id => JSON.parse(html.match(new RegExp(`<script id="${id}" type="application/json">([\\s\\S]*?)</script>`))[1]);
const NL = read('netlist'), CORE = read('netlist-core');
const engine = html.match(/\/\*ENGINE-START\*\/([\s\S]*?)\/\*ENGINE-END\*\//)[1];
const api = new Function(engine + '; return {build, simulate, currentPaths, limits, walkChain, findEdge, joinBoards, words, levelAt, PROBE};')();
const BOTH = api.joinBoards(NL, CORE);

const net = c => /^A\d+$/.test(c) ? NL.parts[c].pads['1'] : c;          // net of a contact
/* change: function that edits the settings; levels: {A5:'H', A24:'L 100:H'}, contacts or nets; nl: another netlist */
function run(levels, change, nl = NL) {
  const S = {corner:'typ', ovr:{}, res:{}, cap:{}, model:{}, wave:{}, sup:Object.assign({}, api.PROBE.supplies)};
  for (const [c, w] of Object.entries(levels || {})) S.wave[net(c)] = w;
  if (change) change(S);
  const C = api.build(nl, S), R = api.simulate(C, 4000), paths = api.currentPaths(C, R, nl), lim = api.limits(C, R);
  const t = (n, v, from) => { const e = api.findEdge(R, n, v, from || 0); return e ? e.t : null; };
  return {C, R, paths, lim, t, broken:lim.filter(l => !l.ok).map(l => l.what)};
}
const both = (levels, change) => run(levels, change, BOTH), mode = name => api.PROBE.modes.find(m => m.name === name).set;
let bad = 0, count = 0;
function expect(what, got, want) {
  const ok = got === want || (typeof got === 'number' && typeof want === 'number' && Math.abs(got - want) < 0.05);
  count++; if (!ok) bad++;
  const f = x => typeof x === 'number' ? +x.toFixed(2) : x;
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${what}: ${f(got)}${ok ? '' : ` (expected ${f(want)})`}`);
}
const Q34 = 'CYCLE_BUSY', Q31 = 'READ_PULSE', Q36 = 'WRITE_PULSE', TRIG36 = 'WRITE_START_N', END = 'DL3_TAP12', CLR = 'CYCLE_CLR_N';

/* ---- what is found in the netlist */
let r = run();
const chain = k => api.walkChain(r.C, NL, k).length;
expect('stages of delay lines 1, 2, 3', [chain('DL1'), chain('DL2'), chain('DL3')].join(' '), '13 6 12');
expect('ICs simulated', Object.values(r.C.parts).filter(p => p.kind === 'IC').length, Object.keys(NL.parts).filter(x => /^IC\d/.test(x)).length);
expect('parts left out without a reason', (r.C.audit.get('left out, no reason on file') || []).join(' '), '');
expect('nets with two drivers', [...r.C.nets.values()].filter(n => n.drv.length > 1).length, 0);
expect('inputs', r.C.stims.map(s => s.ref).join(' '), 'A4 A5 A6 A9 A10 A13 A14 A15 A16 A17 A18 A19 A20 A21 A22 A24 A70');
expect('IC33 pin 2, volts', r.C.nets.get('SUPPLY_SENSE').volt, 5 * 396 / (330 + 396));   // R25 nominal, R26 measured

/* ---- one full cycle, typical delays. Start edge on A24 at 100 ns. */
const tw31 = Math.LN2 * (2995 + 1241) * 100e-12 * 1e9;        // ln 2 * (R22 + R24) * C21; R22, R24 measured, C21 nominal
const tw36 = Math.LN2 * (2966 + 1210) * 100e-12 * 1e9;        // ln 2 * (R29 + R30) * C24; R29 measured, R30 and C24 nominal
const two = 8 + 12;                                           // two 7404 stages: tPHL 8 + tPLH 12
const w = 100 + 19;                                           // IC34, 74122 B->Q 19
expect('IC34 Q rises', r.t(Q34, 1), w);
expect('address held', r.t('LATCH_EN', 0), w + 8);            // IC28A, 7437 tPHL 8
const r1 = w + 8 + 5.9 + 35;                                  // IC30A, 74H00 tPLH 5.9; IC31, 74121 B->Q 35
expect('IC31 Q rises', r.t(Q31, 1), r1);
expect('IC31 pulse width', r.t(Q31, 0) - r.t(Q31, 1), tw31);
expect('READ_STROBE_N falls', r.t('READ_STROBE_N', 0), r1 + 8);         // IC28B, 7437 tPHL 8
expect('READ_STROBE_N rises', r.t('READ_STROBE_N', 1), r1 + tw31 + 13); // 7437 tPLH 13
expect('A7 rises, 12 stages', r.t('READ_PULSE_DLY', 1), r1 + 6 * two);
expect('S1 of IC1/IC7 falls', r.t('READ_STROBE_X_SRC_N', 0), r1 + 6 * two + 6.5);           // IC32B, 74H04 tPHL 6.5
expect('read switches on, Y', r.t('read:Y', 1), r1 + 8 + 35);                 // SN75325 source 35, sink 20
expect('read switches on, X', r.t('read:X', 1), r1 + 6 * two + 6.5 + 35);
expect('read switches off, X', r.t('read:X', 0), r1 + tw31 + 13 + 20);        // the sink goes off with READ_STROBE_N
const s11 = r1 + tw31 + 6 * 12 + 5 * 8;                       // falling edge of IC31: stage 11 rises
expect('IC36 trigger falls', r.t(TRIG36, 0), s11 + 6.2);      // IC29, 74H50 tPHL 6.2
const q = s11 + 6.2 + 45;                                     // IC36, 74121 A->Q 45
expect('IC36 Q rises', r.t(Q36, 1), q);
expect('IC36 pulse width', r.t(Q36, 0) - r.t(Q36, 1), tw36);
const tap = q + 2 * two;
expect('tap, stage 4, rises', r.t('DL3_TAP4', 1), tap);
expect('WRITE_STROBE_N falls', r.t('WRITE_STROBE_N', 0), tap + 27 + 8);                         // IC33, 7411 tPLH 27 max; IC28D, 7437 tPHL 8
expect('WRITE_STROBE_N rises', r.t('WRITE_STROBE_N', 1), q + tw36 + 19 + 13);                   // 7411 tPHL 19 max, 7437 tPLH 13
expect('write switches on, X', r.t('write:X', 1), tap + 27 + 8 + 35);
expect('write switches off, Y', r.t('write:Y', 0), q + tw36 + 19 + 13 + 20);
expect('delay line 3, stage 12 rises', r.t(END, 1), q + 5 * two + 8 + 6);           // stage 12 is a 74H04, tPLH 6
const y = q + tw36 + 6 * 12 + 5 * 8 + 6.5 + 6.8;              // stage 12 falls, IC29 pin 8 rises: 74H50 tPLH 6.8
expect('IC29 pin 8 rises', r.t('CYCLE_END', 1), y);
expect('clear falls', r.t(CLR, 0), y + 6.5);                  // IC35C, 74H04 tPHL 6.5
expect('IC34 Q falls', r.t(Q34, 0), y + 6.5 + 18);            // 74122 clear->Q 18
expect('address free again', r.t('LATCH_EN', 1), y + 6.5 + 18 + 13);
/* clear pulse: output of IC29 as 3.4 V behind 3.4 V / 70 mA, in parallel with R23 (338 to +5V, measured), into C22 (452.6 pF, measured) and R27 (130) */
const Ro = 3.4 / 0.070, Rs = Ro * 338 / (Ro + 338), Vs = (3.4 * 338 + 5 * Ro) / (Ro + 338), V0 = (Vs - 0.2) * 130 / (130 + Rs);
const tw22 = (130 + Rs) * 452.6e-12 * Math.log(V0 / 1.5) * 1e9;
expect('clear pulse', r.t(CLR, 1) - r.t(CLR, 0), tw22 + 6 - 6.5);                   // 74H04 tPLH 6, tPHL 6.5
expect('data sheet limits broken', r.broken.length, 0);

/* ---- maximum delays: end of the cycle */
let m = run({}, S => { S.corner = 'max'; });
expect('maximum delays: address free again', m.t('LATCH_EN', 1),
  100 + 28 + 15 + 10 + 55 + tw31 + 6 * 22 + 5 * 15 + 11 + 70 + tw36 + 6 * 22 + 5 * 15 + 10 + 11 + 10 + 27 + 22);
expect('maximum delays: data sheet limits broken', m.broken.length, 0);

/* ---- cycle types */
m = run({A5:'H', A9:'L'});
expect('A5 high, A9 low: read only', [m.t('READ_STROBE_N', 0) != null, m.t('WRITE_STROBE_N', 0) != null].join(), 'true,false');
expect('  window ends by the clear', m.t(Q34, 0), r1 + tw31 + 6 * 12 + 5 * 8 + 6.2 + 6.8 + 6.5 + 18);   // stage 11, IC27D 74H00, IC29, IC35, IC34
m = run({A6:'H', A9:'L'});
expect('A6 high, A9 low: write only', [m.t('READ_STROBE_N', 0) != null, m.t('WRITE_STROBE_N', 0) != null].join(), 'false,true');
m = run({A9:'L'});
expect('A5, A6, A9 low: read and write overlap', m.broken.filter(x => /pause between read and write/.test(x)).length, 2);
m = run({A6:'H'});
const tw34 = 0.32 * 47.5 * (100 + 45 / (0.32 * 5 * (1 + 0.7 / 5))) * (1 + 0.7 / 47.5);   // R28, C23; stray from the 45 ns at Cext 0, 5 kOhm
expect('A6 high, A9 and A10 high: no pulse at all', [m.t('READ_STROBE_N', 0), m.t('WRITE_STROBE_N', 0)].join(), ',');
expect('  window ends by the pulse of IC34 itself', m.t(Q34, 0), w + tw34);
expect('A5 and A6 high: does not start', run({A5:'H', A6:'H'}).t(Q34, 1), null);
expect('A4 low: does not start', run({A4:'L'}).t(Q34, 1), null);
m = run({A24:'L 100:H'});
expect('A24 stays high: starts again by itself', m.t(Q34, 1, 200), y + tw22 + 6 + 19);
expect('  and is reported', m.broken.length, 1);
m = run({A24:'L 100:H 200:L 400:H 500:L'});
expect('second start edge during the cycle is ignored', m.t(Q34, 0), y + 6.5 + 18);

/* ---- addresses: every line and group of both axes, each with a read and a write path */
const bits = {X:{L:['A13', 'A15', 'A16'], G:['A18', 'A17']}, Y:{L:['A19', 'A20', 'A14'], G:['A22', 'A21']}};
const seen = {X:new Set(), Y:new Set()}, wrong = [];
for (let a = 0; a < 32; a++) {
  const lv = {}, L = a & 7, G = a >> 3;
  for (const ax of ['X', 'Y']) { bits[ax].L.forEach((c, i) => { lv[c] = (L >> i) & 1 ? 'H' : 'L'; }); bits[ax].G.forEach((c, i) => { lv[c] = (G >> i) & 1 ? 'H' : 'L'; }); }
  const p = run(lv).paths;
  for (const ax of ['X', 'Y']) {
    const rd = p.filter(x => x.axis === ax && x.dir === 'read'), wr = p.filter(x => x.axis === ax && x.dir === 'write');
    const ok = rd.length === 1 && wr.length === 1 && rd[0].line.no === L && rd[0].group.no === G && wr[0].line.no === L && wr[0].group.no === G && rd[0].to.c.ref === wr[0].from.c.ref;
    if (!ok) wrong.push(`${ax}/${L}/${G}`); else seen[ax].add(rd[0].from.c.ref + rd[0].to.c.ref);
  }
}
expect('addresses without exactly one read and one write path on their line and group', wrong.join(' '), '');
expect('different paths per axis', `${seen.X.size} ${seen.Y.size}`, '32 32');
m = run({A13:'L 10:H'});                         // latch open: 7475 D->Q 16; 7442 output 0 needs the input low (2 levels), output 1 high (3 levels)
expect('address before the start: decoder output 0 goes off', m.t('X_LINE0_SEL_N', 1), 10 + 16 + 10);
expect('address before the start: decoder output 1 goes on', m.t('X_LINE1_SEL_N', 0), 10 + 16 + 17);
m = run({A13:'L 400:H 900:L', A22:'L 300:H'});
expect('address changed during the cycle: still one path per axis and direction', m.paths.length, 4);
m = run({A13:'L 115:H'});
expect('address changed 12 ns before the latch closes: reported', m.broken.join(), 'IC20: address stable before the latch closes');

/* ---- changed parts */
m = run({}, S => { S.model.IC33 = '74H11'; });
expect('IC33 as 74H11: WRITE_STROBE_N falls', m.t('WRITE_STROBE_N', 0), tap + 7.6 + 8);
expect('IC33 as 74H11: WRITE_STROBE_N rises', m.t('WRITE_STROBE_N', 1), q + tw36 + 8.8 + 13);
m = run({}, S => { S.sup['+5V'] = 3.5; });
expect('+5V at 3.5 V: IC33 pin 2 undefined', m.C.nets.get('SUPPLY_SENSE').v, 'X');
expect('+5V at 3.5 V: no valid WRITE_STROBE_N', m.t('WRITE_STROBE_N', 0), null);
m = run({}, S => { S.res.R27 = 60; });
expect('R27 at 60 ohm: clear pulse too short is reported', m.broken.join(), 'IC34: clear pulse long enough');

/* ---- wiring before the second factory change: IC30 pins 2 and 5 on Q̄ of IC34 instead of IC28 pin 3 */
const old = JSON.parse(JSON.stringify(NL));
for (const p of ['2', '5']) old.parts.IC30.pads[p] = old.parts.IC34.pads['6'];
m = run({}, null, old);
expect('original wiring at IC30: READ_STROBE_N falls', m.t('READ_STROBE_N', 0), 100 + 27 + 5.9 + 35 + 8);   // IC34 B to Q̄, IC30, IC31 B to Q, IC28B
expect('  same end of the cycle as today', m.t(Q34, 0), r.t(Q34, 0));
m = run({}, S => { S.corner = 'max'; }, old);
expect('  with maximum delays READ_STROBE_N falls', m.t('READ_STROBE_N', 0), 100 + 36 + 10 + 55 + 15);      // today 223
expect('  data sheet limits broken', m.broken.length, 0);

/* ---- both boards joined: what is found in the netlists */
const j = both();
{
  const real = n => n && !/^unconnected-/.test(n), k = [...Array(73)].map((_, i) => `A${i + 1}`), ends = k.map(c => [NL, CORE].map(b => b.parts[c] ? b.parts[c].pads['1'] : null)), at = c => (BOTH.parts[c] || {pads:{}}).pads['1'];
  expect('contacts without a net on one of the boards', k.filter((c, i) => !ends[i].every(real)).join(' '), 'A8 A11 A28 A30 A33');
  expect('contacts joined', k.filter(c => at(c) === at('C:' + c)).length, 72);     // A30 has no net on the core board
  /* two nets that differ on both boards are never one net afterwards */
  const seen = new Map(), mixed = [];
  for (const c of k) { const n = at(c), d = NL.parts[c].pads['1']; if (seen.has(n) && seen.get(n) !== d && real(d) && real(seen.get(n))) mixed.push(c); if (real(d)) seen.set(n, d); }
  expect('contacts joined with another net of the driver board', mixed.join(' ') + BOTH.checks.map(c => c.text).join(' '), '');
}
expect('both boards: ICs not simulated', Object.keys(BOTH.parts).filter(x => /^(C:)?IC\d/.test(x) && !(j.C.parts[x] && j.C.parts[x].kind === 'IC')).join(' '), 'C:IC31');
expect('both boards: parts left out without a reason', (j.C.audit.get('left out, no reason on file') || []).join(' '), '');
expect('both boards: nets with two drivers', [...j.C.nets.values()].filter(n => n.drv.length > 1).map(n => n.name + (n.parallel ? ', same function' : '')).join(' '), 'CLR_N, same function');
expect('both boards: inputs at the card edge', j.C.stims.map(s => s.net).sort().join(' '),
  'ADDR_X_G0 ADDR_X_G1 ADDR_X_L0 ADDR_X_L1 ADDR_X_L2 ADDR_Y_G0 ADDR_Y_G1 ADDR_Y_L0 ADDR_Y_L1 ADDR_Y_L2 CYCLE_START DATA_FROM_EDGE DIN0 DIN1 DIN2 DIN3 DIN4 DIN5 DIN6 DIN7 DIN8 DIN9 MODULE_SEL READ_EN_N SEQ_A SEQ_B WRITE_EN_N');
expect('stages of the delay line of the strobe', api.walkChain(j.C, BOTH, 'DL4').length, 6);
expect('threshold of all sense amplifiers', j.C.W.filter(w => /^Threshold/.test(w.text)).map(w => w.text.match(/(C:IC\d+)/g).length + ' ICs, ' + w.text.match(/([\d.]+) mV/)[0]).join('; '), `5 ICs, ${(1000 * 4.7 * 10 / 3330).toFixed(1)} mV`);   // R14/R15, R16/R17, R18/R19 at VCC_TIM 4.7 V
{ /* the diode matrices are not part of the simulation, only their connections are looked at: the source switch of a group leads through a common
     anode array, its sink switch through a common cathode array to the same eight wires, and each of the 32 wires belongs to one group */
  const wrong = [], arrays = Object.entries(CORE.parts).filter(([r]) => /^CL-[XY]\d/.test(r)).map(([, p]) => p);
  for (const ax of ['X', 'Y']) {
    const wires = new Set();
    for (let g = 0; g < 4; g++) {
      const ends = j.C.gates.filter(x => x.key === 'SN75325' && x.real.startsWith(`${ax}_GRP${g}`)).map(x => {
        const a = arrays.filter(p => p.pads['1'] === x.real && (x.sw === 'source' ? /CommonA/ : /CommonK/).test(p.value));
        return a.length === 1 ? Object.entries(a[0].pads).filter(([p]) => p !== '1').map(([, n]) => n).sort().join() : 'none';
      });
      if (ends.length !== 2 || ends[0] !== ends[1] || ends[0].split(',').length !== 8) wrong.push(`${ax}${g}`);
      ends[0].split(',').forEach(n => wires.add(n));
    }
    if (wires.size !== 32) wrong.push(`${ax}: ${wires.size} wires`);
  }
  expect('diode matrices: groups whose two switches do not reach the same eight wires', wrong.join(' '), '');
}

/* ---- joining changes nothing on the driver board */
{
  const diff = [], text = h => h.map(x => `${x.t.toFixed(3)}:${x.v}`).join(' ');
  for (const corner of ['typ', 'max']) for (const m of api.PROBE.modes) {
    const c = S => { S.corner = corner; }, a = run(Object.assign({}, m.set, {A70:m.set.DATA_FROM_EDGE}), c), b = both(m.set, c);
    for (const [n, h] of a.R.hist) if (!isIn(a, n) && text(h) !== text(b.R.hist.get(n) || [])) diff.push(`${m.name}/${corner}/${n}`);
  }
  function isIn(r, n) { const x = r.C.nets.get(n); return x && x.role === 'stim'; }
  expect('nets of the driver board that differ with the core board on it', diff.slice(0, 4).join(' '), '');
}

/* ---- core board, reading: typical delays, bit 9 holds a 1, bit 8 a 0 */
const a7 = r1 + 6 * two, tw5 = Math.LN2 * (1000 + 829.1) * 47e-12 * 1e9;   // A7; ln 2 * (R12 + R13) * C3; R13 measured, R12 nominal, C3 from its marking
const st1 = a7 + 40 + tw5 + 6.3 + 6, st0 = a7 + 35 + tw5 + 3 * two + 5.9 + 6.5;     // Q̄ (B->Q̄ 40) ends, IC3C 74H10, IC2E 74H04; Q (B->Q 35) ends, six 7404, the same two gates
expect('strobe rises', j.t('STROBE', 1), st1);
expect('strobe falls', j.t('STROBE', 0), st0);
expect('  Q after the delay line is up before Q̄ ends', a7 + 35 + 3 * two < a7 + 40 + tw5, true);
expect('sense amplifier, bit 9', j.t('SENSE9', 1), st1 + 15);                     // SN7524, strobe 15
expect('  ends with the strobe', j.t('SENSE9', 0), st0 + 20);                       // strobe 20
expect('  or with the signal, if that ends first', both({}, S => { S.plane = {flip:100}; }).t('SENSE9', 0), r1 + 6 * two + 6.5 + 35 + 100 + 20);   // input 20
expect('set of the flip-flop, bit 9', j.t('SET9_N', 0), st1 + 15 + 6.5);          // 74H04 tPHL 6.5
expect('register, bit 9', j.t('REG9', 1), st1 + 15 + 6.5 + 20);                   // 74H74 preset->Q 20 max
expect('data output, bit 9', j.t('DOUT9', 1), st1 + 15 + 6.5 + 30 + 10);          // preset->Q̄ 30 max, 74H01 tPLH 10
expect('register, bit 8, stays low', j.t('REG8', 1), null);
const en = w + 8;                                                                 // LATCH_EN falls
expect('clear released', j.t('CLR_N', 1), en + 5.9 + 6.5 + 5.9);                  // IC30A 74H00, IC2B 74H04, IC1A 74H00
const free = y + 6.5 + 18 + 13;                                                   // LATCH_EN rises
expect('clear comes back', j.t('CLR_N', 0), free + 6.2 + 6 + 6.2);
expect('clock at the end of the cycle', j.t('CLK', 1), free + 6.2 + 5.9);         // IC30B, IC1C
const tw18 = Math.LN2 * 1830 * 99.3e-12 * 1e9;                                    // R33, C16, both measured
expect('data valid falls', j.t('DATA_VALID_N', 0), a7 + 40 + tw18 + 6.2);         // IC18 Q̄, IC1B
expect('data valid rises', j.t('DATA_VALID_N', 1), a7 + 35 + tw18 + 3 * two + 5.9);
/* writing back */
const inhOn = q + 5 + 5.9 + 8, inhOff = q + tw36 + 4 * 12 + 3 * 8 + 6.2 + 13;     // IC36 Q̄ 50 instead of 45, IC27A 74H00, IC28C 7437; stage 7 of delay line 3 at the end
const drv = b => j.C.plane.bits.find(c => c.b === b).inh[0];
expect('inhibit driver of bit 8 on', j.t(drv(8), 1), inhOn + 16);                 // SN75453
expect('inhibit driver of bit 8 off', j.t(drv(8), 0), inhOff + 18);
expect('inhibit driver of bit 9 stays off', j.t(drv(9), 1), null);
/* the assumed core plane: signal 40 ns, switched 150 ns after both currents are on */
expect('sense signal of bit 9', [j.t('sense:9', 1), j.t('sense:9', 0)].map(t => t.toFixed(1)).join(), [40, 150].map(d => (r1 + 6 * two + 6.5 + 35 + d).toFixed(1)).join());
expect('core of bit 9 is 0, then 1 again', [j.t('core:9', 0), j.t('core:9', 1)].map(t => t.toFixed(1)).join(), [r1 + 6 * two + 6.5 + 35 + 150, tap + 27 + 8 + 35 + 150].map(t => t.toFixed(1)).join());

/* ---- core board, a new word: the enables fall 40 ns before the start edge */
m = both(mode('write a new word'));
const ck = 60 + 6 + 6.2 + 5.9;                                                    // IC35 74H04, IC30B 74H00, IC1C 74H00
expect('new word: clock of the register', m.t('CLK', 1), ck);
expect('new word: register bit 8 rises, bit 9 falls', [m.t('REG8', 1), m.t('REG9', 0)].map(t => t.toFixed(1)).join(), [ck + 8.5, ck + 13].map(t => t.toFixed(1)).join());   // 74H74 clock->Q
expect('new word: clock ends', m.t('CLK', 0), en + 5.9 + 6.5 + 5.9 + 6.2);        // IC30A, IC2B, IC3A, IC1C
expect('new word: no strobe, no data valid pulse', [m.t('STROBE', 1), m.t('DATA_VALID_N', 0)].join(), ',');

/* ---- whole cycles: word before, word at the data inputs, data outputs, word afterwards */
const cycle = (name, word, din, change, extra) => { const r = both(Object.assign({}, mode(name), extra), S => { S.word = word; S.din = din; if (change) change(S); }); return Object.assign(api.words(r.C, r.R), {r}); };
const WORDS = ['0000000000', '1111111111', '1011001110', '0101010101', ...[...Array(10)].map((_, i) => (1 << i).toString(2).padStart(10, '0'))], not = w => [...w].map(c => c === '1' ? '0' : '1').join('');
const or = (a, b) => [...a].map((c, i) => c === '1' || b[i] === '1' ? '1' : '0').join('');
const fails = f => WORDS.filter(w => { const x = f(w); return x.r.broken.length || x.bad; }).join(' ');
expect('read and write back: words that do not come back', fails(w => { const x = cycle('read and write back', w, not(w)); x.bad = x.after !== w || x.out !== w; return x; }), '');
expect('write a new word: words that do not arrive', fails(w => { const x = cycle('write a new word', not(w), w); x.bad = x.after !== w || x.out !== null; return x; }) + fails(w => { const x = cycle('write a new word', w, w); x.bad = x.after !== w; return x; }), '');
expect('read only: words not at the outputs, or cores not cleared', fails(w => { const x = cycle('read only', w, w); x.bad = x.out !== w || x.after !== '0000000000'; return x; }), '');
expect('write only: only adds ones', fails(w => { const x = cycle('write only', '0011001100', w); x.bad = x.after !== or('0011001100', w); return x; }), '');
{
  const x = ['read and write back', 'write a new word'].map(n => cycle(n, '1011001110', '0110100101', null, {MODULE_SEL:'L'})), quiet = r => [['plane:read', 1], ['plane:write', 1], ['STROBE', 1], ['INHIBIT_EN_N', 0], ['DATA_VALID_N', 0]].every(([n, v]) => r.t(n, v) === null);
  expect('MODULE_SEL low: nothing happens, outputs released', x.map(c => [c.after, quiet(c.r), [...Array(10)].map((_, b) => api.levelAt(c.r.R, 'DOUT' + b, 3999)).join('')].join(' ')).join(', '), Array(2).fill('1011001110 true 1111111111').join(', '));
}
{
  const START2 = 'L 100:H 200:L 1400:H 1500:L', later = t => `L 100:H 200:L ${t}:H ${t + 100}:L`;
  const x = cycle('write a new word', '1011001110', '0110100101', null, {CYCLE_START:START2, DATA_FROM_EDGE:'H 1200:L'});
  expect('write a word, then read it: outputs and cores', [x.out, x.after, x.r.broken.length].join(' '), '0110100101 0110100101 0');
  const seq = (start, enable) => cycle('read and write back', '1011001110', '0110100101', null, {CYCLE_START:start, WRITE_EN_N:enable, READ_EN_N:enable, DATA_FROM_EDGE:'L 1200:H'});
  expect('write after a read, enables stay low: only zeros', seq(START2, 'L').after, '0000000000');
  /* READ_EN_N going high at rest starts IC31, and the monoflops run through once with the strobes blocked: the next start has to wait for that */
  const ok = seq(later(2150), 'L 1150:H 2110:L'), soon = seq(later(1550), 'L 1150:H 1510:L');
  expect('write after a read, enables high in between, start 1000 ns later: the new word', [ok.after, ok.r.broken.length].join(' '), '0110100101 0');
  expect('  IC31 runs by itself when READ_EN_N goes high', ok.r.t(Q31, 1, 1100), 1150 + 6.5 + 5.9 + 35);     // IC35A 74H04, IC30A 74H00, IC31 B->Q
  expect('  without a current', api.levelAt(ok.r.R, 'plane:read', 1400) + ok.r.R.hist.get('plane:read').filter(x => x.v === 1).length, 2);
  expect('  start 400 ns later: read and write overlap, reported', [soon.after, soon.r.broken.filter(x => /pause between read and write/.test(x)).length].join(' '), '?????????? 2');
}

/* ---- what has to be reported */
const WEAK = 'X and Y read current together, long enough to switch a core', LATE = 'Strobe during the sense signal, long enough for the sense amplifier', SUP = 'Strobe while IC22 drives TR1, which makes the negative supply of the sense amplifiers';
m = both({}, S => { S.corner = 'max'; });
const a7x = 100 + 28 + 15 + 10 + 55 + 6 * 37;                                     // maximum delays: a pair of 7404 stages 37
expect('maximum delays: strobe rises only when Q has passed the delay line', m.t('STROBE', 1), a7x + 55 + 3 * 37 + 10 + 10);
expect('maximum delays: read current off, X', m.t('read:X', 0), 100 + 28 + 15 + 10 + 55 + tw31 + 22 + 45);
expect('maximum delays: strobe too late, reported', m.broken.sort().join('; '), [WEAK, LATE, SUP].sort().join('; '));
{
  let x = cycle('read and write back', '1011001110', '0', S => { S.cap['C:C3'] = 150; S.din = null; });
  expect('C3 of the core board at 150 pF: strobe after the signal, the word is lost', [x.out, x.after, x.r.broken.includes(LATE)].join(' '), '0000000000 0000000000 true');
  x = cycle('read and write back', '1011001110', '0110100101', S => { S.plane = {flip:240}; });
  expect('cores that need 240 ns: undefined and reported', [x.after, x.r.broken.includes(WEAK)].join(' '), '?0??00???0 true');
  x = cycle('both at once', '1011001110', '0110100101');
  expect('read and write current at once: undefined', x.after, '??????????');
  x = cycle('write a new word', '1011001110', '0110100101', null, {WRITE_EN_N:'L', READ_EN_N:'L'});
  expect('new word without a falling enable: the register never got one', x.after.includes('?'), true);
  x = cycle('write a new word', '1011001110', '0110100101', null, {DIN9:'L 70:H'});
  expect('data input changed 8 ns before the clock: reported', x.r.broken.join(), 'Register: data stable before the clock');
}

/* ---- the interactive model shows the same run */
const model = fs.readFileSync(path.join(path.dirname(PAGE), 'interactive_model.html'), 'utf8');
const block = (s, a, b) => s.slice(s.indexOf(a) + a.length, s.indexOf(b, s.indexOf(a)));
const NETBLOCK = id => [`<script id="${id}" type="application/json">`, '</script>'], ENGBLOCK = ['/*ENGINE-START*/', '/*ENGINE-END*/'];
expect('model: same netlists as the simulation page', ['netlist', 'netlist-core'].map(id => block(model, ...NETBLOCK(id)) === block(html, ...NETBLOCK(id))).join(), 'true,true');
expect('model: same engine as the simulation page', block(model, ...ENGBLOCK) === block(html, ...ENGBLOCK), true);
const view = new Function(block(model, ...ENGBLOCK) + block(model, '/*VIEW-START*/', '/*VIEW-END*/') + '; return {cycle, PIN, PINC, INP, WAVE, TAP, T0, LOWACT};')();
const show = (set, inp) => view.cycle(BOTH, Object.assign({x:13, y:22, bit:9, tap:4, corner:'typ', cap:{}}, set, {in:Object.assign({A4:'H', A24:'P', A5:'L', A6:'L', A9:'H', A10:'H', P64:'L', V5:'ok'}, inp)}));
/* a cycle type of the simulation page as the buttons of the model */
const buttons = set => Object.fromEntries(Object.entries(set).map(([n, w]) => [Object.keys(view.INP).find(k => view.INP[k] === n), w === view.WAVE.F ? 'F' : w]));
const spans = (a, v = 1) => { const s = []; a.forEach((x, i) => { if (x === v && a[i - 1] !== v) s.push([i + view.T0, null]); if (x !== v && a[i - 1] === v) s[s.length - 1][1] = i + view.T0; }); return s.map(x => x.join('-')).join(' ') || 'never'; };
const simSpans = (R, n, v) => { const h = R.hist.get(n) || [], s = []; h.forEach((x, i) => { if (x.v === v) s.push([x.ev ? Math.round(x.t - 100) : view.T0, h[i + 1] ? Math.round(h[i + 1].t - 100) : null]); }); return s.map(x => x.join('-')).join(' ') || 'never'; };
for (const corner of ['typ', 'max']) for (const mode of api.PROBE.modes) for (const bit of [9, 8]) {
  const W = {word:'1101100011', din:'1010001010'}, r = both(mode.set, S => { Object.assign(S, W, {corner}); }), s = show(Object.assign({corner, bit}, W), buttons(mode.set)), diff = [];
  const same = (k, a, b) => { if (a !== b) diff.push(`${k} ${a}, simulation ${b}`); };
  const ALL = Object.assign({}, view.PIN, view.PINC), inh = r.C.plane.bits.find(c => c.b === bit).inh[0];
  for (const k in ALL) { const [ref, pin] = ALL[k].split('.'); same(k, spans(s[k]), simSpans(r.R, BOTH.parts[ref].pads[pin], view.LOWACT.includes(k) ? 0 : 1)); }
  for (const [k, n] of [['core', `core:${bit}`], ['sense', `sense:${bit}`], ['reg', `REG${bit}`], ['inh', inh]]) for (const [v, x] of [[1, 1], [9, 'X']]) same(`${k} of bit ${bit}`, spans(s[k], v), simSpans(r.R, n, x));
  same('words', JSON.stringify(s.words), JSON.stringify(api.words(r.C, r.R)));
  if (mode.name !== 'both at once') for (const ax of ['X', 'Y']) for (const [d, v] of [['read', 1], ['write', -1]]) same(`${d} ${ax}`, spans(s['i' + ax.toLowerCase()], v), simSpans(r.R, `${d}:${ax}`, 1));
  expect(`model, ${mode.name}, ${corner}, bit ${bit}: times as in the simulation`, diff.join('; '), '');
}
const v0 = show({}, {}), v1 = show({}, buttons(mode('read only'))), v2 = show({}, buttons(mode('write only'))), freed = s => +spans(s.le).split('-')[1];
expect('model: address free again in a full cycle, read only, write only', [v0, v1, v2].map(freed).join(' '), [y + 6.5 + 18 + 13, r1 + tw31 + 6 * 12 + 5 * 8 + 6.2 + 6.8 + 6.5 + 18 + 13, 100 + 19 + 8 + 6.2 + 5.9 + 45 + tw36 + 6 * 12 + 5 * 8 + 6.2 + 6.8 + 6.5 + 18 + 13].map(t => Math.round(t - 100)).join(' '));
{
  const wrong = [];
  for (const [d, c, mono] of [['d1', 'c1', 'q31'], ['d2', 'c2', 'q18'], ['d3', 'c3', 'q36']]) v0[d].forEach(([a, b], k) => {
    const m = spans(v0[mono]).split('-'), s = spans(v0[c][k + 1]).split('-');
    if (Math.abs(s[0] - m[0] - a) > 1 || Math.abs(s[1] - m[1] - b) > 1) wrong.push(`${c}.${k + 1}`);
  });
  expect('model: delays shown at the stages fit the traces', wrong.join(' '), '');
  expect('model: write strobe after IC36 as shown', Math.abs(+spans(v0.sa).split('-')[0] - spans(v0.q36).split('-')[0] - v0.toWrite) <= 1, true);
}
{ /* every setting of the buttons: no undefined level among the signals shown, the model could not draw it */
  const bad = [], lv = ['L', 'H'], en = ['L', 'F', 'H'], pins = [...Object.values(view.PIN), ...Object.values(view.PINC)].map(p => { const [ref, pin] = p.split('.'); return BOTH.parts[ref].pads[pin]; });
  for (const A4 of lv) for (const A5 of en) for (const A6 of en) for (const A9 of lv) for (const A10 of lv) for (const P64 of lv) for (const A24 of ['P', 'L']) for (const V5 of ['ok', 'low']) {
    const inp = {A4, A5, A6, A9, A10, P64, A24, V5}, s = show({}, inp);
    if (pins.some(n => s.R.hist.get(n).some(h => h.v === 'X'))) bad.push(JSON.stringify(inp));
  }
  expect('model: no undefined level in any setting of the inputs', bad.slice(0, 3).join(' '), '');
}
{ /* the switch chips named in the diagram: groups IC1/IC7 and IC6/IC12, lines 0-3 IC3/IC9 and IC5/IC11, lines 4-7 IC2/IC8 and IC4/IC10 */
  const bad = [], chips = {X:['IC1 IC7', 'IC3 IC9', 'IC2 IC8'], Y:['IC6 IC12', 'IC5 IC11', 'IC4 IC10']};
  for (let a = 0; a < 32; a++) for (const p of show({x:a, y:a}, {}).paths) {
    const has = (s, g) => s.split(' ').includes(g.g.ref), [g, lo, hi] = chips[p.axis];
    if (p.group.no !== a >> 3 || p.line.no !== (a & 7) || !has(g, p.group) || !has((a & 7) < 4 ? lo : hi, p.line)) bad.push(`${p.axis}${a}`);
  }
  expect('model: the switches in the diagram belong to the address', bad.join(' '), '');
}
{ /* the original wiring at IC33: 60 ns less write current, see "What the factory changes did" */
  const len = s => { const [a, b] = spans(s.ix, -1).split('-'); return b - a; };
  expect('model: write switches on, with the wire and with the original track', [len(v0), len(show({tap:10}, {}))].join(' '), [q + tw36 + 19 + 13 + 20 - tap - 27 - 8 - 35, q + tw36 + 19 + 13 + 20 - tap - 3 * two - 27 - 8 - 35].map(Math.round).join(' '));
}
{ /* names and pins of the signals sent to the page of the nets, on both boards */
  const pins = JSON.parse(fs.readFileSync(path.join(path.dirname(PAGE), '../docs/net_highlight/signal_pins.json'), 'utf8')), wrong = [];
  const at = p => { const [ref, pin] = p.split('.'); return BOTH.parts[ref] && BOTH.parts[ref].pads[pin]; }, ALL = Object.assign({}, view.PIN, view.PINC);
  const BIT = {sense:b => [`S${b}_A`, `S${b}_B`], amp:b => [`SENSE${b}`], set:b => [`SET${b}_N`], reg:b => [`REG${b}`, `REG${b}_N`], dout:b => [`DOUT${b}`], inh:b => [`I${b}+`, `I${b}-`, `I${b}_DRV`]};
  for (const k in pins) {
    if (k[0] === '_' || k === 'a32' || /^[XY]\./.test(k)) continue;      // A32 hangs on TR1, the model shows its driver IC22; X, Y: drive currents, below
    const got = pins[k].pins.map(at), stage = k.match(/^c(\d)\.(\d+)$/), bit = k.match(/^([a-z]+)\.(\d)$/);
    const want = stage ? [(api.walkChain(v0.C, BOTH, 'DL' + stage[1])[stage[2] - 1] || {}).net] : bit ? BIT[bit[1]](bit[2]) : [ALL[k] && at(ALL[k])];
    if (!got[0] || got[0] !== want[0] || !bit && k !== 'm5' && got.length > 1 || bit && got.some(n => !want.includes(n))) wrong.push(k);
  }
  expect('model: signals on the pins of signal_pins.json', wrong.join(' '), '');
  expect('model: signals of the bits without a pin in signal_pins.json, or the other way round', [...Object.keys(v0.bits).filter(k => !pins[k]), ...Object.keys(pins).filter(k => /^[a-z]+\.\d$/.test(k) && !v0.bits[k])].join(' '), '');
  /* the way of the drive current, for every address: contact of the line, contact of the group, and the wire end between them, which hangs on the two bars of its group */
  const off = [], ends = {X:new Set(), Y:new Set()}, used = new Set();
  for (let a = 0; a < 32; a++) {
    const s = show({x:a, y:a}, {}), keys = Object.keys(s.cur);
    keys.forEach(k => used.add(k));
    for (const p of s.paths) {
      const rd = p.dir === 'read', l = p.line.no, g = p.group.no, v = rd ? 1 : -1, wire = pins[`${p.axis}.wire.${l}.${g}`], bar = p.group.g.real;
      const has = (k, n) => pins[k] && at(pins[k].pins[0]) === n && spans(s.cur[k], v) === spans(s['i' + p.axis.toLowerCase()], v);
      const onBar = wire && wire.pins.map(at).some(n => Object.entries(BOTH.parts).some(([r, q]) => /^C:CL-[XY]\d/.test(r) && q.pads['1'] === bar && Object.values(q.pads).includes(n)));
      if (!has(`${p.axis}.line.${l}`, `${p.axis}_LINE${l}`) || !has(`${p.axis}.${rd ? 'src' : 'snk'}.${g}`, bar) || !rd && !has(`${p.axis}.lsrc.${l}`, p.line.g.real) || !onBar) off.push(`${p.axis}${a} ${p.dir}`);
      if (wire) ends[p.axis].add(wire.pins[0]);
    }
  }
  expect('model: way of the drive current not on the nets of its switches', off.join(' '), '');
  expect('model: wire ends used, X and Y', `${ends.X.size} ${ends.Y.size}`, '32 32');
  expect('model: drive currents without a pin, or the other way round', [...[...used].filter(k => !pins[k]), ...Object.keys(pins).filter(k => /^[XY]\./.test(k) && !used.has(k))].join(' '), '');
}

console.log(bad ? `${bad} of ${count} FAILED` : `all ${count} OK`);
process.exit(bad ? 1 : 0);
