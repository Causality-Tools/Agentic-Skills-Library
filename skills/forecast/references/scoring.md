# Scoring forecasts: what the numbers mean and how they mislead

Read this when choosing between methods, when coverage looks wrong, or before adding a model of your own.

## The back-test

A forecast can only be judged against what happened. So pretend to stand at each past date in turn (an origin),
hide everything after it, forecast, then uncover and score. Rolling the origin forward one period at a time gives
hundreds of scored forecasts from one series.

The test is only honest if the method at each origin could have been run on that day:

- **No later data.** Not the values, and not anything computed from them: a seasonal shape, a growth rate, a
  setting chosen because it scored best over the whole series.
- **Data as it stood then.** If figures are revised or keep arriving, the method at the origin should see what was
  known at the origin. If only the final figures exist, the back-test flatters every method at short horizons:
  say so, and cut the incomplete end off the live forecast.
- **Score against the final figure**, the same for every method.

## The scores

| Score | What it is | Read it as |
|---|---|---|
| `bias` | Mean of actual minus forecast | Above zero: the method runs low. Compare with `mean_actual` |
| `mae` | Mean absolute error | Typical miss, in the units of the data |
| `rel_mae` | MAE divided by the baseline's MAE on the same targets | Under 1 beats the baseline. 0.80 is a fifth less error |
| `cover95`, `cover80` | Share of outcomes inside the interval | Should be near 0.95 and 0.80 |
| `width95` | Mean width of the 95% interval | Smaller is better, given coverage is right |
| `wis` | Weighted interval score | One number for point and interval together; smaller is better |
| `rel_wis` | WIS divided by the baseline's | Under 1 beats the baseline |

The weighted interval score, for a median `m` and intervals `[l, u]` at levels `1 - a` (here a = 0.2 and 0.05):

```
interval score(a) = (u - l) + (2/a) * (l - y if y < l) + (2/a) * (y - u if y > u)
WIS = ( 0.5 * |y - m| + sum over a of (a/2) * interval score(a) ) / (number of intervals + 0.5)
```

It rewards narrow intervals and fines each miss by how far out the outcome fell. A method cannot improve it by
quoting intervals wider or narrower than it believes, which is what makes it a fair score.

## How the intervals are made

At an origin, the interval for horizon `h` is the forecast plus the 2.5% and 97.5% points of the method's own
errors at horizon `h`, taken only from earlier origins whose targets had already happened. At least 40 such
errors are needed, so the first origins are not scored. The quantiles carry a small-sample correction so that
40 errors still give 95%.

With `--scale sqrt` errors are divided by the square root of the forecast before pooling and multiplied back
after. Counts vary more when they are larger, and this keeps weekday and weekend intervals in proportion. Use
`--scale abs` for anything that is not a count.

The total is forecast and back-tested as its own target. Daily errors partly cancel and partly move together,
so the interval for a total is neither the sum of the daily intervals nor obtainable from them.

## The total: what it covers, and why it can differ from the rows

- **Window.** By default the total covers every step of the horizon, the held-back periods included. When the
  person needs other dates, `--total-from` and `--total-to` name the first and last step: with 1 period held
  back and the next 14 days wanted, `--horizon 15 --total-from 2 --total-to 15`. The window is scored in the
  back-test as its own target (the rows `total` of `backtest_scores.csv`), and a window that runs past
  `--horizon` is refused with exit 2: nothing is forecast further than was tested.
- **Method.** The 5% rule is applied to the periods and to the total separately. When they choose different
  methods, the total is not the sum of the rows: in the library's test data the total over 21 days was 480 by
  `seasonal_naive` while the daily rows by `profile_trend` added up to 446. Neither is a mistake. The `note` of
  the total row and a printed line give both figures and both methods; `covers` gives the dates.
- **Which to quote.** The `total` row for a total, with its interval and its dates. The rows for a single
  period or a chart. Never a sum of the rows presented as the total, and never a sum of their limits.

## Starting from an adjusted series

Holding back the incomplete periods costs horizon: the forecast must first cover days that have already
happened. `--adjusted` uses `reporting-lag`'s estimates of those days instead. It reads `adjusted.csv` (days) or
`adjusted_periods.csv` (weeks, months) from the same run that gave `--last-complete`, and needs that option.

- The periods straight after `--last-complete` that `reporting-lag` adjusted join the history at the series
  value times adjusted over observed, up to the first period it did not adjust (too incomplete, or no
  records). The forecast starts after them. A series kept with `--where` or summed with `--value` is scaled the
  same way, which assumes it arrives as late as the whole.
