---
name: summarise-data
description: Turns records into summary tables and defined measures - counts, proportions, rates and ratios by group, each with its numerator, denominator and interval, and standardised values when groups differ in make-up. Use when asked to summarise, tabulate, count by group, or work out a rate (such as an attack rate), share, percentage or key figures from a table. Not for counts over time (use time-series), time between two dates (use durations), or the share ending in an outcome while many items are still open (use outcome-rates).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A aggregate, indicators; Team B B2_epi_case-counts, B2_epi_descriptive-epi, b2-attack-rate"
---

# Summarise data

Answers: **How many, what share and what rate, by group, and how sure is each figure?**

## When to use

A table of records needs turning into counts, shares, rates or ratios by group, for a report, a dashboard or a decision.

Not for: counts by day, week or month (`time-series`); time between two dates (`durations`); a share where many
items have no outcome yet (`outcome-rates`); counts by area on a map (`spatial-summary`); bid win rates
(`win-loss-review`); counting what interviewees said (`user-interviews`).

## Needs

- One table where each row is one item (order, ticket, reading, visit), from `data/ready/` or a given file.
- For a rate: a table of the population or exposure (customers, staff, sites, hours) with the same group columns
  and covering the same period.
- Python with pandas, numpy and scipy.
- A person to confirm the measure table before anything is computed.

## Steps

1. **Look.** State the row count, what one row is, and the candidate group columns with their distinct values and
   missing counts. If the row key (`_row`, or the table's own identifier) repeats, stop: `find-duplicates` comes first.
2. **Draft the measure table** in `config/measures.json` (copy `assets/measures.json`). One entry per measure, with
   name, type, numerator rule, denominator rule and a note. Rules are lists of `[column, operator, value]`; operators
   are `==`, `!=`, `in`, `not in`, `>`, `>=`, `<`, `<=`, `missing`, `present`. Pick the type by what the denominator is.

   | Type | Denominator | Interval |
   |---|---|---|
   | `count` | none | none: it counts the rows held |
   | `proportion` | rows that include every numerator row | Wilson |
   | `rate` | a population or exposure the rows are not part of, times `per` | exact Poisson |
   | `ratio` | another count that does not contain the numerator | Wilson on a/(a+b), transformed |

   A rate takes `"exposure": {"file": <table>, "column": <name>}`; that table must carry the group columns (leave
   `file` out to sum a column of the same rows, such as hours). `group_by` is a list of groupings, each a list of
   columns; the overall total is always added. For every measure, say where rows with a missing value go: in the
   denominator, or in neither count.
3. **Confirm.** Show the measure table and the groupings and ask, in one message, whether each definition is right.
   The person sets `"confirmed": true` with their name in `confirmed_by`. Never set it yourself.
4. **Check.** Run `python scripts/summarise.py --in <table> --out outputs/summarise-data --config config/measures.json --check`.
   It prints the rows each rule matches, rows with a missing value in a rule column, and missing group values. It
   writes nothing. Fix the rules, not the data.
5. **Compute.** Run the same command without `--check`. It refuses without the confirmed flag.
6. **Standardise when make-up differs.** If the groups being compared differ in a factor that also moves the measure
   (region A is mostly one channel, region B another), add a `standardise` entry: `compare` is the groups, `over` is
   the factor. Report the crude and the standardised value side by side, and say what the standard is.
7. **Read the result before reporting.** Group rows add up to the total for every grouping (the script checks and
   stops if not). Every estimate sits inside its interval. Rows flagged `small` are unstable.
8. **Report** each figure as estimate, interval, numerator and denominator, for example "12.4% (95% interval 11.1 to
   13.8; 310 of 2,500)". Add one line to `logs/decisions.md` for each definition a person decided.

Read [references/intervals.md](references/intervals.md) before choosing between a proportion and a rate, before
standardising, or before comparing two groups.

## Outputs

- `outputs/summarise-data/summary.csv`: one row per measure and group. Columns `measure`, `type`, `group_by`, one
  column per group variable (blank means all), `numerator`, `denominator`, `estimate`, `lower`, `upper`, `per`,
  `interval` (the method, or the reason there is none), `small`, `note`.
- `outputs/summarise-data/measures.csv`: the measure dictionary written from the config, so the definitions and the
  numbers cannot drift apart. Columns `measure`, `type`, `numerator_rule`, `denominator_rule`, `per`, `interval`, `note`.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- A missing group value is its own group, `(missing)`. It is never dropped, so groups always add up to the total.
- Totals come from summed counts. Never average the groups' percentages or rates.
- Never invent a denominator. No population by a group means no rate by that group; the script leaves it out.
- A count has no interval because it is not an estimate. Say so; do not attach one.
- Overlapping intervals are not a test. Say "no clear difference" and give both intervals, or compare properly
  (see the reference). For "did a change cause this", use `estimate-effect`.
- A rate describes recorded events. If recording differs between groups, say so beside the comparison.
- Outputs hold aggregates only: no names, identifiers or row keys.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/measures.json`. Never add it yourself.

- `rule-column-missing`: a measure's rule column is missing in more than 5% of rows.
- More than 10% of numerator rows fall in a group with no population or exposure.
- `denominator-under-30`: the overall denominator is under 30. List the items instead of summarising.
- A group has a numerator under 5 or a denominator under 30 and its figure would be a headline.
- `groups-do-not-add-up`: the groups do not add up to the total, or a proportion comes out above 1. A definition is wrong.
- `empty-stratum`: standardising leaves a group with an empty stratum. Choose a coarser factor or do not standardise.

## Next

`disclosure-check` before any table with small counts leaves the team; `data-report` or `build-dashboard` to present
it; `quantify-uncertainty` for intervals on figures derived from these.
