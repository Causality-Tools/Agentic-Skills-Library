---
name: forecast
description: Projects a count or total forward a stated number of periods, starting from naive baselines, back-testing every method on periods it had not seen, scoring point error and how often its intervals held, and reporting a forecast only with that track record and never beyond the horizon tested. Use when asked what to expect next week or month, to project demand, volume or workload, or whether a forecasting method is any good. Not for filling in recent periods that are still arriving (use reporting-lag) or for judging the effect of a past change (use estimate-effect).
metadata:
  category: Analyse
  version: "0.1"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A forecast-cases; Team B forecasting, forecast-evaluation"
---

# Forecast

Answers: **What should we expect over the next few periods, and how well has this method done before?**

## When to use

A series of counts or totals by day, week or month, and a question about the next few periods. Also to judge a
forecast someone else made: score it the same way.

Not for: recent periods that are still filling in (`reporting-lag`); describing the past (`time-series`); "what
if we change something" (a scenario, not a forecast: say so and state the assumption); the effect of a past
change (`estimate-effect`).

## Needs

- Dated records, or a series table with one row per period (from `time-series`). Enough history to train and then to
  test: about 5 months of days for 14 days ahead, 72 weeks for 4 weeks ahead, 7 years of months for 3 months
  ahead with a yearly pattern. The script says what it needs when there is too little.
- The last period whose figure is final. Periods after it are left out.
- Python with pandas and numpy.
- A person confirms: what is being forecast and for whom; the horizon they need; the period (day, week, month);
  whether anything known is about to change (a launch, a closure, a holiday).

## Steps

1. **Look at the series first.** Plot or tabulate it. Note the repeating pattern (weekday, month), the trend, any
   breaks or changes of definition, and gaps. A break inside the history means back-testing across it tests the
   wrong thing: start after it or say so.
2. **Cut off the incomplete end.** Recent periods that are still receiving records look like a fall, and a
   forecast will carry that fall forward. Set `--last-complete` from `reporting-lag` or from the person; only periods that end on
   or before it are used. Run without it once: the script warns when the last periods look low. The forecast
   starts the period after `--last-complete`, not after the extract: add the held-back periods to `--horizon`,
   state the dates covered, and note that the `total` row spans them all, held-back periods included.
3. **Back-test before forecasting.** Run `scripts/backtest.py` on dated records, or on a series table with
   `--date period_start --value count --where "group=(all)"` and `--freq` set to the table's period (`--season` is
   the cycle length in periods: 7 for days, set it for weeks or months). At every origin each method sees only the earlier
   periods and forecasts the next `--horizon`. Four methods run: last value, same period last cycle, drift, and
   one simple model (the average cycle shape with a damped trend). The first three are the baselines to beat.
4. **Read `backtest_scores.csv`** for the row `each period` and the row `total`:
   - `rel_mae` and `rel_wis`: error against the seasonal baseline on the same targets. Over 0.95 means the model
     has not earned its place: use the baseline. The script applies this rule.
   - `cover95`: how often the 95% interval held the outcome, with its own range. `width95`: how wide it had to be.
     Read them together: an interval can hold by being uselessly wide.
   - `bias`: a method that runs high or low throughout.
   - By horizon: error grows with distance. Find where it stops beating the baseline.
   - A method can beat the baseline period by period and not on the total, or the reverse. The script applies
     the rule to each, so the `total` row of `forecast.csv` may come from another method than the rows above it
     and need not be their sum. Quote the row that matches what the person will use.
5. **Forecast, with the record attached.** `forecast.csv` gives each period and the total over the horizon, each
   with 80% and 95% intervals taken from the back-test errors. Take the total from the `total` row: adding up the
   daily limits gives the wrong interval.
6. **State the conditions.** A forecast assumes the recent pattern continues. Name what would break it and any
   known coming change. Say that the track record is from the past and that the method was the best of four on
   that past.
7. **Write up** the forecast, the horizon, the method, its record against the baseline, coverage, the last
   complete period, and what was assumed. Add one dated line to `logs/decisions.md`. Keep `forecast.csv`: when the
   periods arrive, score it.

To test a different model, write it as a function of the history that returns the next periods, add it beside
the four, and let the same back-test judge it. [references/scoring.md](references/scoring.md) explains the
scores and the traps.

## Outputs

All in `outputs/forecast/`.

- `forecast.csv`: `period, h, method, forecast, lower95, upper95, lower80, upper80, tested_cover95`. The last row
  is the total over the horizon.
- `backtest_scores.csv`: `method, h, n, mean_actual, bias, mae, rel_mae, wis, rel_wis, cover95, cover95_lo,
  cover95_hi, cover80, width95`. `h` is `each period`, `total`, or a horizon step.
- `backtest_trials.csv`: every scored forecast. `method, origin, h, estimate, lower, upper, lower80, upper80,
  truth`. Ready for `method-check`.

## Rules

- No forecast without a back-test, and no back-test score without the baseline beside it.
- Never forecast further than the horizon tested.
- A method sees nothing from after its origin: not the data, not a setting tuned on the whole series, not a
  revision made later.
- Compare methods on the same targets, as a ratio of average scores. Never average per-target ratios.
- Never judge a method only on the periods where the outcome turned out high or low.
- A scenario is labelled as a scenario, with its assumption. It has no track record.
- Report the interval, not just the line, and say how often such intervals held.

## Stop and ask

- The series is too short for the horizon asked. Offer a shorter horizon, or shorter periods if each would
  still hold 5 or more events.
- `cover95_hi` for the chosen method is under 0.95: the intervals are too narrow. Say so beside the forecast.
- No method beats last value and same period last cycle by 5%: report the baseline and say the series has no
  more signal than that.
- The last 3 periods total under 70% of usual and no last complete period was given.
- Fewer than 30 origins were scored: the record is too thin to choose a method or trust an interval.
- A known change falls inside the horizon, or a break falls inside the history.

## Next

`method-check` on `backtest_trials.csv` for coverage by horizon (the reference gives the command); `quantify-uncertainty` to rate the figures;
`result-review` before the forecast informs a decision; `data-report` or `build-dashboard` to present it.
