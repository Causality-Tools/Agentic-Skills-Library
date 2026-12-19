# Designs for judging a change, and how to read them

Read this when the three designs disagree, when a check fails, or before explaining the result to someone.

## The question behind every design

The effect is the difference between what happened and what would have happened without the change. The second
half is never observed. Each design is one way of guessing it, and the result is only as good as the guess.

| Design | Guess at "without the change" | Good when | Fooled by |
|---|---|---|---|
| Before and after | The before-period level | Almost never on its own | Trend, season, outside events, regression to the mean |
| Interrupted series | The unit's own before-trend, carried forward | Long, steady before-period; no comparison exists | Anything else at the same date; a trend that was already bending |
| Difference in differences | The unit's before level, moved by the comparison's proportional change | A comparison that tracked the unit before the change | Something that hit only the changed unit; the change leaking to the comparison |
| Randomised trial | The control arm | Units were assigned by chance | Little, which is why it is the standard. If a trial is possible, run it |

## Reading the three rows of effect.csv

- **All three agree.** The trend is flat and little else moved. Quote `diff_in_diff`.
- **Before and after differs from the other two.** There is a trend or a season. This is the usual case, and the
  reason before and after is never quoted alone. On invented data with a planted 40% fall on a rising trend,
  before and after read 27% on average and its interval held the true value in 37% of 1,000 runs.
