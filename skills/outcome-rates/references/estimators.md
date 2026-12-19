# The three estimators, and why they differ

Read this before explaining the estimates, when groups finish at different speeds, or when open items look
abandoned.

## A small example

100 items started over the last month. So far 6 have failed, 54 have ended well and 40 are open. Failures, when
they happen, tend to happen early.

| Estimator | Sum | Result | What it assumes about the 40 open items |
|---|---|---|---|
| Naive | 6 / 100 | 6.0% | None will fail |
| Resolved-only | 6 / 60 | 10.0% | They will fail at the same share as the finished ones |
| Adjusted | 6 / 72 | 8.3% | Each counts for the chance it would have shown a failure by now |

In the adjusted sum, an item old enough that any failure would already have shown counts as 1; an item started
yesterday counts as, say, 0.05. The 100 items add up to 72 "items old enough to have failed".

## Why naive is low

Every item that will end in the outcome but has not yet is in the denominator and not in the numerator. The gap is
largest when many items are recent: early in a product's life, in a growth period, or for the newest group.

## Why resolved-only leans

Finished items are not a fair sample of all items. If the outcome arrives sooner than other endings, the finished
set is rich in the outcome and the share is too high. If it arrives later, the share is too low, and then
**both** simple estimates are too low. Resolved-only is right only when timing does not depend on the ending.

The script prints the mean days to the outcome and to other endings, and says which way resolved-only leans.

## The adjusted estimate

    adjusted = (items with the outcome) / sum over all items of F(age of the item)

F(a) is the share of items ending in the outcome that show it within a days of starting. It must be estimated
without the same bias it corrects: among recent items only the quick outcomes have been seen. So F is built
backwards from the longest time: the step from d-1 to d days is estimated only from items at least d days old,
which could have shown an outcome on day d. This is the standard estimate for times that are cut off by the
extract date, and it uses every item rather than only old ones.

`expected_seen` is the denominator divided by the number of items: the share of eventual outcomes that would have
shown by now. Under 0.5, the estimate rests mostly on the correction, so the script quotes nothing.

## Interval

- Naive and resolved-only: Wilson intervals.
- Adjusted: the items are resampled with replacement 500 times; each time F is estimated again and the share
  recomputed. The limits are quantiles of those shares, so uncertainty in the timing is included.
- Tests on invented data with a planted share of 15%: the adjusted estimate averaged 14.9 to 15.0% where naive gave
  11 to 15% and resolved-only 12 to 19%. The 95% interval held the planted value in 92 to 95% of sets. It is
  slightly narrow when the outcome is slow compared with the length of history.

## Assumptions, and what breaks them

- **Stable timing.** Recent items will reach the outcome at the pace earlier ones did. If the process speeds up
  or slows down, F is wrong for the newest items. The replay in step 6 is the check.
- **Timing pooled across groups.** One F is used for every group, which keeps small groups stable. If groups
  differ in mean time to the outcome by more than 20%, run each group alone; otherwise the slower group's share
  is understated.
- **Outcomes slower than the history cannot be seen.** F reaches 1 at the longest time observed. If the true tail
  is longer, the adjusted share is low. The script notes when the longest time exceeds half the history.
- **Outcomes are recorded.** An item that ended in the outcome without being marked counts against the share.
- **Open means still in progress.** Items open longer than any item has ever taken are probably abandoned or lost
  to follow-up, not in progress. The adjusted estimate treats them as items that did not have the outcome. The
  script counts them; above 2%, ask what they are, and give the share with them left out as a second figure.
- **Finished, but no closing outcome recorded.** These items count as not having the outcome. If there are many,
  give the range from counting them all as the outcome and all as not.

## Which to quote

1. Nearly everything finished (2% or fewer open): naive. The three agree and it needs no model.
2. Otherwise the adjusted share with its interval, beside the other two and the open count.
3. Too early (`expected_seen` under 0.5) or too few (under 10 with the outcome, or under 10 finished otherwise):
   no share. Report the counts, and naive as a minimum.

Never choose the estimator after seeing which gives the preferred number. The table in the skill decides.

## Share among recorded items

All three are shares of the items in the table. If items only enter the table when something draws attention to
them (a complaint is logged, a fault is noticed), the recorded items are likelier to end badly than the unrecorded
ones, and the share overstates the share among all items. Turning one into the other needs an independent estimate
of the share captured, such as a sample audit. Say which population the share describes.

## Comparing groups or periods

- Use the adjusted share for each, at the same as-of date.
- A falling share for the most recent starting months is the naive bias until shown otherwise: check
  `expected_seen` by month.
- For a formal comparison, give the ratio or difference with its own interval (`summarise-data` describes how for
  finished data; `quantify-uncertainty` for resampling when items are still open).

### Is it improving? Periods at the same maturity

A period that started later has had less time to show the outcome, so compared as they stand today the newest
period always looks best. Make the periods equal before comparing them.

1. Group items by the period they started in (months or quarters). Choose a follow-up length of `m` days. A
   period whose last item started fewer than `m` days before the as-of date is left out, not estimated.
2. For each period count the items started in it, and those that had the outcome within `m` days of their own
   start. An outcome that came later is not counted, for any period. Every item has then been watched for the
   same `m` days, so the share needs no adjustment: give it with a Wilson interval.
3. Put the interval on the difference, not on each period alone. Write a table in `data/work/outcome-rates/` with
   the period and a column saying whether the outcome came within `m` days, then
   `bootstrap.py --stat share --value <that column> --equals yes --by <period> --compare <later>,<earlier>`
   (`quantify-uncertainty`). "No clear change" when the interval of the difference includes zero.
4. Say "within `m` days" every time: it is lower than the eventual share. If the outcome now arrives sooner or
   later than it did, the comparison at `m` days shows that too, so repeat it at a second, longer `m` on the older
   periods before calling it an improvement.
5. The script's adjusted share by start period (`--group`) is the same idea with a model in it. Use it only when
   the periods are too young for a common `m`, and say that it assumes unchanged timing.

A change with a known date is a different question: `estimate-effect`.

## Options of the script

`--floor` (0.5): below this share of eventual outcomes seen, nothing is quoted. `--reps` (500) and `--seed` (1): the
resamples behind the adjusted interval. `--level` (0.95; also 0.9 or 0.99): the level of every interval.

Each may be set in `--config` instead, under the same name with underscores (`start_col`, `end_col`, `outcome_col`, `as_of`); a flag on the command line wins. `--as-of` is the
cut-off day, counted in.
