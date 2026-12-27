---
name: quantify-uncertainty
description: Puts an honest interval on any estimate - picks the method by kind of figure (share, rate, mean, median, ratio, difference, model output), bootstraps the independent unit when no formula fits, carries uncertainty through derived figures, tests the headline against each assumption, says what the interval leaves out, and applies a published rule, fixed in advance, that turns interval width and sample size into a High, Medium or Low rating. Use when a result needs an interval or margin of error, when asked how sure are we, for a sensitivity analysis, or for confidence ratings on a table.
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B uncertainty-analysis; and the confidence rule and interval checks of a demonstration dashboard built as a worked example"
---

# Quantify uncertainty

Answers: **How far could this figure be from the truth, and how much should a reader rely on it?**

## When to use

A figure is about to be reported or compared and has no interval; a figure is built from other estimates; someone
asks "how sure are we" or "does it change if..."; a table needs a confidence rating beside each figure.

Not for: simple counts and shares by group, which get their intervals in `summarise-data`; checking that a
method's intervals are right on data with a known answer (`method-check`); judging someone's whole result
(`result-review`).

## Needs

- The estimate, and the table and rule it came from.
- What one independent observation is. Rows from the same customer, site, device or day usually move together:
  the unit is then the customer, site, device or day, not the row.
- The assumptions register in `config/analysis-brief.md`, if `analysis-brief` was run.
- Python with pandas, numpy and scipy.
- A person confirms the rating rule in `config/quantify-uncertainty.json` before any figure is rated.

## Steps

1. **Name the figure and its kind**: share, rate, mean, median or percentile, ratio, difference, or the output of a
   model or pipeline. State the numerator, the denominator and the independent unit.
2. **Choose the interval by kind.** [references/interval-methods.md](references/interval-methods.md) gives the
   method and formula for each, and when it fails. In short: a share gets a Wilson interval; a count-based rate an
   exact Poisson one; a mean a t interval; a ratio is worked on the log scale; anything else is bootstrapped.
3. **Bootstrap when no formula fits**, or when rows are not independent. Run `scripts/bootstrap.py --in <table>
   --out outputs/quantify-uncertainty --stat mean|median|quantile|share|ratio --value <col>` with `--cluster` set
   to the independent unit (its first lines list `--by`, `--compare` and the options each statistic needs). Rerun the whole calculation inside each resample, including any step
   that was chosen from the data. Under 30 units the interval is likely too narrow: say so. Under 10, do not.
4. **Carry uncertainty through derived figures.** A figure built from estimates (a rate times a population, a
   total of adjusted counts, a difference of two rates) is recomputed once per draw, with every input drawn
   together, and then summarised. Never combine the limits of the inputs. See
   [references/propagation.md](references/propagation.md).
5. **Test each assumption.** For every row of the register that the figure uses, recompute the headline at the
   low and high end of its plausible range, one at a time. Write `sensitivity.csv`. An assumption that moves the
   headline by more than its own interval, or that changes the conclusion, goes in the summary, not a footnote.
6. **Say what the interval holds and what it leaves out.** An interval from steps 2 to 4 covers sampling: the luck
   of which records were seen. It does not cover measurement (miscounting, late records, wrong codes) or choices
   (the definition, the model, the exclusions). List each with what was done: tested in step 5, or stated as a
   limit. A narrow interval on a large table means sampling error is small, not that the figure is right.
7. **Rate, by a rule fixed first.** Copy `assets/quantify-uncertainty.example.json` to
   `config/quantify-uncertainty.json`, set the thresholds with the person, and run `scripts/rate_confidence.py`
   with `--check` to print the rule in words. The person confirms it before the ratings are produced. Then run
   it without `--check`. A relative width suits figures well away from zero. For differences and changes, which
   can be near zero, set `width_scale` to `absolute` with thresholds in the figure's own unit. If the rule changes
   after figures were rated, say so beside the ratings. Rate one table per run, each into its own folder
   (`--in outputs/<skill>/<table>.csv --out outputs/quantify-uncertainty/<skill>`). Tables name their columns
   differently: before confirming, list each table's own names under `tables` in the config, with `reason` for
   the column that says why a figure has no interval (a count of rows): such a row is `Not rated`, not Low.
8. **Write it up**: "about 13% (95% interval 12% to 14%; 4,733 events on 398 days). This covers sampling only.
   Counting events still open as failures would raise it to 14%." Round to what the interval supports.

## Outputs

All in `outputs/quantify-uncertainty/`.

- `bootstrap.csv`: `group, stat, estimate, lower, upper, se, bias, n_rows, n_units, unit, n_boot, seed, note`.
- `sensitivity.csv`: `id, assumption, value, low, high, headline, headline_low, headline_high, swing,
  changes_conclusion`. `id` is the register's.
- `<skill>/confidence.csv`: the rated table with `half_width, rating, reason` added.
- `<skill>/confidence_rule.md`: the rule in words, with who confirmed it and when. Publish it beside the ratings.
- A dated line in `logs/decisions.md` naming what each interval covers and leaves out.
- `commands.json`: beside each script's files, the command that wrote it, and the stop rules accepted.

## Rules

- Every estimate carries an interval, or a stated reason it has none. A count of everything is not an estimate.
- Resample the independent unit. Resampling rows from clustered data gives intervals that are too narrow.
  Even resampling the right unit, at 40 units the 95% interval held the truth 93 to 94% of the time in tests.
- State the kind of interval: sampling only, or including which other sources.
- Never present a prediction for a new observation with an interval made for an average, or the reverse.
- The rating rule is fixed and confirmed before the figures are rated, is the same for every figure, and is
  published with them. Never adjust a threshold to move a rating.
- A rating is not a verdict on whether the measure is the right one. Say so.
- Claude never sets `"confirmed": true`.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/quantify-uncertainty.json` (`bootstrap.py` reads it with `--config`). Never add it yourself.

- Fewer than 10 independent units: `bootstrap.py` exits 2. `under-30-units`: fewer than 30. Accepted, say
  beside the figure that its interval is likely too narrow.
- `resamples-without-value`: more than 5% of resamples give no value.
- `mostly-low`: more than half the rated figures rate Low. The table is finer than the data supports: offer a
  coarser breakdown.
- An assumption with no source and no plausible range moves the headline by more than its interval.
- The conclusion changes sign or crosses the decision threshold within the plausible range of any assumption.

## Next

`method-check` to test that the intervals hold as often as they claim; `result-review` before the figure
informs a decision; `build-dashboard` or `data-report` to show figures with their ratings.
