---
name: time-series
description: Builds an honest count series from dated records - one chosen date, a stated period, empty periods filled with zero, partial and still-filling periods flagged, a labelled moving average, and a growth rate with doubling or halving time and intervals. Use when asked for counts per day, week or month (a curve of new cases), a trend, a moving average, whether something is growing or shrinking, or how fast. Not for correcting the latest periods (use reporting-lag), projecting forward (use forecast), or judging whether a change made a difference (use estimate-effect).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A temporal-date-series, estimate-transmission; Team B B2_epi_epi-curve, rt-estimation"
---

# Time series

Answers: **How did the count change over time, and how fast is it changing now?**

## When to use

Dated records (orders, tickets, readings, visits) need counting by day, week or month, with a trend a reader can trust.

Not for: adjusting recent counts that are still filling in (`reporting-lag`); forecasts (`forecast`); the effect of a
change (`estimate-effect`); time between two dates (`durations`); rates per population (`summarise-data`).

## Needs

- A table with one row per item and at least one date column in ISO form (`clean-dates` first if not).
- The date the data were extracted.
- Python with pandas, numpy and scipy.
- A person to confirm which date defines the series, and the period.

## Steps

1. **Look.** For every date column give the share missing, the first and last date, and what it records: when the
   thing happened, or when it was recorded. Count rows dated after the extract date.
2. **Choose the date.** Use when it happened to describe activity, and when it was recorded to describe workload.
   If the chosen date is missing in more than 20% of rows, say so and show a second series by the other date. Never
   fill a missing date from another column. Ask the person to confirm.
3. **Choose the period.** Days for a span under 60 days, weeks from 60 days to a year, months beyond. State the week
   start (Monday unless told otherwise). Daily counts with a weekly rhythm need weeks or a 7-day average to be read.
4. **Set the range.** `--end` is the extract date, so empty days up to it count as zero. `--start` is the first day
   records could exist. Without them the range is the first to last date seen.
5. **Hold back what is still filling.** Take from `reporting-lag` the last date at least 95% complete (run it
   first: it reads the records, not this series) and pass it as `--last-complete`: every period holding a later day is marked provisional. With no recorded date to
   measure it, ask the person for a number of periods (`--hold-back`). Never guess zero.
6. **Check, then run.**
   `python scripts/build_series.py --in <table> --out outputs/time-series --date-col <col> --period W --end <date> --last-complete <date> --check`
   prints rows used, missing and out-of-range dates, and the flags. Run again without `--check` to write the files.
   Add `--group <col>` for one series per group, `--ma 7 --ma-kind trailing` for the average, `--growth-window <n>`
   for the number of complete periods in the fit (default 8), `--week-start TUE` for weeks that do not start on
   Monday. To repeat a run, keep the settings in `config/time-series.json`
   (same names, with underscores) and pass `--config`.
7. **Read `growth.csv` before quoting it.** Quote a rate only with its window and interval. If `direction` is
   `no clear change`, say that; do not quote a doubling or halving time. If `curvature_p` is under 0.05 the trend
   bends inside the window: shorten the window or report each side of the bend.
8. **Report** the series with partial and provisional periods marked, the average with its label, and growth as
   "about 4% a week (95% interval 1% to 7%) over the 8 weeks to 22 November". Record the date, period and hold-back
   decisions in `logs/decisions.md`.

Read [references/growth.md](references/growth.md) before choosing a growth window or explaining the fit.

## Outputs

- `outputs/time-series/series.csv`: `period_start`, `period_end`, `group` (`(all)` is the total), `partial`,
  `provisional`, `count`, `moving_average`, `ma_kind`.
- `outputs/time-series/growth.csv`: one row per group. `window_start`, `window_end`, `periods`, `events`,
  `rate_per_day`, `lower`, `upper`, `pct_per_7_days`, `pct_lower`, `pct_upper`, `direction`, `measure`
  (`doubling_days` or `halving_days`), `days`, `days_lower`, `days_upper`, `dispersion`, `weekday_terms`,
  `curvature_p`, `note`.
- `outputs/time-series/method.json`: the settings, the date range, and counts of rows used, missing and excluded.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- A period with no records is a row with zero. A period outside the data's range is not a zero and is not shown.
- The first and last periods are flagged `partial` when the range does not cover them. Never compare a partial
  period with a full one.
- A moving average is labelled trailing or centred with its length. It is blank where its window touches a
  partial or provisional period. A trailing average lags the series by half its length.
- A fall in provisional periods is not a fall. Say the periods are still filling.
- Fit growth to counts per period, never to running totals.
- Rows with a missing date are counted and reported, never dropped silently. Groups, `(missing)` included, add up to
  the total in every period.
- These are counts. If the population or the way of recording changed over the range, say so beside the trend.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/time-series.json`, passed with `--config`. Never add it yourself.

- `date-missing`: the chosen date is missing in more than 20% of rows. `not-iso-date`: any value is not an ISO date.
- `dated-after-extract`: more than 1% of rows are dated after the extract date (`--end`).
- `growth-window-thin`: the growth window of the total has fewer than 6 complete periods or fewer than 30 events.
- `trend-bends`: `curvature_p` of the total is under 0.05. `counts-jump`: its `dispersion` is above 4 (counts jump
  more than chance allows: look for batch loading or duplicates).
- `groups-do-not-add-up`: the groups do not add up to the total in some period.
- The hold-back is unknown and the latest periods are lower than those before them.

## Next

`reporting-lag` to adjust the provisional periods; `forecast` to project; `estimate-effect` if the question is
whether something changed the trend; `data-report` or `build-dashboard` to present.
