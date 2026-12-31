# rulefind

Tables follow rules that nobody wrote down, such as each airport code having one airport name. rulefind reads a CSV, finds these rules, and points at the cells that break them.

![Rules found in a made-up shop table, and the seven rows that break them](demo/screenshot.png)

## Quick start

```sh
uv run rulefind demo                              # made-up shop table, writes demo/index.html
uv run rulefind find table.csv
uv run rulefind find table.csv --out suspects.csv # save every suspect cell
```

```
store_city decides
  store_id        600 rows       1 break it  (and the other way round)
  region          600 rows       1 break it

7 places to look at
  line 43: store_city is 'Marlo', expected 'Pellam', as in 69 other rows with store_id 'S06'
```

`--json` prints everything. A table with 115,000 rows and 15 columns takes about ten seconds, and one with a million rows about 20.

## How it works

1. **Count.** For each pair of columns, how often do two rows with the same value on the left disagree on the right?
2. **Compare with luck.** If nearly every row says "EUR", agreement means little. The count is divided by the disagreement you would see if the columns had nothing to do with each other. This is a known measure called mu (Piatetsky-Shapiro and Matheus, 1993).
3. **Mark down thin evidence.** Three extra breaks are added to every pair before it is judged. A rule seen in thousands of rows does not notice. A "rule" that rests on 20 rows falls out.
4. **Blame the fewest cells.** One wrong code breaks every rule that starts from it. So the cell that explains the most broken rules in its row is named, not all the others. If two cells explain it equally well, both are named.

Everything is counting. No language model is used, and nothing leaves your computer. Tables over 100,000 rows are judged on a random part first, and each rule found is then counted on every row.

## Measured results

The benchmark is a set of public tables in which the authors marked the real rules by hand ([Parciak and others](https://zenodo.org/records/8098909)). I chose the settings on three tables. The results are for four other tables, scored once after the settings were fixed.

| Four kept-aside tables, 23 marked rules | Listed | Marked as real | Not marked |
|---|---|---|---|
| **rulefind** | 30 | 23 | 7 |
| mu, same cut-off | 34 | 23 | 11 |
| Holds on 99% of rows | 46 | 23 | 23 |
| Holds on every row | 37 | 20 | 17 |

On the three practice tables rulefind listed 32 pairs and all 32 were marked. mu listed 37, and the 99% rule 42.

**Finding wrong cells.** I changed 7,556 cells in the kept-aside tables to another value from the same column. These mistakes are synthetic.

| | |
|---|---|
| Changed cells that rulefind named | 7,226 (96%) |
| Changed cells with the right value offered | 7,098 (94%) |
| Places named in all | 7,335 |
| Cells named without the blame step | 9,711 |
| Rules still listed after the damage | 30 of 30 |
| Of those 30, rules that still held on every row | 2 |

**How to read this**

- Most of the gain over the 99% rule comes from mu, which is not my idea. Marking down thin evidence took the extras from 11 to 7.
- "Not marked" does not always mean wrong. One of the 7 is that a subgenus decides its genus, which is true in biology. Another says that the first name decides the gender in a table of made-up tax payers.
- Of the 23 rules, 14 come from one table and one table has a single rule. Four tables are few, so expect other tables to differ.
- Two thirds of the changed cells are in one table, which is very clean. In the messiest one, 760 of 1,005 were named.
- I had seen the list of marked rules, for all tables, before building. I had not seen how any method scored on the kept-aside tables one by one, but I had seen scores for the whole benchmark together while choosing this project.

## Limits

- A rule in the data is a hint. It may be a habit of this one file. In the demo the price "decides" the product, only because no two products cost the same.
- One column deciding one other. Rules that need two columns together, such as street and town deciding the postcode, are not found.
- Small tables cannot give enough evidence. Below about 200 rows even a perfect rule is not listed unless you lower `--at`.
- If a mistake is more common than the right value, the right value gets blamed.
- A cell whose left value appears only once cannot be checked.

## Reproduce

```sh
uv run python scripts/fetch.py       # seven tables, about 215 MB
uv run python scripts/study.py dev && uv run python scripts/study.py test     # about a minute and a half
uv run pytest
```

Sources and licences: [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.
