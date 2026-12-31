"""Which column decides which, and which rows disagree."""
import random
from collections import Counter, defaultdict
from dataclasses import dataclass

ENOUGH = 0.985  # chosen on the practice tables
DOUBT = 3  # breaks added to every rule before judging it, so that thin evidence scores low
SAMPLE = 100_000


@dataclass
class Rule:
    left: int
    right: int
    score: float
    rows: int  # rows where both cells are filled in
    values: int  # different values on the left
    breaks: int  # rows that disagree with their group


@dataclass
class Facts:
    rows: int
    left: int
    right: int
    held: int  # rows that agree with the most common value of their group
    chance: float  # how often two rows agree on the right by luck
    broken: float  # disagreement inside groups
    expected: float  # disagreement if left and right had nothing to do with each other

    @property
    def share(self):
        return self.held / self.rows if self.rows else 0

    @property
    def mu(self):
        """How much better than luck: 1 is a perfect rule, 0 is no link (Piatetsky-Shapiro and Matheus, 1993)."""
        return max(0.0, 1 - self.broken / self.expected) if self.expected > 0 else 0.0

    @property
    def score(self):
        """The same with a few breaks added."""
        return max(0.0, 1 - (self.broken + DOUBT) / (self.expected + DOUBT)) if self.expected > 0 else 0.0


def facts(a, b):
    """Count how well column a decides column b. Rows with an empty cell are left out."""
    pairs = Counter(zip(a, b))
    x, y, top, square = Counter(), Counter(), {}, defaultdict(int)
    for (u, v), n in pairs.items():
        if u and v:
            x[u] += n
            y[v] += n
            square[u] += n * n
            if n > top.get(u, 0):
                top[u] = n
    n = sum(x.values())
    if n < 2:
        return Facts(n, len(x), len(y), n, 1.0, 0.0, 0.0)
    chance = sum(c * c for c in y.values()) / n / n
    inside = sum(square[u] / x[u] for u in x)
    # inside a group of k rows, luck alone gives (k-1) * (1-chance) disagreement, corrected for the size of the table
    return Facts(n, len(x), len(y), sum(top.values()), chance, n - inside, (1 - chance) * n / (n - 1) * (n - len(x)))


def find(t, enough=ENOUGH, sample=SAMPLE):
    """All rules between two columns, best first."""
    if t.rows > sample:
        pick = sorted(random.Random(1).sample(range(t.rows), sample))
        cols = [[c[i] for i in pick] for c in t.cols]
    else:
        cols = t.cols
    kinds = [len(set(c) - {0}) for c in cols]
    filled = [sum(map(bool, c)) for c in cols]
    out = []
    for i, a in enumerate(cols):
        if kinds[i] < 2 or kinds[i] == filled[i]:
            continue  # always the same, or never repeats
        for j, b in enumerate(cols):
            if i == j or kinds[j] < 2:
                continue
            f = facts(a, b)
            if t.rows > sample and f.score >= enough - 0.05:
                f = facts(t.cols[i], t.cols[j])  # confirm on every row
            if f.score >= enough:
                out.append(Rule(i, j, f.score, f.rows, f.left, f.rows - f.held))
    return sorted(out, key=lambda r: (-r.score, r.left, r.right))


@dataclass
class Break:
    row: int
    left: str
    found: str
    expected: str | None  # None when the group is split evenly
    support: int  # rows that have the expected value


def breaks(t, rule):
    """The rows that disagree with the rest of their group."""
    a, b = t.cols[rule.left], t.cols[rule.right]
    groups = defaultdict(Counter)
    for u, v in zip(a, b):
        if u and v:
            groups[u][v] += 1
    usual = {}
    for u, c in groups.items():
        if len(c) > 1:
            (v, n), (_, m) = c.most_common(2)
            usual[u] = (v if n > m else None, n)
    out = []
    for i, (u, v) in enumerate(zip(a, b)):
        if v and u in usual and usual[u][0] != v:
            w, n = usual[u]
            out.append(Break(i, t.words[rule.left][u], t.words[rule.right][v], None if w is None else t.words[rule.right][w], n))
    return out


@dataclass
class Suspect:
    row: int
    cells: list  # columns, one of which is probably wrong; usually just one
    expected: dict  # column -> value the rest of the table suggests
    reasons: list  # (rule, break)


def suspects(t, rules):
    """The fewest cells that explain all broken rules, row by row.

    A wrong airport code breaks every rule that starts from it, so the cell that sits in most of the
    broken rules of a row is blamed first. When two cells explain a break equally well, both are named.
    """
    by_row = defaultdict(list)
    for r in rules:
        for b in breaks(t, r):
            if b.expected is not None:
                by_row[b.row].append((r, b))
    out = []
    for row, left in sorted(by_row.items()):
        while left:
            weight = Counter()
            for r, _ in left:
                weight[r.left] += 1
                weight[r.right] += 1
            most = max(weight.values())
            top = [c for c in weight if weight[c] == most]
            if len(top) > 1:
                decided = Counter(r.right for r, _ in left if r.right in top)
                best = max(decided.values(), default=0)
                top = sorted(c for c in top if decided[c] == best)
                linked = {c for r, _ in left if r.left in top and r.right in top for c in (r.left, r.right)}
                top = sorted(linked)[:2] if len(linked) == 2 else top[:1]
            why = [(r, b) for r, b in left if r.right in top or r.left in top]
            hints = {}
            for c in top:
                votes = Counter()
                for r, b in why:
                    if r.right == c:
                        votes[b.expected] += b.support
                if votes:
                    hints[c] = votes.most_common(1)[0][0]
            out.append(Suspect(row, top, hints, why))
            left = [(r, b) for r, b in left if r.right not in top and r.left not in top]
    return out
