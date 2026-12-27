---
name: reporting-lag
description: Corrects recent counts that look low because records are still arriving - measures the lag between when something happened and when it was recorded, estimates how complete each recent day is, adjusts with intervals, and shows adjusted beside raw. Use when the latest days or weeks dip, when asked for a nowcast, whether a recent fall is real, how many records are still to come, or how complete recent data are. Not for building the series (use time-series), projecting future periods (use forecast), or time between two events of an item (use durations).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A nowcast-cases; Team B nowcasting"
---

# Reporting lag

Answers: **How many of the latest records are still to arrive, and what will the recent counts be once they have?**

## When to use

Counts by the date something happened fall away in the latest days, and each record also carries the date it was
recorded (entered, logged, first received).

Not for: events that are never recorded at all (that is missing data, not lag); the count series itself
(`time-series`); future periods (`forecast`); how long items take to finish (`durations`).

## Needs

- One row per record with two ISO dates: when it happened and when it was first recorded. A "last updated" date
  will not do. Without a recorded date, dated snapshots of the counts can stand in (see the reference).
- The as-of date: the day the data were extracted.
- At least 200 records, and history at least three times the longest lag.
- Python with pandas and numpy.

## Steps

1. **Look.** Confirm with the person what each date means. Count rows with a date missing, and rows recorded
   before they happened.
2. **Check.** Run
   `python scripts/lag_adjust.py --in <table> --out outputs/reporting-lag --event-col <col> --record-col <col> --as-of <date> --check`.
   Without `--as-of` the last recorded date is used.
   It prints the mean lag, completeness by age in days, how far the recent lag pattern differs from the whole
   history, and a back-test: the method replayed at earlier cut-off dates and compared with what finally arrived.
3. **Decide whether to adjust.** If the latest day is already 95% complete, say no adjustment is needed and stop.
   If a stop condition below is met, do not adjust; report the raw counts with the incomplete days marked.
4. **Set the choices** and record them in `logs/decisions.md`: the floor (default 0.5: a day under half complete
   is not adjusted), `--max-lag` if the default (the lag 99% of records arrive within) is wrong for the data, and
   `--window <days>` to learn the lag from recent history only. Use a window only when recording is known to
   have changed and the whole window lies after the change. The rest (`--reps`, `--seed`, `--level`,
   `--backtest`, `--week-start`) are in the script's first lines and the reference.
5. **Run** without `--check`. Add `--period W` or `--period M` for period totals. To repeat a run, keep the
   settings in `config/reporting-lag.json` (same names, with underscores) and pass `--config`.
6. **Present adjusted beside raw**, always: the observed count, the adjusted count with its interval, and the
   completeness. Mark `too early` days as such; do not fill them in. Quote the back-test in one line, for example
   "replayed at 12 earlier dates, raw counts were 13% low and adjusted counts 0.3% low".
7. **Hand on.** Give `time-series` and `forecast` the last date at least 95% complete, which the script prints.
   `forecast` also reads `adjusted.csv` (or `adjusted_periods.csv`) through its `--adjusted` option, to start
   from the adjusted days instead of forecasting them.

Read [references/method.md](references/method.md) before explaining the method, when the back-test or the drift
check fails, or when working from snapshots, by group, or with sparse counts.

## Outputs

All in `outputs/reporting-lag/`:

- `adjusted.csv`: one row per recent day. `date`, `age_days`, `observed`, `completeness`, `adjusted`, `lower`,
  `upper`, `status` (`adjusted`, `too early`, `none seen yet`).
- `adjusted_periods.csv` (with `--period`): `period_start`, `period_end`, `observed`, `adjusted`, `lower`, `upper`,
  `status`.
- `completeness.csv`: `age_days`, `share_arriving`, `completeness`, `completeness_recent`.
- `backtest.csv`: `cut_off`, `days_adjusted`, `observed`, `adjusted`, `final`, `days_inside_interval`.
- `method.json`: settings, row counts, mean lag, longest lag kept, share arriving later, last date at least 95%
  complete, drift, back-test summary.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- Adjusted never replaces raw. Every table and chart shows both, and says which is which.
- A day below the floor is `too early`. It gets no adjusted value, however much someone wants one.
- A day with nothing observed is not scaled up: zero times anything is zero. It gets an upper limit only.
- A period total's interval comes from the script's summed draws, never from adding daily limits.
- The adjustment covers lag only. Records that never arrive are outside it; say so.
- State the assumption with every adjusted figure: the latest days will fill in the way earlier days did.
- Later analysis keeps the observed column. Adjusted counts are estimates and must stay labelled as such.
- The run is seeded: the same input and settings give the same output.
- A pass on the drift check and the back-test does not prove the lag is steady. A slowdown in the last few weeks
  cannot be seen, because its slow records have not arrived: in testing, a 70-day window that straddled a change
  passed both checks and still read 30% low. Ask whether recording changed; do not rely on the checks alone.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/reporting-lag.json`, passed with `--config`. Never add it yourself.

- `recorded-before-happened`: any record is dated as recorded before it happened. `clean-dates` first.
- `lag-pattern-drift`: the recent lag pattern differs from the history by more than 0.05 in completeness at any age.
- `backtest-off`: in the back-test the adjusted total is more than 5% from the final total, or the 95% interval
  held the final count on fewer than 85% of days.
- `late-arrivals`: more than 5% of records arrive after the longest lag kept.
- The recording process changed inside the history used (a new system, a backlog cleared, a holiday shutdown).
  If the time since the change is under three times the longest lag, do not adjust: no window can be used yet.
- Fewer than 200 usable records, or history shorter than three times the longest lag (the script exits 2).

## Next

`time-series` with the last complete date, or to plot adjusted beside raw; `forecast` once recent periods are settled;
`method-check` to test the adjustment on data with a known answer; `data-report` to present it.
