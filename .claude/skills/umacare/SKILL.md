---
name: umacare
description: Caretaker of the repository. Finds statements in docs, model and README that newer commits have overtaken, repairs the clear ones in a commit of its own and lists the rest.
argument-hint: "[report] [commit range]"
disable-model-invocation: true
context: fork
agent: general-purpose
background: false
---

# umacare, the caretaker

Something was traced, measured or decided, and somewhere a page still tells the
old state. Find those places, repair the clear ones, put the rest before the
maintainer. Nothing else: no new content, no restyling, no new rules.

Arguments: `$ARGUMENTS`

- `report`: change nothing, only report.
- a commit range (`abc123..def456`): use it instead of the default.

`CLAUDE.md` says which pages exist, what the source markers mean, which files
are generated and which checks to run. Read it first; this file only holds the
procedure.

## 1. What is new

Default range: `refs/umacare/last..HEAD`; if that ref is missing, `HEAD~15..HEAD`.

Read the full commit messages of the range (`git log --reverse`). Then run the
checks from `CLAUDE.md` that only read: what they print (links drawn, links open,
pins that differ) and the exported netlists are the best source of facts. Write
all output to a temporary directory. `board_nets.py` writes its lists next to the
board unless told otherwise: give it `-o <tmp>/name`.

Do not read the diffs in full, they are long and the current pages say more. Look
at a diff when a single fact is in doubt.

Write yourself a list of settled facts: what is known now, since which commit,
and what was believed before.

## 2. Where the old state is still told

Search text files only: `README.md`, `CLAUDE.md`, `docs/*.md`, `docs/*.html`,
`docs/data/README.md`, comments in `tools/`. Never grep `kicad/`, `*.svg` or
`docs/net_highlight/nets.js` with a loose pattern, their lines are huge.

Read `README.md` in full, sentence by sentence: it is what visitors see first,
and its general sentences ("the only board documented so far") match no part
number. Read the pages in full that the settled facts are about.

Then go both ways, each finds what the other misses:

- **From the fact to the text.** For every settled fact search its part numbers,
  contacts, nets and old values, and read each hit in its context.
- **From the text to the fact.** Search for wording that ages: "not known",
  "not traced", "not measured", "no source", "so far", "yet", "expected",
  "probably", "presumably", "ends there", "to be checked", and counts such as
  "one of the five". For each hit ask whether the repository answers it by now,
  not only this range.

Also compare pages with each other: the same thing open on one page and decided
on another is a finding even if both are old. Do not forget part tables, figure
captions, table rows of open points, and the text inside the HTML pages.

Notes inside the schematics age too. List them without the rest of the file:
`grep -oE '\(text "[^"]*"' kicad/*/*.kicad_sch`. They are only reported.

A finding needs evidence: the file and line, or the output of a script in
`tools/`, that shows the newer state. Check it yourself, a commit message alone
can be wrong. No evidence, no finding.

## 3. Repair or ask

Repair only if all of this holds:

- the evidence is in the repository and leaves one reading,
- the change replaces old wording; it does not add a paragraph,
- the source marker is copied from a page that already states the fact. If only a
  script shows it, the change of marker (*assumed* to *traced*) goes on the list.

A "not known yet" may be replaced by a connection or function another page already
states. A function nobody has written down yet is new content: put it on the list.

Everything else goes on the list for the maintainer: contradictions without a
clear winner, readings, anything that needs a look at the board.

Hands off: everything under `kicad/`, `docs/data/`, photos and scans, generated
files, measured and read values. A stale note inside a schematic is reported,
not changed.

If the index is not empty, or a file to repair has uncommitted changes, someone
is working there: leave that file alone and report the finding instead.

## 4. Finish

Skip this part with `report`.

1. Run the checks `CLAUDE.md` lists for what you touched, and follow the links
   and anchors you changed.
2. Commit only your repairs, one commit, message `umacare: ...` with one line
   per repaired fact and the closing lines `CLAUDE.md` asks for. Do not push.
3. `git update-ref refs/umacare/last HEAD`. The ref is local and marks where the
   next run starts. Only do this when the whole range was looked through and
   the default range was used.

## 5. Report

In German, short, to the maintainer:

- **Repariert:** one line each, file and what it says now.
- **Für dich:** at most ten, most important first: place, the two states, and the
  question. If there are more, say how many.
- **Geprüft:** the range, and what was not looked at.

If nothing was found, one sentence is enough. Do not look for work to have some.