- The forecast is made three times: from the adjusted values, and from their lower and upper limits. Each limit
  written is the widest of the three, so the interval allows for the adjustment being off.
- The back-test is unchanged: it uses final periods only. So `tested_cover95` is the record of the method from a
  final start. **Coverage from an adjusted start was not measured.** Every row's `note` says so. To measure it,
  the series as it stood at each past date is needed (`reporting-lag` back-tests its own adjustment that way).

## Options of the script

| Option | Default | What it sets |
|---|---|---|
| `--freq` | `D` | The period: `D`, `W` or `M` |
| `--season` | 7 | Length of the repeating pattern in periods; 1 for none |
| `--horizon` | 14 | Periods ahead to test and to forecast |
| `--scale` | `sqrt` | How errors are pooled: `sqrt` for counts, `abs` for anything else |
| `--min-train` | 12 cycles, at least 24 periods | Periods before the first origin |
| `--last-complete` | none | Last period whose figure is final |
| `--adjusted` | none | `reporting-lag`'s adjusted table, as above |
| `--total-from`, `--total-to` | 1, the horizon | Steps the total covers |
| `--value`, `--where` | none | Sum a column instead of counting rows; keep one series of a table |
| `--config` | none | The file whose `"accept"` list names the stop rules a person accepted |
| `--check` | off | Score and print, write nothing |

Because the errors used are always older than the forecast scored, `cover95` is a real test. It can still come
out wrong, and that is information:

- **Too low.** The series has become more variable, or the method is drifting. Say the intervals are too narrow.
- **Too high with wide intervals.** An old disturbance is still in the error pool.

## Traps

1. **The incomplete end.** The last few periods are low because records are still arriving. A forecast from them
   projects a fall that is not real. On the test data, leaving the unfinished last fortnight in lowered the
   14-day forecast from 318 to 218.
2. **Overlapping targets.** Forecasts from neighbouring origins for the same horizon share most of their luck.
   250 origins at a 14-step horizon are nearer 18 independent trials than 250. The range on `cover95` allows
   for this roughly, by dividing the count by the horizon. Do not read the third decimal.
3. **Winner's optimism.** The method chosen because it scored best will score a little worse in future. With four
   methods the effect is small; with forty it is not. Fix the candidate list before looking.
4. **Slicing by what happened.** Scoring only the periods that turned out high (the peaks, the bad weeks) always
   favours the method that forecasts high. Slice by things known at the origin: horizon, weekday, season.
5. **Averaging ratios.** Compare methods by the ratio of their mean scores on the same targets. The mean of
   per-target ratios is dominated by targets where the baseline happened to be nearly right.
6. **Series of very different size.** When scoring several series together, the largest decides the result.
   Score each, or score on the log of count plus one, taking logs of forecasts and outcomes before scoring.
   Never take the log of a score.
7. **A close fit to the past.** A model can follow history exactly and forecast badly. Only held-out scores count.
8. **Beyond the horizon.** Error grows with distance and nothing here says how fast beyond the tested horizon.

## Adding a model

Write `f(history, H, m)` returning the next `H` values from a numpy array of past values, with `m` the cycle
length. Fix its settings beforehand. Add it to `METHODS` in a copy of the script under the project's
`scripts/`. It earns its place if `rel_wis` and `rel_mae` are under 0.95 for the row that matters, and
`cover95` is not worse. The bundled model fixes its own settings at 8 cycles and a damping of 0.9: they were not
tuned on any series.

On the test data (385 daily counts, weekly pattern, slow trend, 248 origins, 14-day horizon) the bundled model
had 0.80 of the seasonal baseline's error per day with 95% intervals holding 95%, but was no better than the
baseline on the 14-day total (1.05). A method can win on one target and not on another, so the script applies
the 5% rule to each on its own: there the daily rows came from the model and the total from the baseline.

## Scoring a forecast made elsewhere

Put it in a table with `estimate, lower, upper, truth` and a column for horizon or origin, and run
`method-check`. Ask what data it could see when it was made, and score the baselines on the same targets.

`backtest_trials.csv` is already in that form. Score one method at a time and never pool the total with single
periods, which are on another scale: `--where "method=profile_trend" --by h --cluster origin`. Neighbouring
origins overlap (trap 2), so the range it gives for coverage is narrower than it should be.
