---
name: durations
description: Analyses the time between two dated events (lead time, cycle time, time to resolve, onset to outcome) - counts unfinished items as "longer than so far" instead of dropping them, allows for extracts that hold finished items only and for dates recorded to the day, and reports the median and the 80th and 95th percentiles with intervals, with fitted distributions compared. Use when asked how long something takes, for a turnaround or waiting time, or what share finish within a target. Not for the share ending in an outcome (use outcome-rates) or correcting recent counts (use reporting-lag).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A delay-distributions, estimate-delays; Team B delay-distribution, B2_epi_onset-to-outcome, b2-time-to-clinical-presentation"
---

# Durations

Answers: **How long does it take from one event to the next, counting the items that have not finished yet?**

## When to use

Lead time, cycle time, time to resolve, waiting time, length of stay, "what share are done within 5 days".

Not for: the share of items that end in a given outcome (`outcome-rates`); topping up recent counts that are still
arriving (`reporting-lag`); repairing dates (`clean-dates`); projecting forward (`forecast`); one incident's
write-up and its times (`incident-review`).

## Needs

- A table with one row per item, a start date and an end date. A blank end means not finished yet. Dates are clean
  ISO dates: the `<column>__clean` columns of `clean-dates`, or a table in `data/ready/`.
- Python with pandas, numpy and scipy.
- A person confirms, in one message of questions:
  1. Which two events, and that they mean the same thing in every row.
  2. The extract date: the last day the data are complete for.
  3. What the table holds: open and finished items, or finished items only.
  4. How time was recorded: two calendar dates, a count of completed whole days, or timestamps.
  5. Whether a blank end can also mean "will never finish" (cancelled, abandoned).

## Steps

1. **Look first.** Run
   `python scripts/duration_km.py --in <table> --start <col> --end <col> --extract <date> --out outputs/durations --check`
   (`duration_fit.py` takes the same five). It prints an audit whose rows add up to the table. An end before a
   start is a date error: it is left out, listed in `logs/issues.csv`, and goes back to `clean-dates`. Zero
   durations are kept; ask whether same-day finishes are real or an end date copied from the start.
2. **Name the sampling.** This decides the method; read [references/censoring-and-truncation.md](references/censoring-and-truncation.md) if unsure.

   | The table holds | The bias if ignored | Do |
   |---|---|---|
   | Open and finished items | Dropping open items makes durations look short | Step 3; `--mode censored` in step 4 |
   | Finished items only, up to the extract | Recent items appear only if they were quick | Step 4 with `--mode truncated` |
   | Finished items only, all started longer ago than any duration | None | Plain percentiles, and say why |

   Never apply both corrections to the same table.
3. **Headline: Kaplan-Meier.** Run `duration_km.py` without `--check`, with `--by` for groups and `--within` for
   targets. Report the median and the 80th and 95th percentiles with their intervals, and the share finished within
   each target. Never the mean alone: a few long items move it and unfinished ones are missing from it. "Not
   reached" is a result: say what share had finished by the longest follow-up.
4. **Fit a distribution only when one is needed**: the table is truncated, the tail runs past the follow-up, or
   another calculation needs the whole shape. Run `scripts/duration_fit.py` with `--recorded` set from answer 4
   (`day`, `floor` or `exact`). It fits lognormal, gamma and Weibull and writes three checks:
   - `fit_compare.csv`: AIC for each. A difference under 2 is no preference: report both tails.
   - `fit_curve.csv`: fitted beside the empirical curve, day by day. Read it.
   - `fit_sensitivity.csv`: the fit with no correction, and plain percentiles among items old enough to have nearly
     all finished. The second is in recorded whole days and should agree with the main fit to within a day.
5. **Check it is one distribution.** Rerun step 3 with `--by start:quarter` (or `start:month`, `start:year`) and by
   the main groups. If the median moves by more than its interval between periods, report by period: one pooled
   figure describes neither.
6. **Write up.** State the two events, the extract date, the audit counts, the method and what a blank end was
   taken to mean. Add one dated line to `logs/decisions.md`.

## Outputs

All in `outputs/durations/`.

- `duration_summary.csv`: `group, measure, unit, estimate, lower, upper, n, finished, open, note`. Measures are
  `median`, `p80`, `p95`, `finished_within_<days>`, `median_finished_only` (biased short, for contrast) and
  `open_longer_than_95pct_of_finished`.
- `km_curve.csv`: `group, time, at_risk, finished, censored, share_finished, lower, upper`.
- `duration_audit.csv`: `category, rows`, ending in `TOTAL`.
- `fit_compare.csv`: `family, parameters, p1, p2, loglik, aic, delta_aic, mean, median, p80, p95, max_gap,
  converged, chosen`, and `<measure>_lo`, `<measure>_hi` for the chosen family (bootstrap).
- `fit_curve.csv`: `day, empirical, lognormal, gamma, weibull`. `fit_sensitivity.csv`: `analysis, n, mean, median,
  p80, p95`.
- `logs/issues.csv`: one row per excluded record, and one counting the zero durations.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

Kaplan-Meier figures are in recorded days. Fitted figures are in continuous time, so under `--recorded floor` they
sit about half a day above the recorded ones.

## Rules

- An unfinished item is information, not a gap. Never drop it and never fill in its end date.
- Never report a median from finished items alone as the answer when open items exist.
- Each duration describes only the items that had the start event. Say who is left out.
- Groups with fewer than 30 items are flagged; fewer than 10 finished are not estimated.
- Show both intervals when comparing groups. Overlapping intervals settle nothing, and never mean "no
  difference". A before and after split is not evidence of cause: that is `estimate-effect`.
- Choose `--recorded` from how the data were made, not from which gives the better fit.
- In tests the 95% intervals of a `truncated` fit held the truth 92% of the time: slightly narrow. Kaplan-Meier
  percentile intervals on whole days held 96 to 100%: wider than they need be. Say which applies.
- Print counts and row keys only.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/durations.json`, passed to either script with `--config`. Never add it yourself.

- `end-before-start`: more than 2% of rows end before they start. `unreadable-dates`: more than 5% cannot be read.
- `zero-durations`: more than 20% of finished items have zero duration. Accept once same-day finishes are confirmed.
- `never-finishing`: `open_longer_than_95pct_of_finished` is over 0.05. Ask what a blank end means before quoting
  any percentile, and see `outcome-rates`.
- `few-finished`: fewer than 30 finished items (under 10, neither script runs).
- `dates-after-extract`: dates fall after the extract date. Also stop when that date is unknown.
- `no-family-fits`: the chosen family is more than 0.05 from the empirical curve. Report step 3 only.

## Next

`quantify-uncertainty` to rate the figures; `outcome-rates` for the share ending each way (it reads the same
table, so no file is handed on); `method-check` before trusting a fit on thin data; `data-report` to present it.
