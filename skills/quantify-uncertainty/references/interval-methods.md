# Which interval for which figure

Read this at step 2, for the kind of figure in hand. Every method here gives a 95% interval for sampling
uncertainty and assumes independent units unless it says otherwise. `z` is 1.96; `stats` is `scipy.stats`.

## By kind of figure

### A share: k of n have the property

Wilson score interval.

```
centre = (p + z^2/(2n)) / (1 + z^2/n)            p = k/n
half   = z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n)
```

Works at k = 0 and k = n, where the textbook `p ± z*sqrt(p(1-p)/n)` gives a zero-width interval. With no events
in n the upper limit is close to 3/n. Fails when rows cluster: use the cluster bootstrap, or divide n by the
design effect (below) first.

### A count, or a rate per unit of exposure: k events over exposure T

Exact Poisson limits for the count, then divide by T.

```
lower = stats.chi2.ppf(0.025, 2*k) / 2          (0 when k = 0)
upper = stats.chi2.ppf(0.975, 2*k + 2) / 2
```

Fails when events come in bursts (several per incident, busy days), which is common: the interval is then too
narrow. Check by comparing the variance of counts across periods with their mean; if the variance is well above
the mean, take the spread from the periods (a t interval on per-period rates, or a bootstrap of periods).

A count of everything in scope (all orders last month) is not an estimate and has no interval, unless it is
being read as a guide to the process that produced it. Say which is meant.

### A mean

`mean ± stats.t.ppf(0.975, n-1) * sd / sqrt(n)`.

Fails with strong skew and fewer than about 50 units (costs, durations, anything with a long tail): bootstrap,
or work on the log scale and report a geometric mean, saying so. For durations with unfinished items use
`durations`.

### A median or other percentile

Distribution-free, from order statistics. Sort the n values; for the percentile p (0.5 for the median):

```
l = int(stats.binom.ppf(0.025, n, p))            lower limit is the l-th smallest value
u = int(stats.binom.ppf(0.975, n, p)) + 1        upper limit is the u-th smallest value
```

If l is 0 or u exceeds n, the sample is too small for a 95% interval at that percentile: say so. Coverage is at
least 95% and often more. Or use `bootstrap.py --stat median`.

### A ratio of two independent shares or rates (how many times higher)

Work on the log scale, then exponentiate the limits.

```
shares a/n1 against b/n2:   se(log ratio) = sqrt(1/a - 1/n1 + 1/b - 1/n2)
rates  a/T1 against b/T2:   se(log ratio) = sqrt(1/a + 1/b)
limits = ratio * exp(± z * se)
```

Fails when a or b is under about 5, and when either is 0. Then say the ratio cannot be estimated, or bootstrap.

### A ratio of two totals over the same rows (cost per order, events per visit)

Numerator and denominator move together, so their separate intervals cannot be combined. With y and x per unit
and R = sum(y)/sum(x):

```
e = y - R*x                                       per unit
se(R) = sd(e) / (sqrt(n) * mean(x))
```

or `bootstrap.py --stat ratio --value y --over x`, by unit.

### A difference between two independent groups

- Means: `d ± t * sqrt(se1^2 + se2^2)`, with Welch's degrees of freedom.
- Shares: Newcombe's interval, built from each share's Wilson limits (l1, u1) and (l2, u2):

```
lower = d - sqrt((p1 - l1)^2 + (u2 - p2)^2)       d = p1 - p2
upper = d + sqrt((u1 - p1)^2 + (p2 - l2)^2)
```

Never judge a difference by whether two intervals overlap. Intervals can overlap when the difference is clear.
Compute the interval of the difference.

### A difference on the same units (before and after, two methods on the same items)

Take the difference per unit first, then a mean and t interval of those differences. Treating the two columns as
independent groups throws away the pairing and usually gives an interval that is far too wide.

### A model's coefficient or fitted value