- **Interrupted series and difference in differences disagree.** Either the trend bent at about the change date
  for everyone (the comparison shows it, the unit's own trend cannot), or the comparison was itself disturbed.
  Look at `periods.csv`: plot `changed` and `comparison` on a log scale. Trust the comparison if the before-period
  checks passed.
- **The effect starts before the change date** (the "last 4 periods" check fails). People acted early, the date
  is wrong, or the unit was picked at a peak.
- **The effect fades.** Set `its_slope_change` in a new, exploratory plan, and report the step and the average
  over the after-period separately.

## What else could explain it

Ask each of these, and write the answer in the report even when it is "no".

1. **Another change at the same time.** A second release, a campaign, a price, staffing, a holiday, weather.
   Within two periods, the two cannot be separated: report the joint effect.
2. **Regression to the mean.** A unit chosen because it was at its worst will usually look better next period
   with no change at all. Ask why this unit and why then. A comparison chosen the same way is the only real fix.
3. **A change in counting.** A new form, a new definition, a new system or more effort to record will move the
   count without moving the thing counted. Check the volume of all records, not only the measure.
4. **Displacement.** The events moved to a neighbouring unit, product or time rather than stopping. Look at the
   comparison units one by one: a rise next door is a warning.
5. **Leakage.** The comparison partly received the change. The estimate is then too small.
6. **Incomplete recent periods.** Records still arriving make the latest periods look low, which reads as a fall.
   End the window before them.
7. **Anticipation and delay.** If the change needs time to act, set `washout_periods` in the plan, before looking.

## Choosing the comparison

Good: same kind of unit, same outside influences, untouched by the change, and moving in step beforehand.
`"comparison": "rest"` uses every row that is not the changed unit: stable, but only right if the rest is a fair
mirror. A named comparison (the same group in other areas, or other groups in the same area) is often closer.
Decide before looking. Then use the others as a robustness check, not as a menu.

The comparison is on the ratio scale: "without the change, the unit would have risen or fallen by the same
percentage as the comparison". For counts this is usually more believable than "by the same number", because a
unit twice the size moves by twice as many. If levels are similar the two scales give nearly the same answer.

## How the intervals are made, and how far to trust them

- `before_after` and `diff_in_diff`: the ratio is taken from period sums. Its spread comes from how much the
  period-by-period ratio actually varies, on the log scale, with a t multiplier whose degrees of freedom reflect
  the number of periods. Nothing assumes the counts are Poisson.
- `interrupted_series`: a log-linear model with a step at the change, fitted by quasi-Poisson. The standard error
  is the wider of two: one scaled for over-dispersion and never below Poisson, one robust to serial correlation
  (Newey-West). The step-and-slope average is simulated from the fitted coefficients.

Tested on invented data with a known effect, 500 to 600 runs each, 35 periods before:

| Situation | `diff_in_diff` 95% interval held | `interrupted_series` held |
|---|---|---|
| 18 periods after, independent counts | 95% | 98% |
| 8 periods after | 96% | 96% |
| Shocks shared by all units each period | 96% | 96% |
| The changed unit's own shocks carry over from period to period (correlation 0.5) | 90% | 91% |

So: with serial correlation in the changed unit the intervals are too narrow. `checks.csv` reports the
correlation of one period with the next; over 0.3, use longer periods (which weakens the correlation) and say the
interval is optimistic. A resampling interval was also tried and dropped: it held only 90% with 8 periods after.

### The correction for periods that carry over

`"serial_correlation_lags": L` in the plan (0 or absent: none) widens the `before_after` and `diff_in_diff`
intervals. On each side of the change, the variance of the period terms takes in their covariance with the terms
up to L periods away, weighted 1 - lag / (L + 1) (Newey-West). It is never allowed below the plain variance, so the
option can only widen an interval. The before-period checks use the same variance. Set it in the plan, before
the plan is confirmed: it is a choice like the window, and must not be made after seeing the effect.

Measured on 4,000 invented datasets for each row, through this script's own function: weekly counts of about 14
for the changed unit and 42 for the comparison, a planted ratio of 0.70, and noise of standard deviation 0.20 on
each unit's log rate, independent between the units. Share of 95% `diff_in_diff` intervals that held the planted
ratio, with its own 95% interval:

| Periods before, after | Correlation | No lags | 1 lag | 3 lags |
|---|---|---|---|---|
| 27, 20 | 0 | 94.8% (94.0 to 95.4) | 95.5% | 95.6% (94.9 to 96.2) |
| 27, 20 | 0.5 | 85.8% (84.6 to 86.8) | 88.1% | 89.5% (88.5 to 90.4) |
| 52, 52 | 0.5 | 86.0% (84.9 to 87.0) | 89.1% | 91.4% (90.5 to 92.2) |
| 12, 12 | 0.5 | 87.3% (86.2 to 88.3) | 89.5% | 89.6% (88.6 to 90.5) |

So 3 lags close between a third and three fifths of the gap and cost almost nothing when periods are independent (the
interval is about 4% wider). They do not reach 95%: with few periods there is too little data to measure how far
a shock carries. A fourth lag added nothing at 27 and 20 periods. Scaling the variance by the correlation of one
period with the next was also tried and reached 91% to 93%, no better in kind. Use 3 lags when carry-over is
expected, prefer longer periods, and say beside the result that the interval is still likely to be too narrow.
This was not measured for the `interrupted_series` design, for correlation other than 0 and 0.5, or on real data.

## What this skill does not do

- **Changes that reached different units at different dates.** Estimate each unit against units not yet changed,
  separately, or ask a statistician: pooling staggered starts in one model can give a wrong sign.
- **A weighted blend of comparison units** built to track the changed unit. Useful when no single comparison
  fits; needs many before-periods and care.
- **Adjustment for other measured causes.** If something measurable also changed (volume, mix, price), model the
  rate per unit of it, or split by it, rather than hoping it cancels.
- **Effects on individuals.** Comparing people who took something up with people who did not is a different
  problem: those who choose differ from those who do not.

## Words for the report

"Events in [unit] were 29% lower than expected from the comparison (95% interval 15% to 42% lower), about 80 fewer
over 18 weeks. This assumes [unit] would otherwise have moved in proportion to [comparison], which held in the 35
weeks before. It does not rule out something else that affected only [unit] from that date. No other change was
reported within two weeks."

## The plan's keys

The script takes `--in`, `--out`, `--config` (the plan) and `--check`. In the plan: `date_column`; `value_column`
(null counts rows); `treated` (column and values of the changed unit) and `comparison` (`rest`, the same form, or null for none);
`change_date`, `window_start`, `window_end`; `period_days` (7); `washout_periods` (0, left out after the change);
`its_slope_change` (false); `seasonal_period` (0 for none); `serial_correlation_lags` (0); `accept`.
