#!/usr/bin/env node
/*
module_equations.js - join the two boards at A1-A73 and derive what follows from it.

Nothing is asked for by hand: the script puts both schematic netlists together, replaces
every gate by its function table and works backwards from every point where the gates end
(monoflop, latch and register inputs, driver switches, card edge, open outputs) until it
meets something that is not a gate. What is left is one equation per point.

Usage:
    node simulation/tools/module_equations.js                 write simulation/module_equations.md
    node simulation/tools/module_equations.js --check         write nothing, exit 1 if the page is out of date
    options: --root DIR     project folder to read from (default: the one this script is in)
             --out FILE     write to this file instead ("-" for standard output)
             --driver FILE  --core FILE   .kicad_sch or .net (kicadsexpr) instead of the project's

Needs kicad-cli for .kicad_sch files. Save in KiCad first: the files on disk are read.

The function tables and pin assignments are the part library of simulation/sim_probe.html (LIB,
VALUE_MODEL), so that each IC is described in one place. The delays there are not used:
time is counted in gates passed, written as @n.

What this proves: the equations follow from the schematics and the data sheet functions.
A connection drawn wrong gives a correctly derived wrong equation.

Written by Claude (Anthropic) for the maintainer.
*/
'use strict';
const fs = require('fs'), os = require('os'), path = require('path');
const {execFileSync} = require('child_process');

const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf(name); return i < 0 ? def : argv[i + 1]; };
const ROOT = path.resolve(opt('--root', path.join(__dirname, '../..')));
const OUT = opt('--out', path.join(ROOT, 'simulation/module_equations.md'));
const BOARDS = [
  {id:'D', name:'driver board', sch:opt('--driver', path.join(ROOT, 'kicad/driver_board/driver_board.kicad_sch'))},
  {id:'C', name:'core board', sch:opt('--core', path.join(ROOT, 'kicad/core_board/core_board.kicad_sch'))},
];
const SHARED = 10;        // a gate output with at least this many loads keeps its name instead of being written out
const MAX_INPUTS = 12;

