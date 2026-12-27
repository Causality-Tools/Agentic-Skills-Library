---
name: method-check
description: Tests a method against data with a known answer before it is trusted on real data - invented data whose truth the method never sees, the method run exactly as it will run for real, then bias, error and whether its intervals hold the truth as often as they claim, overall and by slice, and again with the inputs made worse, ending in a recorded verdict and the conditions it holds under. Use when a method, model, adjustment or interval is new, complex or doubted, when asked does this method work, can we trust these intervals or how was this validated, or before quoting how reliable a figure is.
metadata:
  category: Review & assure
  version: "0.2"
  origin: "New in this library, from the known-truth tests of a demonstration dashboard built as a worked example; the validate-before-use idea from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A calibrate-epinow2"
---

# Method check

Answers: **Does this method give the right answer, and do its intervals hold the truth as often as they claim?**

## When to use

Before a method is trusted on real data: an estimate with an interval, an adjustment, a model, a forecast, a
rule that sorts figures into High and Low. Also when a result is doubted and nobody can say how the method was
tested, and when the data is smaller, patchier or later than the method was made for.

Not for: checking that a table is well formed (`data-validate`); judging one finished result
(`result-review`); making the invented data (`synthetic-data`); scoring a forecast on real past periods
(`forecast` does that, and its trials can be scored here too).

## Needs

- The method as it will run for real: the same script, settings and cleaning steps.
- Data with a known answer. Usually invented data from `synthetic-data`, with its `truth.json`. Real data
  counts only where the truth arrived later and was not used by the method.
- The shape of the real data: rows, groups, the smallest group, the share missing, how late records arrive.
- Python with pandas, numpy and scipy.

## Steps

1. **Write the test down first.** Copy `assets/method-check.example.json` to `config/method-check.json`. State
   the quantity, the exact command, the number of runs, the slices the real result will be reported by, how the
   inputs will be made worse, and the pass marks (claimed coverage, bias tolerance). Fix these before any run.
2. **Make the truth** with `synthetic-data`: invented tables shaped like the real one, with the answer planted
   and recorded. Its generator takes `--seed <run>`: one dataset per run, the truth read from that run's `truth.json`. Keep the truth out of the folder the method reads. Include at least one setting where an
   assumption of the method is false: a method tested only on data made from its own assumptions always passes.
3. **Run the method exactly as for real**, once per run, each run on freshly invented data with its own seed.
   Change nothing between runs and never look at the truth while running. 200 runs place a 95% coverage within
   about 3 points; telling 95% from 90% takes about 300. `assets/run_trials.py` is a loop to copy and fill.
   If the method's script has stop rules, settle in the plan whether the trial accepts them (every run answers)
   or not (a stopped run is a run without an answer), and say which in the verdict.
4. **Write one row per estimate** to `outputs/method-check/trials.csv`: `run, slice, condition, estimate, lower,
   upper, truth`. The truth is the value of the very quantity estimated: the planted rate for a rate, the count
   that later arrived for a forecast. A run that crashed or gave no answer stays in, with empty values.
5. **Score the data as designed.** Run `scripts/coverage_check.py` with `--where "condition=as designed"
   --by slice --cluster run`, first with `--check`. It reports for all trials kept and for each slice: bias with
   an interval, error, coverage with its own interval against the claim, on which side the misses fall, and
   interval width. Read them with [references/reading-the-result.md](references/reading-the-result.md).
6. **Look by slice.** A pass overall can hide a slice that fails: the smallest group, the latest period, the
   extreme values. The slices are those the real result will be shown by.
7. **Make the inputs worse**, one way at a time, and score again without `--where`, with `--by condition,slice`:
   values missing at random, values missing from one group, half and a quarter of the rows, noisier values,
   records arriving late. Read the rows, not the total: find where the method stops holding. The real data must
   lie inside the range that passed.
8. **Compare with the crude method** on the same trials: the simplest thing anyone would do. A complex method
   earns its place by less bias or a lower `interval_score`, not by being complex.
9. **Record the verdict** in `outputs/method-check/verdict.md`: holds, holds under stated conditions, or fails;
   the numbers behind it; the conditions tested and those not tested; the versions of the method and the
   generator. Add a dated line to `logs/decisions.md`. The sentence to quote beside the real result is of this
   form: "On 300 sets of invented data with a known answer, the 95% interval held the truth 94% of the time
   (91% to 96%), down to groups of 30 and with up to 20% of values missing."
10. **If the method changes, test again on new seeds.** A method adjusted until it passes on the runs it was
    adjusted on has not been tested.

## Outputs

All in `outputs/method-check/`.

- `trials.csv`: one row per estimate per run, as in step 4.
- `method_check.csv`: `slice, n, runs, truth_mean, bias, bias_lo, bias_hi, bias_pct, bias_verdict, mae, rmse,
  coverage, coverage_lo, coverage_hi, nominal, coverage_verdict, truth_below, truth_above, mean_width,
  rel_half_width, interval_score`. First row `all`, then one per slice.
- `method_check.json`: the verdict, the trial counts, the runs without an answer, the settings, the failing slices.
- `verdict.md`: step 9.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- The truth is fixed before the method runs, and the method never reads it.
- Run the method as it will run for real. A simplified copy tests the copy.
- Every run counts. Runs without an answer are reported, never dropped.
- Coverage is reported with its own interval and the number of runs. Never "95%" from 20 runs.
- A pass says the method works when the world resembles the invented data. It does not say the real data
  resembles it. State the conditions tested beside every use of the verdict.
- Never present a figure from invented data as a finding.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`. The verdict files are written all the same, and a failure reads `fails` in them whether
accepted or not. To go on regardless, a person adds the name to `"accept"` in `config/method-check.json`.
Never add it yourself.

- `method-fails`: over all the trials given, the intervals hold the truth less often than claimed, or the bias
  is outside the tolerance. Do not use the method's intervals on real data. Offer: another method, a wider
  interval from `quantify-uncertainty`, or the figure with a plain warning and no interval.
- `too-few-trials`: fewer independent runs than `min_trials` (50). If the method is too slow, ask what to cut.
- `runs-without-answer`: more than 5% of runs give no answer.
- The method passes only where the invented data matches its own assumptions.
- The real data lies outside the tested range: smaller groups, more missing, later records.

## Next

`quantify-uncertainty` when the intervals need replacing; `result-review` before the real result is used;
`build-dashboard` or `data-report` to quote the verdict beside the figures.
