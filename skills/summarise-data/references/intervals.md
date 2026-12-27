# Measures, intervals and standardisation

Read this before choosing a measure type, standardising, or comparing two groups.

## Which type, and why that interval

| The figure | Type | Interval and reason |
|---|---|---|
| 310 of 2,500 orders were returned | `proportion` | **Wilson score.** Each denominator row is in or out of the numerator, so the count is binomial. Wilson stays inside 0 to 1 and keeps close to its stated level with small counts and near 0 or 1. The simple "estimate plus or minus 1.96 standard errors" does neither: it gives 0 to 0 when the count is 0. |
| 84 incidents among 350 staff in a quarter | `rate` | **Exact Poisson.** The events are not rows of the population, one person can have several, and the rate can exceed 1. The count is treated as Poisson and its limits are divided by the exposure. Exact limits work at a count of 0 (upper limit 3.69 events at 95%). |
| 3 returned for every 20 delivered | `ratio` | Neither count contains the other. Given their sum, the numerator is binomial with share a/(a+b); the Wilson limits for that share are turned back with p/(1-p). |
| 7,963 events | `count` | None. It is the number of rows held, not an estimate. If the rows are a sample, or records are still arriving, that is a different question (`reporting-lag`). |

A share of people who had at least one event is a proportion, not a rate. A rate needs the exposure to match the
events: same groups, same period, and the same definition of who could have had an event. Scale a rate with `per`
so typical values are between 1 and 1,000, and state the scale.

The exact interval for a proportion (the beta-based one) is wider than its stated level. Use it only when a
guaranteed minimum is required, and say so. For a count of 0 out of n, the Wilson 95% upper limit is about 3.8/n.

Events that cluster (the same customer raising ten tickets, a batch failing together) vary more than a Poisson or
binomial count allows, and these intervals are then too narrow. Say so, and count units with at least one event, or
use `quantify-uncertainty` for a resampling interval by cluster.

## Missing values

- **In a group column:** the row goes to the `(missing)` group. Groups then add up to the total.
- **In a rule column:** the row fails every comparison, so it is out of the numerator. Whether it is in the
  denominator is a decision: `["status", "present"]` in the denominator rule leaves it out of both. State which,
  and give the count. If the missing rows could all be numerator rows, give the figure both ways.
- **No exposure for a group:** the rate is blank with the reason. The events still count in the total.

## Direct standardisation

Use it when two groups are compared and they differ in the mix of a factor that changes the measure. Example: one
region sells mostly online, another mostly in store, and returns are higher online. The crude return shares differ
even if each channel behaves the same in both regions.

1. Split each compared group by the factor (the strata) and compute the measure in each stratum.
2. Choose one standard make-up: by default the share of each stratum in the whole table's denominator. A published
   standard can be given instead as `"weights": {"online": 0.6, "store": 0.4}`.
3. Standardised value = sum over strata of (weight x stratum value). It answers "what would this group's figure be
   if it had the standard make-up?"

Intervals:

- **Rate:** the gamma interval for a weighted sum of Poisson counts. With weights w, counts k and exposures n:
  value R = sum(w k / n), variance v = sum((w/n)^2 k), largest weight m = max(w/n). Lower limit is
  v/(2R) times the chi-square quantile at alpha/2 with 2R^2/v degrees of freedom. Upper limit is (v + m^2)/(2(R + m))
  times the chi-square quantile at 1 - alpha/2 with 2(R + m)^2/(v + m^2) degrees of freedom. It runs slightly wide.
- **Proportion:** each stratum's Wilson limits (l, u) around its share p are combined by square-and-add: lower =
  value - sqrt(sum(w^2 (p - l)^2)), upper = value + sqrt(sum(w^2 (u - p)^2)). It behaves well when a stratum's
  share is 0 or 1, where a variance-based interval collapses.

Cautions:

- A standardised value is for comparison only. It is not the group's real figure; always show the crude value too.
- If a group has no rows in a stratum, its standardised value cannot be computed. Do not drop the stratum for that
  group alone: that changes the standard. Use coarser strata, or compare stratum by stratum.
- A stratum denominator under 30 makes the result unstable; the row is flagged `small`.
- If the stratum values move in opposite directions between groups, one summary number hides that. Show the strata.

## Comparing two groups

Report the difference or the ratio with its own interval. Do not judge by whether two intervals overlap: intervals
can overlap when the difference is clear.

- **Ratio of two proportions** p1 = a/n1 and p2 = c/n2: on the log scale the standard error is
  sqrt(1/a - 1/n1 + 1/c - 1/n2); interval = ratio times or divided by exp(1.96 x standard error).
- **Ratio of two rates** with counts a and c: standard error of the log ratio is sqrt(1/a + 1/c).
- **Difference of two proportions** p1 - p2, with Wilson limits (l1, u1) and (l2, u2): lower = difference -
  sqrt((p1 - l1)^2 + (u2 - p2)^2); upper = difference + sqrt((u1 - p1)^2 + (p2 - l2)^2).
- With a count under 5 in either group these approximations fail. Say the comparison is not reliable.
- Many groups compared at once will show some large gaps by chance. Say how many comparisons were made.

## Presenting

- Give estimate, interval, numerator and denominator together. A percentage without its denominator cannot be checked.
- Round at the end: percentages to one decimal place, rates to two or three significant figures.
- Percentages of a whole must be computed from counts that add up to that whole, missing included.
- A numerator under 5 or a denominator under 30 is flagged `small`: say the figure is unstable, and run
  `disclosure-check` before it is published.

## Settings in the config, beside the measures

| Key | Default | What it sets |
|---|---|---|
| `level` | 0.95 | The level of every interval |
| `small` | `{"numerator": 5, "denominator": 30}` | Below either, a row is flagged `small` |
| `missing_label` | `(missing)` | The group name given to rows whose grouping value is blank |
| `accept` | none | The stop rules a person accepted (SKILL.md, Flag and go on) |