const engine = fs.readFileSync(path.join(ROOT, 'simulation/sim_probe.html'), 'utf8').match(/\/\*ENGINE-START\*\/([\s\S]*?)\/\*ENGINE-END\*\//)[1];
const {LIB, VALUE_MODEL, SRC, gateFn} = new Function(engine + '; return {LIB, VALUE_MODEL, SRC, gateFn};')();

/* ---------------------------------------------------------------- netlists */
function sexpr(text) {
  const root = [], stack = [root], re = /\(|\)|"((?:[^"\\]|\\.)*)"|[^\s()"]+/g;
  for (let m; (m = re.exec(text));) {
    if (m[0] === '(') { const l = []; stack[stack.length - 1].push(l); stack.push(l); }
    else if (m[0] === ')') stack.pop();
    else stack[stack.length - 1].push(m[1] !== undefined ? m[1].replace(/\\(.)/g, '$1') : m[0]);
  }
  return root[0];
}
const all = (l, k) => l.filter(x => Array.isArray(x) && x[0] === k), one = (l, k) => all(l, k)[0], val = (l, k) => (one(l, k) || [])[1];
function readNetlist(file) {
  let text;
  if (file.endsWith('.kicad_sch')) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'modeq-')), net = path.join(dir, 'x.net');
    try { execFileSync('kicad-cli', ['sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, file], {stdio:'pipe'}); text = fs.readFileSync(net, 'utf8'); }
    finally { fs.rmSync(dir, {recursive:true, force:true}); }
  } else text = fs.readFileSync(file, 'utf8');
  const r = sexpr(text), parts = {}, nets = [];
  for (const c of all(one(r, 'components'), 'comp')) parts[val(c, 'ref')] = {value:val(c, 'value'), sym:one(c, 'libsource') ? val(one(c, 'libsource'), 'part') : ''};
  for (const n of all(one(r, 'nets'), 'net')) nets.push({name:val(n, 'name'), pins:all(n, 'node').map(x => `${val(x, 'ref')}.${val(x, 'pin')}`)});
  return {parts, nets};
}

const parent = new Map();
const find = x => { while (parent.get(x) !== x) x = parent.get(x); return x; };
const join = (a, b) => { const p = find(a), q = find(b); if (p !== q) parent.set(p, q); };
const pinNet = new Map(), netName = new Map(), part = {};      // keys carry the board: "D:IC1.3", "D:IC1"
for (const b of BOARDS) {
  const {parts, nets} = readNetlist(b.sch);
  for (const [r, p] of Object.entries(parts)) part[`${b.id}:${r}`] = p;
  for (const n of nets) {
    const k = `${b.id}|${n.name}`; parent.set(k, k); netName.set(k, n.name);
    for (const p of n.pins) pinNet.set(`${b.id}:${p}`, k);
  }
  /* parts that are just a piece of wire: closed via jumpers, wire links, 0 ohm links */
  for (const [r, p] of Object.entries(parts)) if (/^(JP_VIA_CLOSED|WIRE_LINK)$/.test(p.sym) || p.value === '0R') join(pinNet.get(`${b.id}:${r}.1`), pinNet.get(`${b.id}:${r}.2`));
}
const isContact = r => /^A\d+$/.test(r);
const contacts = Object.keys(part).filter(k => k[0] === 'D' && isContact(k.slice(2))).map(k => k.slice(2));
const drvName = {};                                            // contact -> net name on the driver board, without the "/" of a local label: here it would read as NOT
for (const a of contacts) {
  drvName[a] = (netName.get(pinNet.get(`D:${a}.1`)) || '').replace(/^\//, '');
  if (!pinNet.has(`C:${a}.1`)) throw new Error(`contact ${a} is missing on the core board`);
}
/* the state of both boards before they are joined, for the contact table */
const before = new Map(); for (const [p, n] of pinNet) { const k = find(n); if (!before.has(k)) before.set(k, []); before.get(k).push(p); }
const sideOf = {}; for (const a of contacts) for (const b of ['D', 'C']) sideOf[b + a] = before.get(find(pinNet.get(`${b}:${a}.1`))).slice();
for (const a of contacts) join(pinNet.get(`D:${a}.1`), pinNet.get(`C:${a}.1`));

const net = pin => pinNet.has(pin) ? find(pinNet.get(pin)) : null;
const members = new Map(); for (const p of pinNet.keys()) { const n = net(p); if (!members.has(n)) members.set(n, []); members.get(n).push(p); }
const byName = (a, b) => a.localeCompare(b, 'en', {numeric:true});
for (const m of members.values()) m.sort(byName);
const refOf = pin => pin.slice(0, pin.lastIndexOf('.')), numOf = pin => pin.slice(pin.lastIndexOf('.') + 1);

/* ---------------------------------------------------------------- parts */
const supply = new Map(), drivers = new Map(), state = new Map(), sinks = new Map(), role = new Map();   // role: pin -> 'in' | 'out' | 'supply'
const noModel = [], problems = [], push = (map, k, v) => { if (!map.has(k)) map.set(k, []); map.get(k).push(v); };
const setSupply = (pin, v) => { role.set(pin, 'supply'); const n = net(pin); if (!n || members.get(n).length < 2) return; if (supply.has(n) && supply.get(n) !== v) problems.push(`${pin}: supply and ground pins on one net`); supply.set(n, v); };
const outputs = [];
for (const key of Object.keys(part).sort(byName)) {
  if (!/^[DC]:IC\d+$/.test(key)) continue;
  const M = LIB[VALUE_MODEL[part[key].value]];
  if (!M) { noModel.push(`${key} (${part[key].value})`); continue; }
  setSupply(`${key}.${M.vcc}`, 1);
  for (const g of M.gnd || [7]) setSupply(`${key}.${g}`, 0);
  for (const [ins, out, n] of Object.values(M.units || {})) {
    const u = {pin:`${key}.${out}`, ins:ins.map(p => `${key}.${p}`), fn:M.fn, n, oc:M.oc, sw:M.sw && (M.sw === 'by unit' ? n : M.sw)};
    u.ins.forEach(p => role.set(p, 'in')); role.set(u.pin, u.sw ? 'switch' : 'out');
    outputs.push(u);
    if (net(u.pin) && !u.sw) push(drivers, net(u.pin), u);
  }
  const st = M.state || (M.fn === 'MONO121' ? [{Q:M.pins.Q, Qn:M.pins.Qn, in:{A1:M.pins.A1, A2:M.pins.A2, B:M.pins.B}}] : []);
  st.forEach((s, i) => {
    const nm = `${key}.Q${st.length > 1 ? i + 1 : ''}`;
    for (const [p, neg] of [[s.Q, false], [s.Qn, true]]) if (p && net(`${key}.${p}`)) { role.set(`${key}.${p}`, 'out'); state.set(net(`${key}.${p}`), {nm, neg}); }
    for (const [what, p] of Object.entries(s.in)) { const pin = `${key}.${p}`; role.set(pin, 'in'); sinks.set(pin, sinks.has(pin) ? sinks.get(pin) + ` ${i + 1}` : what + (st.length > 1 ? ` ${i + 1}` : '')); }
  });
}
const gateIn = new Set(outputs.flatMap(u => u.ins));
const loads = n => members.get(n).filter(p => role.get(p) === 'in').length;
const shared = new Map();                                      // net -> name, for gate outputs with a large fan-out
for (const n of drivers.keys()) if (!supply.has(n) && loads(n) >= SHARED && members.get(n).some(p => gateIn.has(p))) {
  const nm = [...netName].filter(([k]) => find(k) === n).map(([, v]) => v.replace(/^\//, '')).filter(v => !/^(Net-|unconnected)/.test(v)).sort(byName)[0];
  shared.set(n, nm || drivers.get(n)[0].pin);
}

/* ---------------------------------------------------------------- equations */
const leaves = new Map();                                      // name -> what it is
function leaf(n, pin) {
  const m = n ? members.get(n) : [pin], rest = m.filter(p => p !== pin);
  const p1 = m.find(p => p.startsWith('C:P1.')), a = m.find(p => p[0] === 'D' && isContact(refOf(p).slice(2)));
  const rc = [...new Set(m.map(refOf).filter(r => /^[DC]:(R|C|RN|CR)\d/.test(r)))];
  let nm, why;
  if (p1) { nm = p1.slice(2); why = 'card edge'; }
  else if (rc.length) { nm = a ? refOf(a).slice(2) : m.find(p => role.get(p) === 'in'); why = `no logic source, only ${rc.join(', ')}`; }
  else if (a) { nm = refOf(a).slice(2); why = 'contact without a source'; }
  else if (rest.length) { nm = m.find(p => role.get(p) === 'in') || m[0]; why = 'net without a source'; }
  else { nm = pin; why = 'open pin'; }
  leaves.set(nm, why);
  return nm;
}
function cone(n, pin, names, d, top, seen) {
  if (n && supply.has(n)) return () => supply.get(n);
  const lit = (nm, neg) => { names.add(nm); return neg ? e => 1 - e[nm] : e => e[nm]; };
  if (n && state.has(n)) { const s = state.get(n); return lit(s.nm + (d ? `@${d}` : ''), s.neg); }
  if (n && shared.has(n) && n !== top) return lit(shared.get(n) + (d ? `@${d}` : ''), false);
  if (n && drivers.has(n) && !seen.includes(n)) {
    const alt = drivers.get(n).map(u => { const f = u.ins.map(p => cone(net(p), p, names, d + 1, top, seen.concat(n))); return e => gateFn(u.fn, f.map(g => g(e)), u.n); });
    return e => Math.min(...alt.map(f => f(e)));               // several outputs on one net: low wins
  }
  if (n && seen.includes(n)) problems.push(`loop of gates at ${pin}`);
  return lit(leaf(n, pin), false);
}
/* two-level minimisation (Quine-McCluskey, greedy cover); terms are arrays of 0, 1, '-' */
function minimise(on) {
  let cur = new Map(on.map(m => [m.join(''), m])); const primes = [];
  while (cur.size) {
    const nxt = new Map(), used = new Set();
    for (const [k, m] of cur) m.forEach((x, i) => { if (x !== 0) return; const o = m.slice(); o[i] = 1; if (!cur.has(o.join(''))) return; const c = m.slice(); c[i] = '-'; nxt.set(c.join(''), c); used.add(k).add(o.join('')); });
    for (const [k, m] of cur) if (!used.has(k)) primes.push(m);
    cur = nxt;
  }
  primes.sort((a, b) => a.join('') < b.join('') ? 1 : -1);
  const cov = (p, m) => p.every((x, i) => x === '-' || x === m[i]), out = [];
  for (let left = on; left.length;) {
    let best = primes[0], hit = -1;
    for (const p of primes) { const h = left.filter(m => cov(p, m)).length; if (h > hit) { hit = h; best = p; } }
    out.push(best); left = left.filter(m => !cov(best, m));
  }
  for (const p of out.slice()) { const rest = out.filter(x => x !== p); if (on.every(m => rest.some(q => cov(q, m)))) out.splice(out.indexOf(p), 1); }
  return out;
}
const covers = (terms, m) => terms.some(p => p.every((x, i) => x === '-' || x === m[i]));
function equation(n, pin, unit) {                              // unit: a driver switch, whose "on" is an output low
  const names = new Set();
  const f = unit ? (g => e => 1 - gateFn(unit.fn, g.map(x => x(e)), unit.n))(unit.ins.map(p => cone(net(p), p, names, 1, null, []))) : cone(n, pin, names, 0, n, []);
  const nm = [...names].sort(byName);
  if (nm.length > MAX_INPUTS) throw new Error(`${pin}: ${nm.length} inputs, too many to write out`);
  const on = [], off = [];
  for (let i = 0; i < 1 << nm.length; i++) { const bits = nm.map((_, k) => i >> (nm.length - 1 - k) & 1); (f(Object.fromEntries(nm.map((x, k) => [x, bits[k]]))) ? on : off).push(bits); }
  if (!on.length) return '0'; if (!off.length) return '1';
  const show = t => t.map((x, i) => x === '-' ? '' : (x ? '' : '/') + nm[i]).filter(Boolean).join(' & ');
  const sop = ts => ts.map(show).sort(byName).join(' OR '), a = minimise(on), b = minimise(off);
  /* the short form has to give the same truth table as the gates */
  if (!on.every(m => covers(a, m) && !covers(b, m)) || !off.every(m => covers(b, m) && !covers(a, m))) throw new Error(`${pin}: simplified equation differs from the gates`);
  return b.length < a.length && (b.length > 1 || b[0].includes(1)) ? `NOT(${sop(b)})` : sop(a);
}

const label = pin => { const r = refOf(pin).slice(2); return isContact(r) ? r : pin; };
const rows = {edge:[], core:[], driver:[], sw:[], open:[]};
for (const n of [...drivers.keys()].sort((a, b) => byName(members.get(a)[0], members.get(b)[0]))) {
  if (supply.has(n)) continue;
  const m = members.get(n), p1 = m.filter(p => p.startsWith('C:P1.')), st = m.filter(p => sinks.has(p));
  const rest = m.filter(p => !gateIn.has(p) && !role.has(p) && !/^[DC]:(A|P1|J|R|C)\d*\./.test(p) && !/^[DC]:(J|R|C)\d/.test(p));
  const passive = m.filter(p => /^[DC]:C\d/.test(p));
  const eq = () => equation(n, m[0]);
  if (p1.length) rows.edge.push([p1.map(p => p.slice(2)).join(', '), drivers.get(n)[0].oc ? 'open collector' : '', eq()]);
  if (st.length || shared.has(n)) {
    const nm = [...(shared.has(n) ? [shared.get(n)] : []), ...st.map(p => `${p.slice(2)} (${sinks.get(p)})`)];
    const where = st.length ? [...new Set(st.map(p => p[0]))] : [drivers.get(n)[0].pin[0]];
    for (const b of where) rows[b === 'C' ? 'core' : 'driver'].push([nm.filter((x, i) => (shared.has(n) && i === 0) || st[i - (shared.has(n) ? 1 : 0)][0] === b).join(', '), eq()]);
  } else if (passive.length && !p1.length) rows.driver.push([passive.map(p => p.slice(2)).join(', '), eq()]);
  if (!m.some(p => role.get(p) === 'in') && !p1.length && !rest.length && !passive.length) {
    const u = drivers.get(n)[0], idle = u.ins.every(p => { const x = net(p); return !x || supply.has(x) || (members.get(x).length === 1); });
    const c = m.filter(p => p[0] === 'D' && isContact(refOf(p).slice(2))).map(label);
    if (!idle && u.fn !== 'DEC') rows.open.push([drivers.get(n).map(x => x.pin).join(', ') + (c.length ? ` → ${c.join(', ')}` : ''), eq()]);
  }
}
for (const u of outputs.filter(x => x.sw)) {
  const n = net(u.pin); if (!n) continue;
  const c = members.get(n).filter(p => p[0] === 'D' && isContact(refOf(p).slice(2))).map(label);
  /* a source switch reaches its contact through a diode on the driver board */
  if (!c.length) for (const p of members.get(n)) if (/^D:CR\d/.test(p)) { const o = net(`${refOf(p)}.${numOf(p) === '1' ? 2 : 1}`); if (o) c.push(...members.get(o).filter(q => q[0] === 'D' && isContact(refOf(q).slice(2))).map(q => `${label(q)} through ${refOf(p).slice(2)}`)); }
  const other = members.get(n).filter(p => p !== u.pin && !role.has(p) && !isContact(refOf(p).slice(2)) && !/^[DC]:(R|C|CR|J)\d/.test(p)).map(refOf);
  rows.sw.push([u.pin, c.length ? c.map(x => { const a = x.split(' ')[0]; return `${x} (${drvName[a] || ''})`; }).join(', ') : [...new Set(other)].slice(0, 2).map(x => x.slice(2)).join(', ') || 'nothing yet', u.sw, equation(null, u.pin, u)]);
}

/* contacts between the boards */
const audit = [];
for (const a of contacts.sort(byName)) {
  const n = net(`D:${a}.1`); if (supply.has(n)) continue;
  const side = b => sideOf[b + a].filter(p => p !== `${b}:${a}.1`);
  const src = members.get(n).filter(p => ['out', 'switch'].includes(role.get(p))), ins = members.get(n).filter(p => role.get(p) === 'in');
  const p1 = members.get(n).some(p => p.startsWith('C:P1.'));
  const d = side('D'), c = side('C');
  let note = '';
  if (ins.length && !src.length && !p1) note = 'inputs, but no source';
  else if (d.length && !c.length) note = 'ends on the core board';
  else if (c.length && !d.length) note = 'not used by the driver board';
  if (note) audit.push([a, (drvName[a] || '').startsWith('unconnected') ? '–' : drvName[a], d.slice(0, 4).map(p => p.slice(2)).join(', ') + (d.length > 4 ? ` +${d.length - 4}` : '') || '–', c.slice(0, 4).map(p => p.slice(2)).join(', ') || '–', note]);
}
/* card edge, inputs: which logic pins each P1 contact reaches */
const edgeIn = [];
for (const p of [...pinNet.keys()].filter(x => x.startsWith('C:P1.')).sort(byName)) {
  const n = net(p), m = members.get(n); if (supply.has(n) || drivers.has(n) || state.has(n)) continue;
  const ins = m.filter(x => role.get(x) === 'in'); if (!ins.length) continue;
  const c = m.filter(x => x[0] === 'D' && isContact(refOf(x).slice(2))).map(label);
  edgeIn.push([p.slice(2), c.join(', ') || '–', ins.map(x => x + (sinks.has(x) ? ` (${sinks.get(x)})` : '')).join(', '), c.length ? drvName[c[0]] : '–']);
}

/* card edge, the rest: supply, contacts that reach no logic pin, contacts without copper */
const edgeSeen = new Set([...edgeIn, ...rows.edge].map(r => r[0])), edgeRest = new Map(), edgeFree = [];
for (const p of [...pinNet.keys()].filter(x => x.startsWith('C:P1.')).sort(byName)) {
  if (edgeSeen.has(p.slice(2))) continue;
  const n = net(p), m = members.get(n).filter(x => !x.startsWith('C:P1.'));
  if (!m.length) { edgeFree.push(p.slice(5)); continue; }
  if (!edgeRest.has(n)) {
    const names = [...netName].filter(([k]) => find(k) === n).map(([, v]) => v.replace(/^\//, '')).filter(v => !/^(Net-|unconnected)/.test(v)).sort(byName);
    const c = [...new Set(m.filter(x => isContact(refOf(x).slice(2))).map(x => refOf(x).slice(2)))].sort(byName), r = m.filter(x => !isContact(refOf(x).slice(2)));
    const parts = [...new Set(r.map(refOf))].filter(x => !/^[DC]:C\d/.test(x));      // capacitors left out
    edgeRest.set(n, [[], [...new Set(names)].map(x => `\`${x}\``).join(', ') || '–', c.join(', ') || '–', supply.has(n) ? 'supply of the ICs' : parts.map(x => `\`${x}\``).join(', ') || 'nothing on either board']);
  }
  edgeRest.get(n)[0].push(p.slice(2));
}
const edgeAll = edgeSeen.size + edgeFree.length + [...edgeRest.values()].reduce((a, r) => a + r[0].length, 0);

/* ---------------------------------------------------------------- page */
const md = [], esc = s => String(s).replace(/\|/g, '\\|');
const table = (head, body, codeCols) => { md.push(`| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`); for (const r of body) md.push(`| ${r.map((x, i) => codeCols.includes(i) && x && x !== '–' ? `\`${esc(x)}\`` : esc(x)).join(' | ')} |`); md.push(''); };
const group = (rs, eqCol) => { const g = new Map(); for (const r of rs) { const k = r.slice(eqCol).join('|') + (eqCol > 1 ? '|' + r.slice(1, eqCol).join('|') : ''); if (g.has(k)) g.get(k)[0] += `, ${r[0]}`; else g.set(k, r.slice()); } return [...g.values()]; };
const used = [...new Set(Object.keys(part).filter(k => /^[DC]:IC\d+$/.test(k)).map(k => VALUE_MODEL[part[k].value]).filter(Boolean))].sort(byName);
md.push('# What follows from joining the two boards', '', '[← Simulation](README.md)', '',
  '**Generated by `simulation/tools/module_equations.js`, do not edit.** The script joins the schematics of both boards at the contacts A1–A73, replaces every gate by its data sheet function and works backwards from every point where the gates end. The equations follow from the connections in the two schematics (*traced*) and the function tables of the data sheets. What they mean is explained by hand in [simulation from the netlist](netlist_simulation.md#equations-of-the-joined-boards).', '',
  '## How to read it', '',
  '- `D:` is the driver board, `C:` the core board; `P1.n` is a contact of the card edge, an `A` number alone is a contact between the boards that has no source.',
  '- `/x` is NOT x, `&` binds before OR.',
  '- `x@4` is x four gates earlier; the real delays differ from type to type. A pulse made only by gate delays shows up as one signal with two different numbers.',
  '- `Q` is the output of a monoflop, `Q1`, `Q2` … those of latches and flip-flops. An equation stops there: when they switch is given by the equations of their inputs.',
  `- Gate outputs with ${SHARED} or more loads keep their name (${[...shared.values()].sort(byName).map(x => `\`${x}\``).join(', ')}).`,
  '- The label in brackets names the input of a monoflop, latch or flip-flop and, where a package holds several, which of them: `IC17.1 (clear 1)` is the clear of the flip-flop with the output `C:IC17.Q1`.', '');
md.push('## Card edge, inputs', ''); table(['Contact', 'Over', 'Reaches', 'Net on the driver board'], edgeIn, [0, 2, 3]);
md.push('## Card edge, outputs', ''); table(['Contact', 'Output', 'Equation'], rows.edge.sort((a, b) => byName(a[0], b[0])), [0, 2]);
md.push('## Card edge, supply and other contacts', ''); table(['Contacts', 'Net', 'Over', 'Reaches'], [...edgeRest.values()].map(r => [r[0].map(x => `\`${x}\``).join(', '), ...r.slice(1)]), []);
md.push(`Not connected on the board, ${edgeFree.length} contacts of P1: ${edgeFree.join(', ')}. With these, all ${edgeAll} contacts of the card edge are listed.`, '');
md.push('## Core board: strobe, clear, clock, register', ''); table(['Point', 'Equation'], group(rows.core, 1).sort((a, b) => byName(a[0], b[0])), [0, 1]);
md.push('## Driver board: monoflops and latches', ''); table(['Point', 'Equation'], group(rows.driver, 1).sort((a, b) => byName(a[0], b[0])), [0, 1]);
md.push('## Driver switches', '', 'When each switch conducts. SN75325: drive lines, SN75453: inhibit lines and TR1.', ''); table(['Switch', 'At', 'Kind', 'On when'], group(rows.sw.map(r => [r[0], ...r.slice(1)]), 1), [0, 3]);
md.push('## Contacts without a partner', '', 'Contacts between the boards without a partner on the other side, or with inputs only.', ''); table(['Contact', 'Net on the driver board', 'Driver board', 'Core board', 'Finding'], audit, [0, 1]);
md.push('## Outputs that end open', '', 'Gates that are connected at the input but lead nowhere: a missing track, a test point or a spare.', ''); table(['Output', 'Equation'], rows.open, [0, 1]);
const lv = [...leaves].filter(([, w]) => w !== 'card edge').sort((a, b) => byName(a[0], b[0]));
md.push('## Signals without a logic source', '', 'The equations stop at these, and not because of a monoflop, latch or flip-flop.', ''); table(['Name', 'Why'], lv, [0]);
md.push('## Function tables used', '', 'Pin assignments and functions, from the part library in `simulation/sim_probe.html`.', '');
const count = k => Object.keys(part).filter(x => /^[DC]:IC\d+$/.test(x) && VALUE_MODEL[part[x].value] === k).length;
table(['Type', 'ICs', 'Source'], used.map(k => { const M = LIB[k]; return [M.name, count(k), `${SRC[M.fsrc || M.src].short}${M.fpage || M.page ? `, p. ${M.fpage || M.page}` : ''}`]; }), []);
if (noModel.length) md.push(`Left out, no logic function: ${noModel.map(x => `\`${x}\``).join(', ')}.`, '');
if (problems.length) md.push('## Problems', '', ...[...new Set(problems)].map(x => `- ${x}`), '');
const text = md.join('\n').replace(/\n+$/, '\n');

const total = rows.edge.length + rows.core.length + rows.driver.length + rows.sw.length + rows.open.length;
if (argv.includes('--check')) {
  const old = fs.existsSync(OUT) ? fs.readFileSync(OUT, 'utf8') : '';
  if (old !== text) {
    const a = new Set(old.split('\n')), b = new Set(text.split('\n'));
    for (const l of a) if (!b.has(l)) console.log('- ' + l);
    for (const l of b) if (!a.has(l)) console.log('+ ' + l);
    console.log(`${path.relative(process.cwd(), OUT)} is out of date, run: node simulation/tools/module_equations.js`); process.exit(1);
  }
  console.log(`${path.relative(process.cwd(), OUT)} matches the schematics (${total} equations)`);
} else if (OUT === '-') process.stdout.write(text);
else { fs.writeFileSync(OUT, text); console.log(`${path.relative(process.cwd(), OUT)}: ${total} equations, ${audit.length} contacts and ${rows.open.length} outputs without a partner${problems.length ? `, ${problems.length} PROBLEMS` : ''}`); }
if (problems.length) process.exitCode = 1;
