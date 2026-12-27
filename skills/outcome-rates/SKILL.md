---
name: outcome-rates
description: Estimates the share of items that end in an outcome when many are still open (a fatality, failure or churn ratio) - naive, resolved-only and delay-adjusted versions, why they differ, which to quote, by group, with intervals. Use when asked what share fail, return, churn, escalate, default or are rejected while recent items have not finished, or why the rate looks lower for recent items. Not for a share where every item is finished (use summarise-data), how long items take (use durations), or recent counts that are low because records arrive late (use reporting-lag).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A severity-cfr, hospital-severity-burden; Team B B2_epi_cfr_skill, severity-estimation"
---

# Outcome rates

Answers: **What share of items end in this outcome, when many have not finished yet?**

## When to use

Each item starts on a date and later ends one way or another (an order is kept or returned, a ticket is resolved or
escalated, a loan is repaid or defaults), and on the day of the extract some items are still open.

Not for: finished items only (`summarise-data`); the time items take (`durations`); late-arriving records
(`reporting-lag`); whether a change altered the share (`estimate-effect`); win rates of bids (`win-loss-review`).

## Needs

- One row per item with a start date, an outcome column, and an end date for finished items, in ISO form.
- The as-of date: the day the data were extracted.
- A person to confirm what each outcome value means, which is the outcome of interest, and which values mean
  "finished". Every other value, blanks included, is treated as open.
- At least 20 items that ended in the outcome with usable dates. Python with pandas and numpy.

## Steps

1. **Look.** List the outcome column's distinct values with counts. Count items that are open, finished without an
   end date, with an end date but no closing outcome, and ending before they start.
2. **Confirm** the outcome of interest and the finished values with the person, in one message.
3. **Check.** Run
   `python scripts/outcome_rates.py --in <table> --out outputs/outcome-rates --start-col <col> --end-col <col> --outcome-col <col> --outcome <value> --closed <value,value> --as-of <date> --group <col> --check`.
   It prints the three estimates, how fast the outcome arrives compared with other endings, and what it would quote.
4. **Choose what to quote** from the `quote` column, and show all three whichever is chosen.

   | Situation | Quote |
   |---|---|
   | 2% or fewer items open | `naive`: the three agree |
   | More open, and at least half of eventual outcomes would have shown by now | `adjusted`, with its interval |
   | Under half would have shown, or under 10 items with the outcome or 10 finished otherwise | Nothing. Say it is too early; give naive as "at least" |

5. **Run** without `--check`. Record the outcome definition and the choice in `logs/decisions.md`. To repeat a
   run, keep the settings in `config/outcome-rates.json` (same names, with underscores) and pass `--config`.
6. **Test it on the past.** Run with an earlier `--as-of`, which hides everything later, into a second folder. Then
   run on only the items started by that date with the real as-of date: its naive share is the settled answer.
   Say whether the earlier interval held it.
7. **"Is it improving?"** Compare periods at the same maturity, never as they stand today. Take the period
   items started in (a column holding the start month, say) and judge each period on outcomes seen within the same number of
   days of its own start; leave out periods younger than that. Put an interval on the difference between two
   periods (`quantify-uncertainty`, `--compare`), not on each alone. The reference gives the steps. If a change
   has a known date, the question is `estimate-effect`'s.
8. **Report** as "8.3% of March's orders ended returned (95% interval 6.9% to 9.9%; 212 of 3,100 so far, 640 still
   open; delay-adjusted)". Say which estimate it is every time.

Read [references/estimators.md](references/estimators.md) before explaining why the three differ, comparing
periods, when groups finish at different speeds, or when open items look abandoned.

## Outputs

In `outputs/outcome-rates/`:

- `outcome_rates.csv`: one row per group and `(all)`. `group`, `items`, `with_outcome`, `finished_otherwise`, `open`,
  `mean_days_to_outcome`, `naive`, `naive_lower`, `naive_upper`, `resolved_only`, `resolved_lower`, `resolved_upper`, `adjusted`,
  `adjusted_lower`, `adjusted_upper`, `expected_seen`, `quote`, `note`.
- `timing.csv`: `days`, `outcome_seen_by`, `other_endings_seen_by`: the share of each kind of ending that has
  arrived by that age.
- `method.json`: settings, as-of date, row counts, exclusions, timing summary and the assumption.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- **Naive** (outcomes over all items) counts open items as if they will never have the outcome. While more than 2%
  are open it is a minimum, not the share.
- **Resolved-only** (outcomes over finished items) is right only if the outcome arrives as fast as other endings.
  It leans towards whichever ending arrives sooner. Never the headline.
- **Adjusted** divides the outcomes by the number of items old enough to have shown the outcome if they were going
  to. It assumes items finish at the pace earlier ones did.
- Naive and resolved-only bracket the truth only when the outcome arrives no later than other endings. When it
  arrives later, both are too low.
- Compare groups on the adjusted share, at the same as-of date. A group with newer items has more open and a lower
  naive share for that reason alone.
- This is the share among recorded items. If only some items are ever recorded, and those differ, say so.
- A difference between groups is "no clear difference" unless the intervals are well apart.
- The adjusted interval is slightly narrow: in tests with a planted share its 95% interval held the truth in 92
  to 95% of sets, least often when the outcome is slow compared with the length of history. Say so beside it.
- The run is seeded. Outputs hold aggregates only.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/outcome-rates.json`, passed with `--config`. Never add it yourself.

- `ends-before-start`: any item ends before it starts. `clean-dates` first.
- `half-recorded-endings`: more than 2% of items have an end date but no closing outcome, or the reverse.
- `too-early`: `expected_seen` is under 0.5, or a group has under 10 items with the outcome or 10 finished otherwise.
- `slow-outcomes`: the longest time to the outcome is more than half the history.
- `groups-differ-in-timing`: groups differ in mean days to the outcome by more than 20%. Run each separately.
- `follow-up-lost`: more than 2% of items have been open longer than any item has ever taken.
- The outcome's definition, or how items get closed, changed inside the period.

## Next

`durations` for the time-to-outcome itself; `method-check` to test the estimate against a known answer;
`quantify-uncertainty` when the share feeds another figure; `data-report` to present it.
