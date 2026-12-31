import csv
import io
import json
import random
import subprocess
import sys
from importlib.resources import files

import pytest

from rulefind.cli import main
from rulefind.rules import breaks, facts, find, suspects
from rulefind.table import TableError, read

SALES = files("rulefind") / "data" / "sales.csv"


def table(head, rows):
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(rows)
    f.seek(0)
    return read(f)


def listed(t, **k):
    return {(t.names[r.left], t.names[r.right]) for r in find(t, **k)}


def airports(n=800, seed=1):
    r = random.Random(seed)
    codes = [(f"A{i:02}", f"Town {i}", f"Land {i % 5}") for i in range(20)]
    return [[*r.choice(codes), r.randrange(100)] for _ in range(n)]


HEAD = ["code", "town", "land", "delay"]


def test_finds_the_rules_and_only_those():
    t = table(HEAD, airports())
    assert listed(t) == {("code", "town"), ("town", "code"), ("code", "land"), ("town", "land")}
    assert all(r.rows == 800 and r.breaks == 0 for r in find(t))


def test_rules_survive_mistakes_and_the_mistake_is_named():
    rows = airports()
    rows[10][2], rows[500][1] = "Land X", "Twon 3"
    t = table(HEAD, rows)
    assert ("code", "land") in listed(t) and ("code", "town") in listed(t)
    got = {(t.lines[s.row], t.names[c]): s.expected[c] for s in suspects(t, find(t)) for c in s.cells}
    assert got == {(12, "land"): airports()[10][2], (502, "town"): airports()[500][1]}


def test_a_wrong_key_is_blamed_once_not_every_cell_it_decides():
    rows = airports()
    rows[77] = [next(c for c, _, land, _ in rows if land != rows[77][2]), *rows[77][1:]]
    t = table(HEAD, rows)
    got = suspects(t, find(t))
    assert len(got) == 1 and t.names[got[0].cells[0]] == "code"
    assert got[0].expected[0] == airports()[77][0]


def test_luck_is_left_out():
    r = random.Random(3)
    rows = [[i, r.randrange(400), "EUR", "yes" if i else "no", r.choice("abc"), f"n{i % 6}" if i < 14 else "", f"m{i % 6}" if i < 14 else ""] for i in range(500)]
    head = ["id", "rarely_again", "always", "nearly_always", "abc", "few_a", "few_b"]
    t = table(head, rows)
    assert facts(t.cols[5], t.cols[6]).share == 1 and facts(t.cols[1], t.cols[3]).share > 0.99
    assert listed(t) == set()


def test_even_split_names_no_culprit():
    rows = airports() + [["ZZ", "One", "Land 1", 5], ["ZZ", "Two", "Land 1", 6]]
    t = table(HEAD, rows)
    rule = next(r for r in find(t) if (r.left, r.right) == (0, 1))
    split = breaks(t, rule)
    assert len(split) == 2 and all(b.expected is None for b in split)
    assert not suspects(t, [rule])


def test_empty_cells_are_not_breaks():
    rows = airports()
    for i in range(0, 200, 3):
        rows[i][2] = ["", "NULL", "n/a", "?"][i % 4]
    t = table(HEAD, rows)
    rule = next(r for r in find(t) if (r.left, r.right) == (0, 2))
    assert rule.breaks == 0 and rule.rows == 800 - 67


def test_measure_matches_a_count_by_hand():
    f = facts([1, 1, 1, 2, 2, 2], [1, 1, 2, 3, 3, 3])
    # group one: 1/3 * (4+1) = 5/3, group two: 3, so 6 - 14/3 disagree; luck gives (1 - 14/36) * 6/5 * 4
    assert f.broken == pytest.approx(4 / 3) and f.expected == pytest.approx((1 - 14 / 36) * 6 / 5 * 4)
    assert f.held == 5 and f.score < f.mu < 1


@pytest.mark.parametrize("sep,code", [(";", "utf-8"), ("\t", "utf-8-sig"), ("|", "cp1252"), (",", "utf-16")])
def test_messy_files(tmp_path, sep, code):
    p = tmp_path / "x.csv"
    rows = airports()
    lines = [sep.join(map(str, r)).replace("Town 3", "Málaga") for r in rows]
    lines.insert(5, "stray")
    lines.insert(9, sep.join(["a"] * 9))
    p.write_bytes(("\r\n".join([sep.join(HEAD), *lines]) + "\r\n").encode(code))
    t = read(p)
    assert t.names == HEAD and t.rows == 800 and t.uneven == [7, 11]
    assert "Málaga" in t.words[1] and ("code", "town") in listed(t)


def test_quoted_line_breaks_keep_line_numbers():
    t = read(io.StringIO('a,b\n"x\ny",1\nz,2\n'))
    assert list(t.lines) == [2, 4] and t.text(0, 0) == "x\ny"


def test_bad_files(tmp_path, capsys):
    (tmp_path / "e.csv").write_text("")
    (tmp_path / "b.csv").write_bytes(b"PK\0\0\1")
    for n in ("e.csv", "b.csv", "none.csv"):
        assert main(["find", str(tmp_path / n)]) == 2
        assert "rulefind:" in capsys.readouterr().err
    with pytest.raises(TableError):
        read(tmp_path / "e.csv")


def test_large_table_is_sampled_then_counted_in_full():
    rows = airports(6000)
    rows[4321][1] = "Wrong"
    t = table(HEAD, rows)
    rule = next(r for r in find(t, sample=1500) if (r.left, r.right) == (0, 1))
    assert rule.rows == 6000 and rule.breaks == 1


def test_command_output(tmp_path, capsys):
    out = tmp_path / "bad.csv"
    assert main(["find", str(SALES), "--json", "--out", str(out)]) == 0
    got = json.loads(capsys.readouterr().out)
    assert len(got["suspects"]) == 7
    saved = list(csv.DictReader(open(out)))
    assert {int(r["line"]) for r in saved} == {43, 129, 205, 290, 352, 433, 514}
    small = tmp_path / "s.csv"
    small.write_text("a,b\n" + "x,1\ny,2\n" * 20)
    main(["find", str(small)])
    assert "table is small" in capsys.readouterr().out
    main(["find", str(small), "--at", "0.8"])
    assert "a decides" in capsys.readouterr().out


def test_demo(tmp_path):
    out = tmp_path / "i.html"
    r = subprocess.run([sys.executable, "-m", "rulefind.cli", "demo", "--out", str(out)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "7 places to look at" in r.stdout
    assert "http" not in out.read_text() and "<script" not in out.read_text()
