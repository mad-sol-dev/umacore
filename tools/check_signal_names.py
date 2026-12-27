#!/usr/bin/env python3
"""
check_signal_names.py - compare the net names at the contacts of both boards with
docs/data/signal_names.csv, the one list of signal names.

Usage:
    kicad-cli sch export netlist --format kicadsexpr -o /tmp/core.net kicad/core_board/core_board.kicad_sch
    kicad-cli sch export netlist --format kicadsexpr -o /tmp/sch.net kicad/driver_board/driver_board.kicad_sch
    python3 tools/check_signal_names.py --core /tmp/core.net --driver /tmp/sch.net

One board alone: give only --core or only --driver.

Reported per board:
    WRONG NAME   the net at a contact (P1.n, An) has another name than in the list
    NOT LISTED   the contact is connected on the board, but the list does not have it
    NO CONTACT   the list has the contact, the schematic does not
    NO NET       a name without a contact (inside the driver board) that no net has

The "/" that KiCad puts in front of a local label is ignored. Save the schematic
first: the netlist comes from the file on disk. Exit code 1 if anything is reported.

Written with Claude (Anthropic).
"""
import argparse
import csv
import re
import sys
from pathlib import Path

from board_nets import natural_key
from check_core_schematic import load_netlist

NAMES = Path(__file__).resolve().parent.parent / "docs/data/signal_names.csv"

# two nets on the core board, joined on the driver board: there one net, one name
JOINED_ON_DRIVER = {"VIN_HIGH_A68": "VIN_HIGH", "VCC_TIM_A69": "VCC_TIM"}
# contacts that end on the driver board without a connection
OPEN_ON_DRIVER = {"A8", "A11", "A28", "A33"}


def load_names(path):
    """contact -> name, and the names that have no contact."""
    contacts, inside = {}, []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            here = row["card_edge"].split() + row["board_contact"].split()
            if not here:
                inside.append(row["name"])
            for c in here:
                if c in contacts:
                    sys.exit(f"{path}: contact {c} is listed twice")
                contacts[c] = row["name"]
    return contacts, inside


def board_contacts(netlist):
    """contact -> net name (None = not connected), and all net names."""
    pins, _, _ = load_netlist(netlist)
    contacts = {}
    for pin, net in pins.items():
        m = re.fullmatch(r"(A\d+)\.1|(P1\.\d+)", pin)
        if m:
            contacts[m[1] or m[2]] = None if net.startswith("unconnected-") else net.removeprefix("/")
    return contacts, {n.removeprefix("/") for n in pins.values()}


def check(board, netlist, listed, inside):
    have, nets = board_contacts(netlist)
    driver = board == "driver board"
    if driver:      # the card edge belongs to the core board
        listed = {c: JOINED_ON_DRIVER.get(n, n) for c, n in listed.items() if not c.startswith("P1.")}
    found = []
    for c in sorted(set(listed) | set(have), key=natural_key):
        if c not in have:
            found.append(f"NO CONTACT: {c} ({listed[c]}) is not in the schematic")
        elif c not in listed:
            if have[c] is not None:
                found.append(f"NOT LISTED: {c} is on net {have[c]}")
        elif have[c] is None:
            if not (driver and c in OPEN_ON_DRIVER):
                found.append(f"WRONG NAME: {c} is not connected, the list says {listed[c]}")
        elif have[c] != listed[c]:
            found.append(f"WRONG NAME: {c} is {have[c]}, the list says {listed[c]}")
    if driver:
        found += [f"NO NET: {n}" for n in inside if n not in nets]
    for line in found:
        print(f"{board}: {line}")
    print(f"{board}: {len(listed)} listed contacts compared, {len(found)} differences")
    return len(found)


def main():
    ap = argparse.ArgumentParser(description="Net names at the contacts against docs/data/signal_names.csv.")
    ap.add_argument("--core", metavar="NETLIST", help="netlist of the core board schematic")
    ap.add_argument("--driver", metavar="NETLIST", help="netlist of the driver board schematic")
    ap.add_argument("--names", default=NAMES, help="list of names (default: docs/data/signal_names.csv)")
    args = ap.parse_args()
    if not (args.core or args.driver):
        ap.error("give --core, --driver or both")
    listed, inside = load_names(args.names)
    count = 0
    for board, netlist in (("core board", args.core), ("driver board", args.driver)):
        if netlist:
            count += check(board, netlist, listed, inside)
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
