# Status: done

- **Tests:** `16 passed` (`uv run pytest`)
- **Demo:** `uv run rulefind demo`, under a second, offline

| Criterion | Evidence |
|---|---|
| 1. Lists rules, best first, with rows and breaks | `test_finds_the_rules_and_only_those`, `test_measure_matches_a_count_by_hand` |
| 2. Leaves luck out | `test_luck_is_left_out` |
| 3. Survives mistakes and names them | `test_rules_survive_mistakes_and_the_mistake_is_named`, `test_a_wrong_key_is_blamed_once_not_every_cell_it_decides`, `test_even_split_names_no_culprit` |
| 4. Messy files | `test_messy_files`, `test_empty_cells_are_not_breaks`, `test_quoted_line_breaks_keep_line_numbers`, `test_bad_files`, `test_large_table_is_sampled_then_counted_in_full` |
| 5. Measured on tables kept aside | `study/test.json`, README |

## Known gaps

- Only rules from one column to one other.
- Tables under about 200 rows need a lower `--at`.
- Four kept-aside tables are few, and 14 of their 23 rules come from one of them.
