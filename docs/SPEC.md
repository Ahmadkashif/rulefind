# rulefind: spec

**User.** Someone handed a table with no notes, who wants to know which columns follow from which, and which rows look wrong.

A rule here means: one column decides another. Whenever two rows have the same airport code, they should have the same airport name.

## Acceptance criteria

1. Given a CSV, it lists the rules between single columns, best first, with the number of rows behind each and the number that break it.
2. A rule that holds only by luck is left out: columns that hardly repeat, columns that are nearly always the same, and columns filled in on a few rows only.
3. A rule is still found when a few rows break it, and those rows are listed with line number, value and expected value. When a group is split evenly it says it cannot tell which value is right.
4. Messy files work: other separators, empty cells, uneven rows, large files.
5. Measured on public tables with rules marked by hand, on whole tables kept aside, against simpler ways of picking rules.

## Out of scope

Rules that need two columns together. Rules between tables. Rules about order or arithmetic. Deciding what a rule means: a pattern in the data is a hint, and a person has to confirm it.
