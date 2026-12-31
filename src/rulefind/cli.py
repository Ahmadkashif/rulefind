"""Command line: rulefind find, rulefind demo."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .rules import ENOUGH, find, suspects
from .table import TableError, read


def grouped(t, rules):
    """left column -> its rules, widest first. Columns that decide each other are noted."""
    by = {}
    for r in rules:
        by.setdefault(r.left, []).append(r)
    return sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))


def say(t, s):
    """One suspect cell in words."""
    names = [t.names[c] for c in s.cells]
    if len(s.cells) > 1:
        return f"{names[0]} {t.text(s.cells[0], s.row)!r} and {names[1]} {t.text(s.cells[1], s.row)!r} do not go together, one of them is wrong"
    c = s.cells[0]
    out = f"{names[0]} is {t.text(c, s.row)!r}"
    if c in s.expected:
        r, b = next((r, b) for r, b in s.reasons if r.right == c and b.expected == s.expected[c])
        return out + f", expected {s.expected[c]!r}, as in {b.support} other row{'' if b.support == 1 else 's'} with {t.names[r.left]} {b.left!r}"
    return out + ", which clashes with " + ", ".join(sorted({t.names[r.right] for r, _ in s.reasons}))


def report(t, rules, bad, most, at=ENOUGH):
    out = [f"{t.rows:,} rows, {len(t.names)} columns, {len(rules)} rule{'' if len(rules) == 1 else 's'}"]
    if t.uneven:
        out.append(f"{len(t.uneven):,} lines skipped, because they have too many or too few cells (first: line {t.uneven[0]})")
    both = {(r.left, r.right) for r in rules}
    for left, rs in grouped(t, rules):
        out += ["", f"{t.names[left]} decides"]
        wide = max(len(t.names[r.right]) for r in rs)
        for r in rs:
            note = "  (and the other way round)" if (r.right, r.left) in both else ""
            out.append(f"  {t.names[r.right].ljust(wide)}  {r.rows:>9,} rows  {r.breaks:>6,} break it{note}")
    if not rules:
        out.append("No column clearly decides another.")
    if t.rows < 300 and at >= ENOUGH:
        out.append(f"This table is small, so even a perfect rule may not reach {at}. Try --at 0.9 and check the result by eye.")
    if bad:
        out += ["", f"{len(bad):,} place{'' if len(bad) == 1 else 's'} to look at"]
        out += [f"  line {t.lines[s.row]}: {say(t, s)}" for s in bad[:most]]
        if len(bad) > most:
            out.append(f"  and {len(bad) - most:,} more, use --out to save them all")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rulefind", description="Find the hidden rules in a table and the rows that break them.")
    sub = ap.add_subparsers(dest="do", required=True)
    f = sub.add_parser("find", help="read a CSV")
    f.add_argument("file")
    f.add_argument("--sep", help="cell separator, guessed if left out")
    f.add_argument("--at", type=float, default=ENOUGH, help=f"how sure a rule must be, 0 to 1 ({ENOUGH})")
    f.add_argument("--show", type=int, default=20, help="how many suspect rows to print (20)")
    f.add_argument("--out", metavar="FILE", help="save every suspect row as CSV")
    f.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="run on the example table and write demo/index.html")
    d.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    if a.do == "demo":
        from .demo import run
        return run(Path(a.out))
    try:
        t = read(a.file, a.sep)
    except (OSError, TableError, csv.Error, TypeError) as e:
        print(f"rulefind: {e}", file=sys.stderr)
        return 2
    rules = find(t, a.at)
    bad = suspects(t, rules)
    if a.out:
        with open(a.out, "w", newline="") as h:
            w = csv.writer(h)
            w.writerow(["line", "column", "value", "expected", "why"])
            for s in bad:
                for c in s.cells:
                    w.writerow([t.lines[s.row], t.names[c], t.text(c, s.row), s.expected.get(c, ""), say(t, s)])
    if a.json:
        print(json.dumps({
            "rows": t.rows, "skipped lines": len(t.uneven),
            "rules": [{"left": t.names[r.left], "right": t.names[r.right], "score": round(r.score, 4), "rows": r.rows, "breaks": r.breaks} for r in rules],
            "suspects": [{"line": t.lines[s.row], "cells": {t.names[c]: t.text(c, s.row) for c in s.cells}, "expected": {t.names[c]: v for c, v in s.expected.items()}} for s in bad],
        }, indent=1, ensure_ascii=False))
    else:
        print(report(t, rules, bad, a.show, a.at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