The model's own standard error is right only if its assumptions hold. Check, in order: are rows independent (if
not, cluster-robust errors or a cluster bootstrap); is the spread what the model assumes (counts more variable
than Poisson need a scaled or robust error); was the model chosen by looking at these data (then the interval is
too narrow, and only a bootstrap that repeats the choosing is honest).

For anything computed from several coefficients (a predicted value, a percentage change, a ratio of fitted
totals), draw the coefficients together from their estimated covariance, compute the quantity per draw, and take
percentiles.

An interval for the average and an interval for one new observation are different things. A forecast of next
week's count needs the second, which adds the scatter of single outcomes around the average. See `forecast`.

### The output of a pipeline (an adjusted count, a fitted percentile, a score)

Bootstrap the whole pipeline by independent unit: resample, rerun every step, collect the output. If a step is
too slow, say what was held fixed and that the interval is narrower than it should be.

## Things that change the choice

**Clustered rows.** Orders within customers, readings within sensors, staff within sites. The effective number
of observations is nearer the number of clusters than the number of rows.

```
design effect = 1 + (average cluster size - 1) * intra-cluster correlation
effective n   = n / design effect
```

Simplest safe route: `bootstrap.py --cluster <unit>`. Tested on invented data with 40 sites of 12 rows whose
rows resemble each other: see the end of this page for how often each way held the true value.

**Weights.** With weights w the effective sample size is `sum(w)^2 / sum(w^2)`. Use it in place of n, or use
survey software for a designed sample.

**Many figures at once.** Of 20 true 95% intervals, one will miss on average. A league table's top and bottom are
the entries most likely to be there by luck. If the reader will pick out extremes, either say the comparison is
exploratory or widen each interval to the level `1 - 0.05/m` for m figures.

**Small numbers.** Under 5 events, give the count and the interval and no percentage. Check `disclosure-check`
before publishing small cells.

**Trend over time.** Consecutive periods are not independent. Use `time-series` for growth rates and
`estimate-effect` for a change.

## When the bootstrap is wrong too

- Fewer than about 30 independent units: percentile intervals come out too narrow.
- Maxima, minima and very high percentiles: the resamples cannot go beyond the data.
- A statistic that is not smooth (a median of heavily tied values): the interval is coarse but usable.
- Data with a trend or carry-over between periods: resampling single periods breaks the link. Resample blocks.
- A biased estimator stays biased. `bias` in `bootstrap.csv` reports the gap between the resample mean and the
  estimate; if it is more than a quarter of `se`, say so and prefer a method made for the figure.

## Tested

`bootstrap.py` run end to end on invented data, 40 sites of 12 rows, sites differing from each other:

| Figure | Resampling sites (`--cluster`) | Resampling rows |
|---|---|---|
| Mean | 93% (90 to 96) | 59% (54 to 65) |
| Share | 94% (90 to 96) | 87% (83 to 90) |

Share of 300 runs in which the 95% interval held the true value, with the range that share could lie in.
Resampling rows gave an interval less than half as wide as it should be for the mean.

The formulas on this page were checked the same way, 4,000 runs each: percentile by order statistics 97%, exact
count 95% to 99% (wider than needed when the count is small), difference of two shares 95%, ratio of two
shares 95%, ratio of two rates 96%, ratio of totals 94%.

## Options of the scripts

`bootstrap.py`: `--stat` with `--value`; `--equals` (the value counted, for `share`); `--over` (the denominator
column, for `ratio`); `--q` (0.5, the quantile); `--cluster`, `--by`, `--compare A,B`; `--n-boot` (2000) and
`--seed` (1), the resamples and their seed. `rate_confidence.py` takes its rule from the config: `columns` and
`tables` (column names), `width_scale` (`relative` or `absolute`) and `width_unit`, and under `high` and `medium`
the limits `max_half_width`, `min_n`, `min_completeness`, `min_coverage`. Both read `accept` from the config.
