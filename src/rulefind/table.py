"""Read a CSV into columns of small numbers, so that large tables stay light."""
import csv
import io
from array import array
from dataclasses import dataclass, field
from pathlib import Path

EMPTY = {"", "null", "none", "n/a", "na", "nan", "?", "-"}
csv.field_size_limit(10**8)


class TableError(ValueError):
    pass


@dataclass
class Table:
    names: list
    cols: list  # one array of value numbers per column, 0 means empty
    words: list  # value number -> text, per column
    lines: array  # line in the file where each row starts
    uneven: list = field(default_factory=list)  # lines with too many or too few cells

    @property
    def rows(self):
        return len(self.lines)

    def text(self, col, row):
        return self.words[col][self.cols[col][row]]


def separator(head):
    """The separator that cuts the first lines into the same number of cells."""
    best, score = ",", 0
    for s in ",;\t|":
        try:
            n = [len(r) for r in csv.reader(io.StringIO(head), delimiter=s)][:20]
        except csv.Error:
            continue
        n = n[:-1] if len(n) > 2 else n  # the last line may be cut short
        got = n.count(n[0]) / len(n) * (n[0] > 1) * (1 + n[0] / 1000) if n else 0
        if got > score:
            best, score = s, got
    return best


def read(source, sep=None):
    """source: a path, or a file object that gives text."""
    if isinstance(source, (str, Path)):
        raw = open(source, "rb")
        start = raw.read(200_000)
        raw.seek(0)
        if b"\0" in start and not start.startswith((b"\xff\xfe", b"\xfe\xff")):
            raise TableError("this does not look like a text file")
        code = "utf-16" if start.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        try:
            while part := raw.read(1 << 20) if code == "utf-8-sig" else b"":
                part.decode("ascii")
        except UnicodeDecodeError:
            raw.seek(0)
            try:
                for line in raw:
                    line.decode("utf-8")
            except UnicodeDecodeError:
                code = "cp1252"
        raw.seek(0)
        f = io.TextIOWrapper(raw, encoding=code, errors="replace", newline="")
    else:
        f = source
    with f:
        head = f.read(20_000)
        f.seek(0)
        rd = csv.reader(f, delimiter=sep or separator(head))
        try:
            names = [n.strip() or f"column {i + 1}" for i, n in enumerate(next(rd))]
        except StopIteration:
            raise TableError("the file is empty") from None
        for i, n in enumerate(names):
            if n in names[:i]:
                names[i] = f"{n} ({i + 1})"
        k = len(names)
        cols, seen, words = [array("I") for _ in names], [{} for _ in names], [[None] for _ in names]
        t = Table(names, cols, words, array("I"))
        before = rd.line_num
        for row in rd:
            line, before = before + 1, rd.line_num
            if len(row) != k:
                if row:
                    t.uneven.append(line)
                continue
            t.lines.append(line)
            for c, v in enumerate(row):
                v = v.strip()
                got = seen[c].get(v)
                if got is None:
                    if v.lower() in EMPTY:
                        got = seen[c][v] = 0
                    else:
                        got = seen[c][v] = len(words[c])
                        words[c].append(v)
                cols[c].append(got)
    return t
