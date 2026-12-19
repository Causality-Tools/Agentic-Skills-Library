# Reporting lag: the method, its assumption and what breaks it

Read this before explaining the method, when a check fails, or for snapshots, groups or sparse counts.

## The reporting triangle

Count records by the day they happened (rows) and the lag in whole days until they were recorded (columns). On
the as-of date an event day that is 3 days old can only show lags 0 to 3; the rest of its row is not zero, it is
unknown. The known cells form a triangle.

| Happened | lag 0 | lag 1 | lag 2 | lag 3 |
|---|---|---|---|---|
| 4 days ago | 10 | 7 | 5 | 3 |
| 3 days ago | 12 | 8 | 6 | 2 |
| 2 days ago | 9 | 6 | 4 | ? |
| yesterday | 11 | 7 | ? | ? |
| today | 8 | ? | ? | ? |

## Completeness by age

Completeness at age a is the share of a day's eventual records that have arrived a days later. It is built from
the longest lag backwards: the step from lag d-1 to lag d is the ratio

    (records seen by lag d-1) / (records seen by lag d)

summed over **only the event days old enough to have shown lag d**. Multiplying the steps gives completeness at
every age. This is the chain-ladder estimate; it is also the standard estimate of a distribution whose long values
have not had time to appear.

Do not take the lag distribution straight from all records. Recent days can only contribute short lags, so the
plain distribution is too short, completeness is overstated and the adjustment is too small. The error grows when
counts are rising, because recent days then hold most of the records.

## The adjustment

    adjusted = observed / completeness at that day's age

It can never be below the observed count. It estimates the records that will arrive **within the longest lag
kept**. By default that is the lag 99% of records arrive within, measured on event days old enough to be complete;
the script prints the share that arrive later. If that share matters, raise `--max-lag`.

## The interval

Two sources of uncertainty are drawn together, 1,000 times by default:

1. **Completeness is estimated.** The records are resampled with replacement and completeness is recomputed.
2. **The records still to come are a count.** Given the observed count n and completeness c, the day's true rate is
   drawn from a gamma distribution with shape n + 0.5 and rate c, and the outstanding records are drawn as a Poisson
   count with mean rate x (1 - c). Together this is a negative binomial draw; the 0.5 keeps it proper when n is 0.

The limits are quantiles of observed + outstanding. A period total uses the sum of each draw across its days, so
the shared uncertainty in completeness is carried through; adding daily limits would be wrong.

The interval does **not** cover a lag pattern that changes, or records that arrive in lumps. The back-test is the
check on that.

## The back-test

The script replays itself at up to 12 earlier cut-off dates, three days apart, each far enough back that the final
counts are now known. For each it hides what was recorded later, adjusts, and compares. It reports how far raw and
adjusted totals were from final, and on what share of days the interval held the final count.

Read it as the method's track record on this data. A 95% interval that held on 85% of days or fewer is too narrow
here: say so, and quote the back-test coverage instead of "95%". `method-check` gives a fuller test.

## The assumption, and what breaks it

**The latest days will fill in the way the days used for the estimate did.** Checks on invented data with a known
answer show what happens when that fails. Each row is one seeded set of about 40 events a day, scored over the
latest days under 95% complete (5 to 11 days): an indication, not a measurement.

| Situation | Effect | Seen by |
|---|---|---|
| Stable lag | Raw 23% low, adjusted 5% low; 6 of 6 intervals held | - |
| Lag doubled 3 weeks ago | Raw 48% low, adjusted still 36% low; no interval held | Drift check (0.075). The back-test barely moves: its cut-offs predate the change |
| The same, with a 70-day window | Adjusted 30% low; 1 of 7 intervals held | Nothing: drift 0.035, back-test passes |
| Lag doubled 8 weeks ago, 70-day window | Adjusted 12% low; 8 of 10 intervals held | Back-test (8% low, coverage 65%) |
| Lag doubled 16 weeks ago, 70-day window | Adjusted 4% low; 10 of 11 intervals held (25% low with no window) | - |
| Nothing recorded at weekends | Raw 17% low, adjusted 4% high; 5 of 5 intervals held | Back-test coverage 90% to 95% on two sets |

- **A recent slowdown cannot be fully seen**, because the slow records are exactly the ones not yet arrived. The
  drift check compares completeness learned from the last 3 x longest-lag days (at least 42) with the whole
  history. Over 0.05, stop and ask what changed and when.
- **A window is a remedy only when all of it lies after the change.** It must also cover 3 x the new longest lag,
  which the script then learns inside the window. A window that straddles the change can pass every check and
  still be far low (third row above). Until the new pattern has run long enough, do not adjust: show the raw
  counts with the incomplete days marked.
- **A speed-up** does the opposite: the adjustment overshoots.
- **Backlogs and batches.** A cleared backlog puts many old events on one recorded day and stretches the lag
  pattern for a while. Use a window that starts after the affected stretch, or do not adjust.
- **Weekday effects.** If recording pauses at weekends or holidays, completeness at a given age depends on the
  weekday. Prefer weekly totals, and read the back-test.
- **The recorded date is overwritten on update.** Lags then measure the last edit. The method cannot be used.
- **Fewer events really are happening.** The method cannot confuse this with lag: it scales what was observed and
  never invents a level.

## Other situations

- **By group.** If groups differ in lag (sites that record daily against sites that record weekly), run the script
  on each group's rows. Adjusted group counts then need not add up to the adjusted total; report both and say why.
- **Sparse counts** (a typical day under 5). Daily adjusted values are mostly noise. Use `--period W` and report
  period totals.
- **Snapshots instead of a recorded date.** With dated extracts of the same counts, the cell for an event day at
  lag d is the increase in that day's count between the snapshot d days after it and the one before. Build the
  triangle from those increases and apply the same steps. Decreases mean records were removed or re-dated: list
  them, and ask before going on.
- **Lag in weeks.** For weekly recording cycles convert both dates to week starts and use lags in weeks; the same
  steps apply.

## Options of the script

| Option | Default | What it sets |
|---|---|---|
| `--as-of` | latest record date | The cut-off day. It is counted: a record logged on it has arrived |
| `--max-lag` | the lag 99% of records arrive within | Days after which a day is taken as complete |
| `--window` | all | Only the latest days of settled events teach the lag pattern |
| `--floor` | 0.5 | Completeness below which a day gets no adjusted figure |
| `--period`, `--week-start` | none, `MON` | Also write weeks (`W`) or months (`M`); the day a week starts on |
| `--reps`, `--seed` | 1000, 1 | Resamples behind the intervals, and their seed |
| `--level` | 0.95 | The level of the intervals |
| `--backtest` | 12 | Earlier cut-off dates replayed |

Each may be set in `--config` instead, under the same name with underscores (`event_col`, `record_col`, `as_of`, `max_lag`, `week_start`); a flag on the command line wins.
