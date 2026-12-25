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
const api = new Function(engine + '; return {build, simulate, walkChain, findEdge, PROBE};')();

const Q = 'Net-(IC33-Pad11)', TRIG = '/Net-(IC29-Pad6)';
function run(change) {
  const S = {corner:'typ', ovr:{}, res:{}, cap:{}, model:{}, wave:{}, sup:Object.assign({}, api.PROBE.supplies)};
  if (change) change(S);
  const C = api.build(NL, S), chain = api.walkChain(C, NL), R = api.simulate(C, 1e6);
  const t = (net, v) => { const e = api.findEdge(R, net, v, 0); return e ? e.t : null; };
  return {C, chain, t};
}
let bad = 0;
function expect(what, got, want) {
  const ok = got === want || (got != null && want != null && Math.abs(got - want) < 0.05);
  if (!ok) bad++;
  const f = x => typeof x === 'number' ? +x.toFixed(2) : x;
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${what}: ${f(got)}${ok ? '' : ` (expected ${f(want)})`}`);
}

// tw = ln 2 * (R29 + R30) * C24, values as in KiCad: 2.9k + 1.21k, 100 pF
const tw = Math.LN2 * (2900 + 1210) * 100e-12 * 1e9;
let r = run();
expect('delay line 3, stages found in the netlist', r.chain.length, 12);
expect('IC36 pulse width', r.t(Q, 0) - r.t(Q, 1), tw);
const q = 100 + 45;                              // trigger at 100 ns, 74121 A->Q 45 typ
const tap = q + 8 + 12 + 8 + 12;                 // four 7404 stages, tPHL 8, tPLH 12
expect('IC36 Q rises', r.t(Q, 1), q);
expect('tap, stage 4, rises', r.t('/DL3_TAP4', 1), tap);
expect('stage 12 rises', r.t(r.chain[11].net, 1), q + 5 * (8 + 12) + 8 + 6);   // stage 12 is a 74H04, tPLH 6
expect('STROBE_A falls', r.t('STROBE_A', 0), tap + 27 + 8);                    // 7411 tPLH 27 max, 7437 tPHL 8
expect('STROBE_A rises', r.t('STROBE_A', 1), q + tw + 19 + 13);                // 7411 tPHL 19 max, 7437 tPLH 13
expect('IC33 pin 2, volts', r.C.nets.get('/Net-(C25-Pad2)').volt, 5 * 390 / (330 + 390));

r = run(S => { S.corner = 'max'; });
expect('maximum delays: STROBE_A falls', r.t('STROBE_A', 0), 100 + 70 + 2 * (15 + 22) + 27 + 15);
r = run(S => { S.model.IC33 = '74H11'; });
expect('IC33 as 74H11: STROBE_A falls', r.t('STROBE_A', 0), tap + 7.6 + 8);
expect('IC33 as 74H11: STROBE_A rises', r.t('STROBE_A', 1), q + tw + 8.8 + 13);
r = run(S => { S.sup['+5V'] = 3.5; });
expect('+5V at 3.5 V: IC33 pin 2 undefined', r.C.nets.get('/Net-(C25-Pad2)').v, 'X');
expect('+5V at 3.5 V: no valid STROBE_A', r.t('STROBE_A', 0), null);
r = run(S => { S.wave[TRIG] = 'H 100:L 110:H 120:L'; });
expect('second trigger during the pulse is ignored', r.t(Q, 0) - r.t(Q, 1), tw);

console.log(bad ? `${bad} FAILED` : 'all OK');
process.exit(bad ? 1 : 0);
