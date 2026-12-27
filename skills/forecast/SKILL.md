---
name: forecast
description: Projects a count or total forward a stated number of periods, starting from naive baselines, back-testing every method on periods it had not seen, scoring point error and how often its intervals held, and reporting a forecast only with that track record and never beyond the horizon tested. Use when asked what to expect next week or month, to project demand, volume or workload, or whether a forecasting method is any good. Not for filling in recent periods that are still arriving (use reporting-lag) or for judging the effect of a past change (use estimate-effect).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A forecast-cases; Team B forecasting, forecast-evaluation"
---

# Forecast

Answers: **What should we expect over the next few periods, and how well has this method done before?**

## When to use

A series of counts or totals by day, week or month, and a question about the next few periods. Also to judge
a forecast made elsewhere: score it the same way.

Not for: recent periods that are still filling in (`reporting-lag`); describing the past (`time-series`); "what
if we change something" (a scenario: say so and state the assumption); the effect of a past change
(`estimate-effect`).

## Needs

- Dated records, or a series table with one row per period (from `time-series`). Enough history to train and
  test: about 5 months of days for 14 days ahead, 72 weeks for 4 weeks, 7 years of months for 3 months with a
  yearly pattern. The script says what it needs when there is too little.
- The last period whose figure is final. Python with pandas and numpy.
- A person confirms: what is being forecast and for whom; the horizon they need; the period (day, week, month);
  whether anything known is about to change (a launch, a closure, a holiday).

## Steps

1. **Look at the series first.** Note the repeating pattern (weekday, month), the trend, gaps, and any break or
   change of definition. Back-testing across a break tests the wrong thing: start after it or say so.
2. **Deal with the incomplete end.** Periods still receiving records look like a fall, and a forecast carries
   it forward. Set `--last-complete` from `reporting-lag` or from the person: only periods ending on or
   before it are used, and the forecast starts the period after it, not after the extract. Then either:
   - add the held-back periods to `--horizon`, so the forecast covers them too; or
   - join `reporting-lag`: `--adjusted outputs/reporting-lag/adjusted.csv` (`adjusted_periods.csv` for weeks or
     months) puts the periods it adjusted into the history at their adjusted value, and the forecast starts
     after them. Coverage from an adjusted start has not been measured: the output says so, and so must you.

   Ask which dates the total must cover: set `--total-from` and `--total-to` (steps of the horizon) to them.
3. **Back-test before forecasting.** Run `scripts/backtest.py` on dated records, or on a series table with
   `--date period_start --value count --where "group=(all)"` and `--freq` set to the table's period (`--season` is
   the cycle length in periods: 7 for days, set it for weeks or months). At every origin each method sees only
   the earlier periods and forecasts the next `--horizon`. Four methods run: last value, same period last cycle,
   drift, and one simple model (the average cycle shape with a damped trend). The first three are baselines.
4. **Read `backtest_scores.csv`** for the row `each period` and the row `total`:
   - `rel_mae` and `rel_wis`: error against the seasonal baseline on the same targets. Over 0.95, the model has
     not earned its place: the script uses the baseline.
   - `cover95`: how often the 95% interval held the outcome, with its own range. `width95`: how wide it had to
     be. Read them together: an interval can hold by being uselessly wide.
   - `bias`: a method that runs high or low throughout. By horizon: where it stops beating the baseline.
   - A method can beat the baseline period by period and not on the total, or the reverse. The rule is applied
     to each, so the `total` row may come from another method than the rows and then differs from their sum.
     Its `covers` and `note` give its dates, its method, and what the rows add up to.
5. **Forecast, with the record attached.** `forecast.csv` gives each period and the total, each with 80% and 95%
   intervals taken from the back-test errors. Quote the `total` row for a total, with its `covers` dates: adding
   up the rows' limits gives the wrong interval.
6. **State the conditions.** A forecast assumes the recent pattern continues. Name what would break it. Say
   that the record is from the past and the method was the best of four on that past.
7. **Write up** the forecast, the dates covered, the method, its record against the baseline, coverage, the
   last complete period, and the assumptions. Add a dated line to `logs/decisions.md`. Keep `forecast.csv`:
   when the periods arrive, score it.

[references/scoring.md](references/scoring.md) explains the scores, the total, the adjusted start, every option
of the script, the traps, and how to add a model of your own for the same back-test to judge.

## Outputs

All in `outputs/forecast/`.

- `forecast.csv`: `period, h, method, forecast, lower95, upper95, lower80, upper80, tested_cover95, covers, note`.
  The last row is the total over the window asked for; `covers` gives the dates of each row.
- `backtest_scores.csv`: `method, h, n, mean_actual, bias, mae, rel_mae, wis, rel_wis, cover95, cover95_lo,
  cover95_hi, cover80, width95`. `h` is `each period`, `total`, or a horizon step.
- `backtest_trials.csv`: every scored forecast. `method, origin, h, estimate, lower, upper, lower80, upper80,
  truth`. Ready for `method-check`.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- No forecast without a back-test; no back-test score without the baseline beside it.
- Never forecast further than the horizon tested: the script refuses a total that runs past `--horizon`.
- A method sees nothing from after its origin: no data, no setting tuned on the whole series, no later
  revision.
- Compare methods on the same targets, as a ratio of average scores, never an average of ratios.
- Never judge a method only on periods where the outcome turned out high or low.
- A scenario is labelled as one, with its assumption. It has no track record.
- Report the interval, not just the line, and how often it held.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/forecast.json`, passed with `--config`. Never add it yourself.

- The series is too short for the horizon (exit 2). Offer a shorter horizon, or shorter periods if each would
  still hold 5 or more events.
- `intervals-too-narrow`: `cover95_hi` of a chosen method is under 0.95. Accepted, say so beside the forecast.
- `no-method-beats-baseline`: nothing beats the baselines by 5%, for the periods or for the total. Accepted, the
  baseline is reported: say the series has no more signal than that.
- `tail-looks-incomplete`: the last 3 periods total under 70% of usual and no `--last-complete` was given.
- `part-period`: weeks or months with no `--last-complete`. `empty-periods`: a summed value with periods that
  have no rows, taken as zero.
- `few-origins`: fewer than 30 origins scored, too thin to choose a method or trust an interval.
- A known change falls inside the horizon, or a break inside the history.

## Next

`method-check` on `backtest_trials.csv` for coverage by horizon (command in the reference);
`quantify-uncertainty` to rate the figures; `result-review` before the forecast informs a decision;
`data-report` or `build-dashboard` to present it.
