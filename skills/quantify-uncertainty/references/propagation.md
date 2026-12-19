# Carrying uncertainty through, and testing assumptions

Read this at steps 4 to 6: when a figure is built from other estimates, when an assumption has to be tested, or
when deciding what an interval covers.

## The rule: one calculation per draw

A derived figure (a rate times a population, a total of adjusted counts, a cost per order, a difference between
two options) inherits the uncertainty of every input. Carry it like this.

1. **Give each input a set of draws**, the same number for each (2,000 is enough for 95% limits).
2. **Line the draws up**: draw 1 of every input belongs together, draw 2 together, and so on.
3. **Compute the derived figure once per draw**, with the same code that computes the headline.
4. **Summarise at the end**: the 2.5th and 97.5th percentiles of the results are the 95% interval. The headline
   stays the figure computed from the data itself, not the mean of the draws.

Summarise last. Any step that takes an interval or a mean early and carries only that forward loses the answer.

### Where draws come from

| Input | Draws |
|---|---|
| Computed from a table in the project | Bootstrap the table (resample the independent unit) and recompute the input in each resample. Best, because inputs from the same table then move together as they should |
| A share reported as k of n | `rng.beta(k + 0.5, n - k + 0.5, size)` |
| A count or rate reported as k events over exposure T | `rng.gamma(k + 0.5, 1 / T, size)` |
| A mean reported with a standard error | `rng.normal(mean, se, size)` |
| A ratio or any positive figure reported with an interval | Normal on the log scale: centre `log(estimate)`, sd `(log(upper) - log(lower)) / 3.92`, then exponentiate |
| An assumption with a plausible range and no data | `rng.triangular(low, likely, high, size)`, or uniform if no value is likelier. This is a judgement, not a measurement: label it as one |

Fix the seed and record it with the number of draws.

### Inputs that move together

Two inputs computed from the same records are not independent. If the same sites supply both the numerator and
the denominator, a resample that is high in one is high in the other, and the ratio is steadier than either.
Drawing them separately gets the interval wrong, usually too wide for a ratio and too narrow for a sum.

- Same table: resample once and compute every input from that one resample.
- Two options compared: compute both under the same draw and take the difference inside the draw. The interval
  of the difference is then right even when the two options share most of their uncertainty.
- Different sources: independent draws are right.

### Why limits must never be combined

Two independent estimates, A = 100 (80 to 120) and B = 50 (40 to 60).

| Figure | Combining the limits | Correct |
|---|---|---|
| A + B = 150 | 120 to 180 | 128 to 172 |
| A x B = 5,000 | 3,200 to 7,200 | about 3,700 to 6,500 |

Both inputs are rarely at their limits together, so combined limits are too wide. For a difference it is worse:
subtracting limit from limit can give an interval that is too narrow or the wrong way round.

Reading two intervals side by side misleads in the same way. A = 100 (88 to 112) and B = 120 (108 to 132)
overlap, yet the difference is 20 (3 to 37) and excludes zero. To compare two figures, put an interval on the
difference or the ratio.

### Quick formulas, for a check by hand

For independent inputs, with `se = (upper - lower) / 3.92`:

- Sum or difference: `se = sqrt(se_A^2 + se_B^2)`.
- Product or ratio: relative errors combine the same way, `sqrt((se_A/A)^2 + (se_B/B)^2)`, and the interval is
  taken on the log scale: `estimate * exp(±1.96 * that)`.

These hold when the relative errors are small (under about 30%) and the inputs are independent. Use them to
check the draws, not in place of them. If the two disagree by more than a little, find out why.

### An average or one new observation

An interval for an average rate says where the long-run rate lies. One new week, site or order will scatter
around that rate as well, and its interval is wider. For a prediction, add the scatter inside each draw: draw
the rate, then draw a new observation from it (for a count, `rng.poisson(rate_draw * exposure)`; otherwise
add a residual sampled from those seen). `forecast` does this from tested errors. State which of the two an
interval is.

### Enough draws

Rerun with a second seed. If a limit moves in a digit that is reported, raise the number of draws until it does
not. Far percentiles (99th) need many more draws than a 95% interval does.

## Testing assumptions

An interval says nothing about an assumption that was fixed. These tests do.

**One at a time.** For each assumption the figure uses, recompute the headline with the assumption at the low
end and at the high end of its plausible range, everything else unchanged. The swing is the gap between the
two results. Sort by swing: the top two or three are what a reader needs to know. The ranges come from the
register and its sources, written before the results are seen. A range invented afterwards proves nothing.

**The value that flips the conclusion.** Where a decision depends on the figure crossing a line, find the value
of the assumption at which it crosses. Then the question for the person is plain: "the conclusion holds unless
the return rate is above 9%; the register says 4% to 7%."

**Named cases.** Assumptions can pull together. Build two or three coherent cases (cautious, central, hopeful),
each a set of values that could all be true at once, and report the headline under each. Do not set every
assumption to its worst value at once and call the result a limit: that case is rarely plausible.

**Alternative choices.** A definition, an exclusion, a period and a model are choices too. List the reasonable
alternatives before running them, run all of them, and report the range of headlines, not the one preferred.

**Bounds for missing values.** When m of n records lack the answer and k of the rest say yes, the share lies
between `k / n` (none of the missing say yes) and `(k + m) / n` (all do). If the conclusion survives both, the
missing values do not matter. If it does not, say what would have to be true of the missing records.

**Assumptions inside the interval.** An assumption can be drawn like any other input (the table above), which
widens the interval. If this is done, report both: "12% to 14% from sampling; 10% to 17% including the assumed
range for late records." One wide interval with no label hides which part is evidence and which is judgement.

## What an interval covers

| Kind | What it is | How to handle it |
|---|---|---|
| Sampling | Another draw of records from the same process would give another answer | The interval. Shrinks as the data grows |
| Measurement | Records missing, late, duplicated, miscoded or misdated | Clean and adjust first; then bounds or one-at-a-time tests. Does not shrink as the data grows |
| Choices | The definition, the exclusions, the period, the model | Alternative choices, reported as a range. Does not shrink as the data grows |
| Scope | The figure is about these records; the reader cares about others, or about next year | Say so in words. No calculation covers it |

On a large table the first row is the smallest of the four and the only one the interval shows. Say that.

## Common mistakes

- Combining the limits of the inputs.
- Drawing dependent inputs separately.
- Counting the same uncertainty twice: bootstrapping a table and then also adding the standard error of a figure
  computed from it.
- Summarising the draws early, then carrying on with the summary.
- Limits below zero or above 100% from working on the wrong scale: use the log scale for ratios and positive
  amounts, and a method made for shares.
- Choosing a model, a cut-off or a subgroup from the data and then quoting an interval as if it had been fixed
  in advance. Either repeat the choice inside each resample or say the interval is too narrow.
- Rounding inputs before combining them.
- Reporting more digits than the interval supports: 12.37% (9% to 16%) is "about 12%".
