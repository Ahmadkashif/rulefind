"""Run on the made-up shop table and write one self-contained page."""
import json
import time
from html import escape as e
from importlib.resources import files
from pathlib import Path

from .cli import grouped, report, say
from .rules import facts, find, suspects
from .table import read

CSS = """
:root{--ink:#14213d;--soft:#5b6785;--grid:#d5ddeb;--mark:#ffe45c;--bad:#c1121f;--blue:#1d4ed8}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:#fff;font:16px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif}
main{max-width:1060px;margin:0 auto;padding:40px 20px 64px}
h1{font-size:clamp(28px,4.6vw,46px);line-height:1.1;letter-spacing:-.025em;margin:0 0 14px;max-width:17em}
.lead{font-size:18px;max-width:42em;color:var(--soft);margin:0 0 34px}h2{font-size:23px;letter-spacing:-.01em;margin:46px 0 6px}
p{max-width:46em}.note{color:var(--soft);margin:0 0 16px}
.map{display:grid;grid-template-columns:1fr 1fr;gap:12px 40px;margin:0;padding:0;list-style:none}
.map li{display:flex;align-items:center;gap:10px;border-top:1px solid var(--grid);padding:12px 0 0}
.map b{flex:none;background:var(--ink);color:#fff;padding:3px 10px;font:600 14px ui-monospace,Menlo,Consolas,monospace}
.map svg{flex:none}.map div{display:flex;flex-wrap:wrap;gap:6px}.map i{font:14px ui-monospace,Menlo,Consolas,monospace;border:1px solid var(--ink);padding:2px 9px}
.sheet{overflow-x:auto;border:1px solid var(--grid)}table{border-collapse:collapse;font:13px/1.3 ui-monospace,Menlo,Consolas,monospace;width:100%}
th,td{border:1px solid var(--grid);padding:7px 9px;text-align:left;white-space:nowrap}th{background:#f1f4fa;font-weight:600}td:first-child,th:first-child{background:#f1f4fa;color:var(--soft);text-align:right}
td.bad{background:var(--mark);color:var(--bad);font-weight:700}td.bad small{display:block;color:var(--ink);font-weight:400;font-size:12px;margin-top:2px}
.luck{margin:0;padding:0;list-style:none}.luck li{border-top:1px solid var(--grid);padding:9px 0}.luck code{font:14px ui-monospace,Menlo,Consolas,monospace}
.dots{display:grid;grid-template-columns:15em 1fr;gap:12px 18px;align-items:center;margin-top:18px}
.dots span{font-weight:600}.dots small{display:block;color:var(--soft);font-weight:400}.dots div{display:flex;flex-wrap:wrap;gap:4px}
.dots u{width:17px;height:17px;background:var(--blue)}.dots u.x{background:none;border:2px solid var(--bad)}
@media(max-width:680px){.map{grid-template-columns:1fr}.dots{grid-template-columns:1fr;gap:4px}.dots div{margin-bottom:14px}main{padding-top:26px}}
"""
ARROW = '<svg width="30" height="10" viewBox="0 0 30 10" aria-hidden="true"><path d="M0 5h26M21 1l5 4-5 4" fill="none" stroke="#14213d" stroke-width="1.6"/></svg>'


def lucky(t, rules):
    """Pairs that hold on nearly every row and were still left out, one per left column."""
    listed, out = {(r.left, r.right) for r in rules}, []
    for i, a in enumerate(t.cols):
        for j, b in enumerate(t.cols):
            if i == j or (i, j) in listed:
                continue
            f = facts(a, b)
            if f.rows and f.share >= 0.985 and (f.left < f.rows or f.rows < t.rows):
                if f.rows < t.rows / 10:
                    out.append((i, j, f"holds, but only {f.rows} of {t.rows} rows have a {t.names[i] if sum(map(bool, a)) < t.rows else t.names[j]}"))
                elif f.right == 1:
                    out.append((i, j, f"holds, but {t.names[j]} is always {t.text(j, 0)}"))
    seen, keep = set(), []
    for i, j, why in out:
        kind = why.split("but ")[1]
        if kind not in seen:
            seen.add(kind)
            keep.append((i, j, why))
    return keep


def run(out: Path):
    data = files("rulefind") / "data"
    start = time.perf_counter()
    t = read(str(data / "sales.csv"))
    rules = find(t)
    bad = suspects(t, rules)
    print("Made-up shop table with seven mistakes put in on purpose\n")
    print(report(t, rules, bad, 20))
    rows = ""
    for s in bad:
        cells = "".join(f'<td class="bad">{e(t.text(c, s.row))}<small>{"expected " + e(s.expected[c]) if len(s.cells) == 1 and c in s.expected else "one of these two"}</small></td>' if c in s.cells else f"<td>{e(t.text(c, s.row) or '')}</td>" for c in range(2, len(t.names) - 2))
        rows += f"<tr><td>{t.lines[s.row]}</td>{cells}</tr>"
    rule_map = "".join(f"<li><b>{e(t.names[left])}</b>{ARROW}<div>{''.join(f'<i>{e(t.names[r.right])}</i>' for r in rs)}</div></li>" for left, rs in grouped(t, rules))
    luck = "".join(f"<li><code>{e(t.names[i])} {'&rarr;'} {e(t.names[j])}</code> {e(why)}.</li>" for i, j, why in lucky(t, rules))
    res = json.loads((data / "results.json").read_text())
    total = lambda way: [sum(r["listed, real"][way][k] for r in res) for k in (0, 1)]
    dots = ""
    for way, name, how in (("rulefind", "rulefind", "better than luck, with thin evidence marked down"), ("better than luck (mu)", "Better than luck", "a known measure, same cut-off"), ("holds on 99% of rows", "Holds on 99% of rows", "the usual shortcut"), ("holds on every row", "Holds on every row", "misses rules with a mistake in them")):
        n, ok = total(way)
        dots += f"<span>{name}<small>{how}. {ok} real, {n - ok} not</small></span><div>{'<u></u>' * ok}{'<u class=x></u>' * (n - ok)}</div>"
    real, spoilt = sum(r["real rules"] for r in res), [r["changed on purpose"] for r in res]
    add = lambda k: sum(s[k] for s in spoilt)
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>rulefind</title><style>{CSS}</style><main>
<h1>Every table has rules nobody wrote down. This finds them, and the rows that break them.</h1>
<p class="lead">Below is a made-up shop table: {t.rows} sales, {len(t.names)} columns, seven mistakes put in on purpose. rulefind was given nothing but the file.</p>
<h2>Which column decides which</h2><p class="note">Know the value on the left, and you know the values on the right.</p><ul class="map">{rule_map}</ul>
<h2>{len(bad)} rows that break a rule</h2><p class="note">The marked cell is the one that explains the most broken rules in its row.</p>
<div class="sheet"><table><tr><th>line</th>{"".join(f"<th>{e(n)}</th>" for n in t.names[2:-2])}</tr>{rows}</table></div>
<h2>Left out, because it is only luck</h2><ul class="luck">{luck}</ul>
<h2>On real tables</h2><p class="note">Four public tables that were kept aside while building. People had marked {real} real rules in them. A full square is a rule they marked, an empty one is a pair they did not.</p>
<div class="dots">{dots}</div>
<p>I also changed {add("cells"):,} cells in those tables to a wrong value. rulefind named {add("changed cells named"):,} of them, and offered the right value for {add("right value offered"):,}.</p></main></html>"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"\nwrote {out} in {time.perf_counter() - start:.1f} s")
    return 0
