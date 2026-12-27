#!/usr/bin/env node
/*
check_sim_probe.js - runs the simulation of docs/sim_probe.html without a browser
and compares it with times added up by hand from the data sheet delays.

Usage: node tools/check_sim_probe.js [docs/sim_probe.html]

The expected values are written out as sums below, so they can be checked against
the data sheet tables without reading the simulator. This proves that the simulator
adds up what it is given, not that the board behaves this way.

Written by Claude (Anthropic) for the maintainer.
*/
'use strict';
const fs = require('fs');
const html = fs.readFileSync(process.argv[2] || 'docs/sim_probe.html', 'utf8');
const NL = JSON.parse(html.match(/<script id="netlist" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const engine = html.match(/\/\*ENGINE-START\*\/([\s\S]*?)\/\*ENGINE-END\*\//)[1];
const api = new Function(engine + '; return {build, simulate, currentPaths, limits, walkChain, findEdge, PROBE};')();

const net = c => NL.parts[c].pads['1'];          // net of a contact
/* change: function that edits the settings; levels: {A5:'H', A24:'L 100:H'}; nl: a changed netlist */
function run(levels, change, nl = NL) {
  const S = {corner:'typ', ovr:{}, res:{}, cap:{}, model:{}, wave:{}, sup:Object.assign({}, api.PROBE.supplies)};
  for (const [c, w] of Object.entries(levels || {})) S.wave[net(c)] = w;
  if (change) change(S);
  const C = api.build(nl, S), R = api.simulate(C, 4000), paths = api.currentPaths(C, R, nl), lim = api.limits(C, R);
  const t = (n, v, from) => { const e = api.findEdge(R, n, v, from || 0); return e ? e.t : null; };
  return {C, R, paths, lim, t, broken:lim.filter(l => !l.ok).map(l => l.what)};
}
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

console.log(bad ? `${bad} of ${count} FAILED` : `all ${count} OK`);
process.exit(bad ? 1 : 0);
