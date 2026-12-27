#!/usr/bin/env node
/*
share_engine.js - copies the simulator from the simulation page into the interactive model.

simulation/sim_probe.html holds the one part library, the one simulator and the netlists of the two boards.
simulation/interactive_model.html shows the same run in another way and needs the same code. Both
pages are also downloaded and opened alone, so they cannot load a common file; the model carries
a copy instead, written by this script and never edited by hand:
  - the blocks <script id="netlist" type="application/json"> and <script id="netlist-core" ...>
  - everything between ENGINE-START and ENGINE-END

Usage:
    node simulation/tools/share_engine.js            write the copy into the model
    node simulation/tools/share_engine.js --check    write nothing, exit 1 if the copy differs

Run it after every change to the netlists or the engine in simulation/sim_probe.html; the hook
.githooks/pre-commit does so by itself.

Written by Claude (Anthropic) for the maintainer.
*/
'use strict';
const fs = require('fs'), path = require('path');
const pages = path.join(__dirname, '..');
const FROM = path.join(pages, 'sim_probe.html'), TO = path.join(pages, 'interactive_model.html');
const BLOCKS = [
  ['netlist', /(<script id="netlist" type="application\/json">)([\s\S]*?)(<\/script>)/],
  ['netlist-core', /(<script id="netlist-core" type="application\/json">)([\s\S]*?)(<\/script>)/],
  ['engine', /(\/\*ENGINE-START\*\/)([\s\S]*?)(\/\*ENGINE-END\*\/)/],
];

const from = fs.readFileSync(FROM, 'utf8'), old = fs.readFileSync(TO, 'utf8');
let page = old;
const differs = [];
for (const [name, re] of BLOCKS) {
  const a = from.match(re), b = page.match(re);
  if (!a || !b) { console.error(`${a ? TO : FROM}: no ${name} block`); process.exit(1); }
  if (a[2] === b[2]) continue;
  differs.push(name);
  page = page.replace(re, (m, start, text, end) => start + a[2] + end);
}
if (process.argv.includes('--check')) {
  console.log(differs.length ? `the model is out of date: ${differs.join(', ')}. Run node simulation/tools/share_engine.js` : 'the model has the same netlists and engine as the simulation page');
  process.exit(differs.length ? 1 : 0);
}
if (page !== old) fs.writeFileSync(TO, page);
console.log(differs.length ? `copied into the model: ${differs.join(', ')}` : 'nothing to do');
