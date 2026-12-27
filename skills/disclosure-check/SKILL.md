---
name: disclosure-check
description: Checks tables of counts and other aggregates before they are published, so no figure reveals a person or a small group - a minimum count below which a figure is withheld, rounding to a base, extra withheld figures so a hidden one cannot be worked back from totals, the risk from subtracting overlapping tables or successive releases, and a record of the rules applied, with a proof. Use when a summary table, chart, map or dashboard about people is about to be published or shared outside the team, or when asked about small numbers or suppression. Not for row-level data (use protect-personal-data).
metadata:
  category: Protect privacy
  version: "0.2"
  origin: "New in this library"
---

# Disclosure check

Answers: **can anyone work out something about a person or a small group from the figures we are about to publish?**

## When to use

- A table, chart, map or dashboard of counts, rates, sums or averages about people is about to leave the team.
- A new release follows an earlier one, or several tables break the same people down in different ways.
- Not for row-level data (`protect-personal-data`). Not needed for figures that are not about people or small
  organisations, such as sensor readings or stock levels.

## Needs

- Each table as it would be published, and the counts behind it: for a rate, a sum or an average, the number of
  people behind every figure.
- Every other table and earlier release of the same data that readers can see.
- Python with pandas, numpy and scipy. [scripts/disclosure_check.py](scripts/disclosure_check.py) handles one
  two-way table of counts at a time.
- From a person: the minimum count, the rounding base, and whether a zero is safe to show. These are policy. If
  the organisation or the data agreement sets them, use those.

## Steps

1. **List what will be public together**: every table, chart and map in the release, earlier releases, and each
   filter a reader can apply on an interactive page. Each view a filter can produce is a table.
2. **Design out the risk first.** Prefer one fixed release at one level of detail. Merge categories with tiny
   totals, drop a breakdown nobody needs, use longer periods, hold back the latest period if it is still
   filling. Read [references/disclosure-rules.md](references/disclosure-rules.md) for the reasoning, the
   differencing patterns and the choice of numbers.
3. **Draft `config/disclosure-check.json`** from [assets/disclosure-check.json](assets/disclosure-check.json) and
   ask, in one message: minimum count (5 and 10 are common), rounding base (1 for none), zeros shown or not. The
   person sets `"confirmed": true` with their name in `confirmed_by`.
4. **Write each table of counts** as a CSV: first column the row labels, one column per category, whole numbers,
   no totals. Keep these drafts out of `outputs/`, in `data/work/disclosure-check/`. From a long table with one
   row per combination, such as `summary.csv` of `summarise-data`:
   `python scripts/count_table.py --in <long.csv> --rows <col> --cols <col> --value numerator --where measure=<name> --where group_by=<a>+<b> --out data/work/disclosure-check/<table>.csv`
   (`--where` keeps the rows where a column equals a value; `--check` writes nothing).
5. **Check.** `python scripts/disclosure_check.py --in <counts.csv> --out outputs/disclosure-check --config
   config/disclosure-check.json --check`. It prints how many figures are withheld as small, how many more so that
   none can be worked back, and the proof result. It writes nothing.
6. **If more than a quarter of the figures would be withheld, go back to step 2.** A table of gaps says little.
7. **Apply.** The same command without `--check`. Add `--previous <earlier counts.csv>` when an earlier release
   of the same table exists: a figure that changed by less than the minimum is withheld too.
8. **Carry the result to everything built on those counts.** A rate, sum, average, bar or shaded area is withheld
   wherever its count is. Compute published rates from the published figures.
9. **Check across tables by hand**: the same figure must be withheld everywhere it appears, and no two published
   tables may differ by a small group (step 1's list). The script does not do this for you.
10. **Record and report**: the rules, the counts withheld and the proof, from `<table>.disclosure.json`, into
    `logs/decisions.md`. Publish the rules with the table.

## Outputs

- `outputs/disclosure-check/<table>.published.csv`: the table with totals, rounded, withheld figures shown as `[c]`.
- `outputs/disclosure-check/<table>.disclosure.csv`: `row, column, status, published, range_low, range_high`. Status is `published`,
  `small`, `difference`, `secondary` or `not_published`. The range is what a reader could work out for a withheld
  figure. It never holds a withheld value.
- `outputs/disclosure-check/<table>.disclosure.json`: input checksum, rules, counts by status, and the proof.
- `commands.json` beside the files of each script: the command that wrote each, and the stop rules accepted.

## Rules

- Never publish a figure whose count is from 1 to the minimum less 1, in a cell or in a total.
- Never withhold one figure in a row or column that has a published total: it is the total minus the rest.
- Never publish before the proof passes. The script writes nothing if it fails.
- Never show a withheld figure another way: not in a chart, a tooltip, a footnote, a rate or the text.
- Never mark a withheld figure as 0 or leave it blank. Use the marker and explain it under the table.
- The draft counts are not for release. Only the `published` file leaves.
- The script proves one two-way table safe. It may withhold more figures than the fewest that would do, and it
  knows nothing of any other table: step 9 is yours.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/disclosure-check.json`. Never add it yourself.

- `cannot-be-made-safe`: some figure cannot be protected in this layout. Merge categories or drop a
  breakdown. This rule cannot be accepted.
- `over-quarter-withheld`: more than 25% of the figures in a table would be withheld (step 6).
- `small-total`: a row or column total is itself below the minimum count.
- An earlier release or an overlapping table exists and its counts cannot be found.
- The table holds sums or averages where 1 contributor could make up most of a figure (see the reference).
- The table has 3 or more dimensions or subtotals within rows: the script does not cover it.

## Next

`data-report`, `build-dashboard` or `publish-to-wiki` with the published file. `result-review` before it informs a decision.
