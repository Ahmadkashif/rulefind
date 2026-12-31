"""Measure rulefind on tables whose rules were marked by hand. Usage: study.py dev|test

Part one: are the rules it lists the real ones? Part two: when values are changed on purpose, does it name the changed cells?
"""
import csv
import json
import random
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rulefind.rules import ENOUGH, SAMPLE, breaks, facts, find, suspects
from rulefind.table import read

ROOT = Path(__file__).parent.parent
HALVES = {
    "dev": ["hospital", "adult", "t_biocase_gathering_r90992_c35"],
    "test": ["t_biocase_identification_r91800_c38", "t_biocase_gathering_namedareas_r137711_c11", "t_biocase_identification_highertaxon_r562959_c3", "tax"],
}  # left out: dblp10k, claims and the collectors table, which are about people
plain = lambda n: re.sub(r"[ ()]", "", n)
WAYS = {
    "holds on every row": lambda f: f.share == 1,
    "holds on 99% of rows": lambda f: f.share >= 0.99,
    "better than luck (mu)": lambda f: f.mu >= ENOUGH,
    "rulefind": lambda f: f.score >= ENOUGH,
}
RANK = {"holds on 99% of rows": lambda f: f.share, "better than luck (mu)": lambda f: f.mu, "rulefind": lambda f: f.score}


def average_precision(order, real):
    """Ties count as if in the worst order."""
    hit = total = 0
    for n, (_, ok) in enumerate(sorted(order, key=lambda r: (-r[0], r[1])), 1):
        if ok:
            hit += 1
            total += hit / n
    return round(total / real, 3)


def spoil(t, rules, share, seed):
    """Change some cells of the decided columns to another value of the same column."""
    r, changed = random.Random(seed), {}
    for c in sorted({x.right for x in rules}):
        for i in r.sample(range(t.rows), max(1, int(t.rows * share))):
            old = t.cols[c][i]
            new = t.cols[c][r.randrange(t.rows)]
            if old and new and new != old:
                t.cols[c][i], changed[i, c] = new, old
    return changed


def one(name):
    real = {(plain(r["lhs"]), plain(r["rhs"])) for r in csv.DictReader(open(ROOT / "data/ground_truth.csv")) if r["table"] == name + ".csv"}
    t = read(ROOT / f"data/{name}.csv")
    names = [plain(n) for n in t.names]
    pick = sorted(random.Random(1).sample(range(t.rows), min(t.rows, SAMPLE)))
    cols = [[c[i] for i in pick] for c in t.cols] if t.rows > SAMPLE else t.cols
    got, order = {w: [0, 0] for w in WAYS}, {w: [] for w in RANK}
    for i, a in enumerate(cols):
        filled = sum(map(bool, a))
        if len(set(a) - {0}) in (0, 1, filled):
            continue
        for j, b in enumerate(cols):
            if i == j or len(set(b) - {0}) < 2:
                continue
            f, ok = facts(a, b), (names[i], names[j]) in real
            for w, test in WAYS.items():
                if f.rows > 1 and test(f):
                    got[w][0] += 1
                    got[w][1] += ok
            for w, score in RANK.items():
                order[w].append((score(f), ok))
    rules = find(t)
    listed = {(names[r.left], names[r.right]) for r in rules}
    out = {"table": name, "rows": t.rows, "columns": len(names), "real rules": len(real),
           "listed, real": got, "average precision": {w: average_precision(o, len(real)) for w, o in order.items()},
           "tool lists": [len(listed), len(listed & real)],
           "listed but not marked": sorted(f"{a} > {b}" for a, b in listed - real), "missed": sorted(f"{a} > {b}" for a, b in real - listed)}
    before = {(s.row, c) for s in suspects(t, rules) for c in s.cells}
    changed = spoil(t, rules, 0.002, 7)
    after = find(t)
    again = {(names[r.left], names[r.right]) for r in after}
    named = [s for s in suspects(t, after) if not any((s.row, c) in before for c in s.cells)]
    hit = [(s, c) for s in named for c in s.cells if (s.row, c) in changed]
    fixed = sum(s.expected.get(c) == t.words[c][changed[s.row, c]] for s, c in hit)
    every = {(b.row, r.right) for r in after for b in breaks(t, r)} - before
    exact = {(names[i], names[j]) for i, a in enumerate(cols) for j, b in enumerate(t.cols) if i != j and (names[i], names[j]) in listed and facts(t.cols[i], b).share == 1}
    out["changed on purpose"] = {"cells": len(changed), "places named": len(named), "of these, two cells named": sum(len(s.cells) > 1 for s in named), "changed cells named": len(hit), "right value offered": fixed, "without the blame step": [len(every), len(every & set(changed))],
                                 "rules still listed": len(again & listed), "rules before": len(listed), "still hold on every row": len(exact)}
    return out


if __name__ == "__main__":
    half = sys.argv[1]
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(one, HALVES[half]))
    (ROOT / f"study/{half}.json").write_text(json.dumps(res, indent=1) + "\n")
    for r in res:
        print(json.dumps(r, indent=1))
