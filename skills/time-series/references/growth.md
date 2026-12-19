# Growth rate and doubling time

Read this before choosing a growth window or explaining the fit.

## What is fitted

Over a window of complete periods the expected count per day is taken to change at a steady rate r:

    expected count in a period = (days in the period) x exp(a + r x day)

- **Counts, not logs of counts.** The fit is a Poisson log-linear model solved by weighted least squares. Taking
  logs and fitting a straight line breaks on zero counts and gives small counts too much weight.
- **Period length is allowed for.** Months of 28 to 31 days enter with their length, so r is always per day.
- **Weekday pattern.** Daily series of 14 or more periods get one term per weekday, so a regular weekend dip is not
  read as noise or as trend. For shorter daily windows, or when weekdays are irregular, use weekly counts.
- **Scatter is estimated, not assumed.** `dispersion` is the Pearson statistic over its degrees of freedom, floored
  at 1. Real counts usually vary more than Poisson; the standard error is multiplied by the square root of the
  dispersion and the interval uses the t distribution on the residual degrees of freedom. Flooring at 1 means the
  interval is never narrower than plain Poisson, even when counts are smoother than chance.

## Reading the output

- `rate_per_day` (r) with `lower` and `upper`.
- `pct_per_7_days` = 100 x (exp(7r) - 1): easier to say than r.
- Doubling time = ln 2 / r when r is positive; halving time = ln 2 / -r when negative. The interval for the time
  comes from the interval for r turned upside down: the upper limit of r gives the shortest time.
- If the interval for r includes zero, the time could be anything from a short doubling to a short halving. The
  script gives the point value and no interval, sets `direction` to `no clear change`, and says why. Report "no
  clear change" and the percentage interval; do not quote the time.
- Close to zero the time is huge and unstable (a rate of 0.0007 a day doubles in about 1,000 days). Prefer the
  percentage per week for slow trends.

## Choosing the window

- Long enough to hold at least 6 complete periods and 30 events; short enough that one steady rate is believable.
  Four to eight weeks suits most operational series.
- State the window with every rate. A rate without its window cannot be checked or compared.
- Choose the window before looking at the result. Trying several and quoting the most striking is not a finding.
- Never let provisional periods in. On an invented test series that was flat, letting the last still-filling
  week into a 28-day fit moved the estimate from about +4% to about -8% a week.
- A known change inside the window (a launch, a policy, a price change) breaks the steady-rate assumption. Fit
  each side separately, or use `estimate-effect`.

## A cross-check that needs no hold-back

If records also carry the date they were recorded, fit the same window on the series by recorded date. That
series has no still-filling tail, and while the lag between happening and recording is stable its growth rate is
the same, a few days later. Two rates that disagree point to a changing lag or to a hold-back that is too short.

## Checks the script makes

- `curvature_p`: a squared-time term is added and tested (F test allowing for the scatter). Under 0.05 means the
  trend bends inside the window, so one rate does not describe it.
- No fit is made with fewer than 6 complete periods, fewer than 30 events, or too few periods for the terms.

## What the interval does not cover

- **Changes in recording.** A new form, a backlog cleared in one day, or a site joining mid-window looks like
  growth. The fit cannot tell these from real change.
- **Counts still arriving.** Handled only by holding periods back, or by `reporting-lag`.
- **Dependence between periods.** A busy week followed by a busy week makes the interval a little too narrow. The
  dispersion estimate absorbs some of this, not all.
- **A changing population.** If the number of customers, sites or staff grew, fit rates, not counts.

## Moving averages

- **Trailing N:** the mean of this period and the N-1 before it. Available up to the latest period, but it lags
  turning points by (N-1)/2 periods.
- **Centred N (N odd):** the mean of this period and (N-1)/2 either side. It sits on the right dates but has no
  value for the last (N-1)/2 periods, so it cannot describe "now".
- Use 7 for daily data with a weekly rhythm, so every weekday is in every window.
- An average is a display aid. Fit growth to the counts, never to the averaged series: averaging makes neighbouring
  points depend on each other and the interval would be far too narrow.

## Weeks

- State the week start. ISO weeks start on Monday; some organisations use Sunday or Saturday. Label a week by its
  start date, which is unambiguous, not by a week number alone.
- The first and last week are partial unless the range begins on a week start and ends on a week end.

## Options of the script

| Option | Default | What it sets |
|---|---|---|
| `--period`, `--week-start` | `D`, `MON` | Day, week or month; the day a week starts on |
| `--start`, `--end` | first date, last date | The span of the series. `--end` is the extract date |
| `--ma`, `--ma-kind` | 7, `trailing` | Periods in the moving average; `centred` needs an odd number |
| `--last-complete` or `--hold-back` | none, 0 | The last settled day, or a number of latest periods: later periods are provisional |
| `--growth-window` | 8 | Complete periods in the growth fit |
| `--level` | 0.95 | The level of the growth interval |
| `--group` | none | A series for each value of a column, beside the total |

Each may be set in `--config` instead, under the same name with underscores (`date_col`, `week_start`, `ma_kind`, `last_complete`, `hold_back`, `growth_window`, `level`); a flag on the command line wins.
