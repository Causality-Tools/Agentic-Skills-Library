# Censoring, truncation and dates recorded to the day

Read this when it is unclear what the table holds, when a percentile reads "not reached", or before explaining
why the plain average of finished items is wrong.

## Three ways a table of durations misleads

**1. Unfinished items (censoring).** Take 100 requests opened this month. 70 are closed, with a median of 3 days.
The 30 still open have already waited 2 to 25 days. The median for all 100 is not 3: the open ones are, as a
group, the slow ones. Dropping them answers "how long did the quick ones take". Each open item says "longer than
its age so far", and Kaplan-Meier uses exactly that: at each day it asks, of the items that had lasted that
long, what share finished that day.

**2. An extract of finished items only (truncation).** A report lists every ticket closed up to today. A ticket
opened 3 days ago is in it only if it closed within 3 days. Slow recent tickets are not marked open: they are
absent, and nothing in the table says how many. Recent items therefore look fast, and durations seem to be
improving. Kaplan-Meier cannot help, because there is no open row to count. The fix is to weigh each row by the
chance that an item of its age would have finished by the extract, which needs a fitted distribution; or to use
only items that started long enough ago that all of them have finished.

**3. Dates recorded to the day.** Opened on the 3rd, closed on the 5th: recorded as 2 days. The true time is
anywhere from just over 1 day to just under 3. For a median of 20 days this does not matter. For a median of 2
it does, and a fit that treats "2" as exactly 2.0 gets the short end wrong. Zero recorded days is a real value:
started and finished on the same date.

## Which applies

1. Does the table contain rows with a start and no end? Yes: censoring. Use `duration_km.py`, and
   `--mode censored` for a fit.
2. No such rows. Could an item that started before the extract and has not finished be missing from the table?
   Yes: truncation. Use `duration_fit.py --mode truncated`.
3. No such rows, and every item started longer ago than the longest duration seen: nothing to correct. Check
   this with the `as recorded, items started N+ days before the extract` row of `fit_sensitivity.csv`.

Never both at once. Censoring adds the open rows; truncation divides the finished rows by their chance of being
seen. Doing both counts the same missing items twice and makes durations look too long.

Decide from how the extract was made, not from today's date. An extract closed a year ago is still truncated if
it was truncated when it was made.

## How time was recorded

| `--recorded` | Meaning | A recorded 2 stands for |
|---|---|---|
| `day` | Start and end are both calendar dates | between 1 and 3 days, most likely near 2 |
| `floor` | The duration is a count of completed whole days, or the start is an exact day boundary | between 2 and 3 days |
| `exact` | Both are timestamps | itself |

`day` is right for almost every table with two date columns. Pick from how the data were produced. If the wrong
one is chosen the fitted median shifts by up to half a day; `max_gap` in `fit_compare.csv` also rises.

## What the scripts compute

Kaplan-Meier: `share still unfinished after day t` is the product, over each day up to t, of
`1 - finished that day / still at risk that morning`. An item open at the extract leaves the at-risk count after
its last full day. Intervals are Greenwood's, on the log(-log) scale so they stay between 0 and 1. A percentile
is the first day the curve reaches it, and its interval is the first day each side of the band reaches it.

The fit maximises, with F the distribution function and each term adjusted for how time was recorded:

| Row | Contributes |
|---|---|
| Finished with recorded duration d, `censored` mode | chance of recording exactly d |
| Open with age c, `censored` mode | chance of lasting longer than c |
| Finished with duration d and age c, `truncated` mode | chance of recording d, divided by the chance of d being c or less |

Intervals for the chosen family come from refitting to resampled items.

## Reading the results

- **"Not reached".** The curve never climbed to that percentile inside the follow-up. That is the finding: "82%
  had finished by day 347; the 95th percentile cannot be read from these data". Do not replace it with a fitted
  value unless the fit is good and the reader is told it is an extrapolation.
- **A curve that flattens early.** If the curve stops rising well below 100% and stays flat for much longer than
  the usual duration, some items will never finish (cancelled, abandoned, forgotten). `duration_summary.csv`
  flags this when more than 5% of items are open and older than 95% of finished durations. Then there are two
  questions, and they need separate answers: what share ever finish (`outcome-rates`), and how long those that
  do finish take.
- **Two ways to end.** If an item can end as resolved or as withdrawn, a duration "to resolved" that treats
  withdrawals as still open overstates how many will resolve. Report time to any end, and the split of ends
  separately.
- **Whole-day steps.** With dates to the day, percentiles move a day at a time and their intervals are a little
  wider than they need to be. A median of "4 (4 to 5)" is a full answer.
- **Fitted against recorded.** The curve is in recorded days; a fitted median is in continuous time. Under
  `floor` the fitted figure is about half a day above the recorded one. Say which is quoted.

## Change over time and between groups

Group by when items **started**, never by when they finished. Grouping by finish date puts long items into later
periods and manufactures a trend. Recent start-periods have more open items: Kaplan-Meier allows for that, but
their upper percentiles will often be "not reached".

To compare two groups, show both curves or the share finished within a fixed number of days with both
intervals. Overlapping intervals do not show the groups are the same. For a single test of "do these curves
differ", a log-rank test is the standard choice.

## Assumptions to state

- **Open items are like the rest.** An item still open at age 10 is assumed to behave like any other item that
  reached age 10. This fails if hard items are opened in bursts, or if the reason for being open is itself
  related to the duration.
- **One distribution.** A single curve assumes durations did not change over the period. Step 5 checks it.
- **The right events.** A "closed" date that is really the date someone tidied the queue measures the tidying.

## How well it holds

Tested on invented data with a known lognormal answer, 400 items in a 30-day window so that many were unfinished,
family chosen afresh each run:

| | Plain median, finished only | Corrected median | Corrected 95th | 95% intervals held |
|---|---|---|---|---|
| True value | 4.95 | 4.95 | 15.7 | |
| `censored`, 150 runs | 4.50 | 4.95 | 15.6 | 94% |
| `truncated`, 150 runs | 4.50 | 4.98 | 15.7 | 92% |

Kaplan-Meier shares within a target held 93% to 97% of the time over 300 runs at 150, 400 and 1,500 items; its
percentile intervals held 96% to 100%, wider than needed because of the whole-day steps. Read truncated-mode
intervals as slightly narrow.

## Options of the scripts

`duration_km.py`: `--by` (a column, or `start:month`, `start:quarter`, `start:year`); `--within` (days, default
`1,3,7,14,30`: the share finished within each); `--issues` (default `logs/issues.csv`: the log its open rows are
kept up to date in). `duration_fit.py`: `--mode` and `--recorded`, as above; `--n-boot` (300) and `--seed` (1), the
resamples behind the chosen family's limits. Both: `--config`, a file whose `"accept"` list names the stop rules
a person accepted.
