# Reading a method check

Read this at step 5, with `method_check.csv` open, and again at step 9 before writing the verdict.

## What each column says

| Column | Meaning | Read it as |
|---|---|---|
| `bias`, `bias_lo`, `bias_hi` | Mean of estimate minus truth, with a 95% interval | An interval that excludes 0 means the method is off in one direction on average |
| `bias_pct` | Bias as a share of the mean truth | The size that matters. `bias_verdict` is `biased` only when the interval excludes 0 and this is outside the tolerance |
| `mae`, `rmse` | Typical size of the error, whichever its sign | A method can have no bias and still be far off each time |
| `coverage`, `coverage_lo`, `coverage_hi` | Share of intervals that held the truth, with its own 95% interval | Compare the interval, not the point, with `nominal` |
| `coverage_verdict` | `under-covers`, `consistent`, `over-covers`, `too few trials` | Below |
| `truth_below`, `truth_above` | Misses with the truth under the lower limit, and over the upper | Should be about equal |
| `rel_half_width` | Mean half-width of the interval over the mean truth | How much the interval tells a reader |
| `interval_score` | Width plus a penalty for each miss, in the units of the estimate | Lower is better. Compares methods on the same trials only |
| `runs` | Independent runs behind the row | What the intervals on bias and coverage rest on |

## The patterns

**Consistent coverage, no bias, narrow enough to be useful.** The method holds for these conditions. Write
down the conditions.

**Under-covers, misses on both sides, no bias.** The intervals are too narrow: a source of variation is left
out. The usual ones: rows that move together treated as independent (several rows per customer, site or day);
counts that vary more than a simple count model allows; a step chosen from the data (a model, a cut-off) whose
choice is not repeated inside the interval; an input treated as known when it was estimated.

**Under-covers, misses on one side, biased.** The estimate is off, and no widening is the right repair. Find
the cause: records left out for a reason linked to the value, a definition that differs between estimate and
truth, a correction applied twice or not at all.

**Misses on one side, little bias.** The interval is the wrong shape: a symmetric interval on a skewed
quantity. Common for means of long-tailed values in small groups, ratios, and anything bounded at zero. Work
on the log scale or bootstrap, and report a minimum group size below which the method is not used.

**Over-covers.** The intervals are wider than they claim. Safe, but check `rel_half_width`: an interval that
always holds the truth because it spans everything is no use. Whole-number data and small counts often give
honest over-coverage, which is acceptable.

**Passes overall, fails in a slice.** The overall figure is an average of slices that pass easily and slices
that fail. Report by slice, and use the method only where it passed.

**Too few trials.** No verdict. With 50 runs an observed 95% is compatible with anything from 85% to 98%.

## Why coverage needs its own interval

Coverage is a share of runs, so it carries sampling error like any share.

| Runs | An observed 95% is compatible with |
|---|---|
| 20 | 76% to 99% |
| 50 | 85% to 98% |
| 200 | 91% to 97% |
| 300 | 92% to 97% |
| 1,000 | 93.5% to 96% |

Several estimates from one run are not independent trials: one unlucky data set misses in many places at once.
That is what `--cluster run` is for. It resamples whole runs, and the `runs` column, not `n`, is the sample
size. Without it the interval on coverage is too narrow, and a sound method can be failed or a poor one passed.

## Setting up a fair test

- **Truth and estimate must be the same quantity.** If the method estimates the long-run rate, the truth is the
  planted rate. If it predicts what will be counted, the truth is what was counted in that run. Mixing the two
  is the commonest reason a sound method appears to fail.
- **Make the invented data as awkward as the real data.** Same number of rows and groups, same smallest group,
  same share missing, same lateness, same lumpiness. A method checked on 10,000 tidy rows says nothing about
  300 patchy ones.
- **Break an assumption on purpose.** Find what the method takes for granted (independence, a constant rate, a
  particular shape of distribution, values missing at random) and make at least one condition where it is
  false. The verdict then says how wrong the assumption can be before the method fails.
- **Vary the truth.** Run with the planted answer small, middling and large, including no effect at all. A
  method that finds an effect where none was planted in more than about 5% of runs is raising false alarms.
- **Keep the seeds.** Record the seed of every run so that a failing run can be rebuilt and looked at.
- **Look at a few runs by eye.** Open three trials that missed and three that did not. Summary columns do not
  show an interval that is the right width for the wrong reason.

## The example loop, as a reading exercise

`assets/run_trials.py`, run as it stands, tests a mean with a t interval on long-tailed order values. Scored
with `--by condition,slice --cluster run`, 300 runs:

| Condition | Site | Bias | Coverage of the 95% interval | Reading |
|---|---|---|---|---|
| As designed | Large, 400 rows | +0.5% | 96% (94 to 98) | Holds |
| As designed | Small, 15 rows | -1.7% | 89% (85 to 92) | 33 of 34 misses on one side: wrong shape for a long tail in a small group |
| 20% missing at random | Large | +0.6% | 95% (92 to 97) | Holds: random loss only widens the interval |
| 20% missing at random | Small | -3.3% | 85% (81 to 89) | Worse as the group shrinks |
| Large values missing | Large | -16% | 15% (11 to 19) | Biased: more data makes this worse, not better |
| Large values missing | Small | -19% | 74% (69 to 79) | Biased, and hidden by the wide interval |

The verdict for that method would read: holds for groups of some hundreds of rows with values missing at
random; not for groups as small as 15; fails when large values are the ones missing.

## What a pass does not show

A pass says: when the data arises the way the generator makes it, the method recovers the truth this well. It
does not show that the real data arises that way. It does not show the code is right in parts the invented
data never reaches, nor that the method answers the question the reader is asking. `result-review` covers
those. Where real past data with a later-known answer exists (a forecast now overtaken by events, a provisional
count since finalised), score that too: it is the stronger test, and both belong in the verdict.

## When the check should be run again

- The method, its settings or a package it relies on changed.
- The real data moved outside the tested range: a smaller group, more missing, a longer lag.
- The verdict is quoted beside a result of a different kind from the one tested.

Keep `config/method-check.json`, the generator and `verdict.md` together so the check can be repeated as it was.

## Options of the script

`--in`, `--out`, `--by`, `--cluster`, `--where`, `--check`, and `--config` with these keys: `nominal` (0.95, the
coverage claimed), `min_trials` (50), `bias_tolerance_pct` (5), `n_boot` (2000) and `seed` (1) for the
resampling of whole runs, `accept`. The loop `assets/run_trials.py` takes `--out` and `--runs`.
