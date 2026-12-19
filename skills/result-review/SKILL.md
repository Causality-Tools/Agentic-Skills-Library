---
name: result-review
description: Reviews a finished result independently before it informs a decision or leaves the team - redoes each headline number by a crude second route, traces every number to its table and rows, checks the question, the denominator, the period, the assumptions and the uncertainty, runs through the usual failures, and gives a verdict of ready, ready with caveats or not ready for a named person to sign. Works on anyone's result and never fixes what it finds. Use when asked to review, sanity-check, QA, audit or sign off an analysis, report, dashboard or model, or when asked can we trust this number.
metadata:
  category: Review & assure
  version: "0.1"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B human-review-report, modeling-audit; Team A e2e-workflow-review"
---

# Result review

Answers: **Is this result justified by the data and the method, and is it ready to be used?**

## When to use

A report, dashboard, table or model output is about to inform a decision or be shared, whoever made it. Also
when a number is doubted, or a result from elsewhere has to be judged before it is relied on.

Not for: checking that tables are well formed (`data-validate`); testing a method on data with a known answer
(`method-check`); checking what may be published about people (`disclosure-check`); grading a skill
(`skill-review`).

## Needs

- The result exactly as it will be used: the report, page or table, and the tables in `outputs/` behind it.
- The data it came from (`data/ready/`, and `data/raw/` to recount from), the scripts or a description of the
  method, and the logs.
- The question and the decision it serves: `config/analysis-brief.md` if there is one, otherwise ask.
- A reviewer who did not produce the result. If Claude produced it in this session, review in a new session
  that is given the result, the data and the brief, and not the working notes.
- A named person to sign the verdict.

## Steps

1. **Fix what is under review.** List up to 5 headline claims word for word: value, interval, unit, who or what
   is counted, period. Record each file reviewed with its date and SHA-256. Copy `assets/review-report.md` to
   `outputs/result-review/review.md` and fill it as the steps go.
2. **Say what agreement will mean, before recomputing**: same direction, same side of the decision threshold,
   and within a stated factor or inside the crude range.
3. **Redo each headline by a crude route.** Start from the earliest table available, use simpler handling than
   the analysis, and do not reuse its code. Give a range, and say which way the crude route is biased.
   [references/crude-checks.md](references/crude-checks.md) has a route for each kind of result. If the two
   disagree, look for the reason. If none is found, the result is not supported.
4. **Trace every number.** Each number in the text, each chart and each table cell sampled leads to a table in
   `outputs/`, the script that wrote it and the input it read. Numbers quoted twice agree. Parts add up to
   totals. Row counts from raw to analysed reconcile with `logs/changes.csv` and the files of removed rows.
5. **Check the question.** Does the result answer what was asked: the same population, measure, comparison and
   period as the brief? Name any gap and what it does to the reading.
6. **Check the denominator and the period.** Who is in the base, who was left out and why; whether the numerator
   is a subset of it; whether the latest periods were complete when counted; whether a definition, a form or a
   source changed inside the period.
7. **Check the assumptions.** For each one the headline rests on: its source, whether it was tested, and whether
   a plausible other value changes the conclusion.
8. **Check the uncertainty.** Every estimate has an interval or a stated reason for none; the interval is of the
   right kind and resamples the right unit; the text claims no more than the interval allows; the decision
   threshold sits clearly outside it, or the text says the result is uncertain. Note whether `method-check`
   was run.
9. **Go through the usual failures** in [references/usual-failures.md](references/usual-failures.md), each with
   its 5-minute check: double counting, survivor selection, incomplete recent periods, small numbers, a
   changed definition, a changed mix, and the rest. Record each as checked, found or not applicable.
10. **Check it reruns and responds.** Where the pipeline can be run: the same inputs give the same output, and
    a deliberate change to a copy of the input (drop the latest period, halve one group) moves the output as
    it should. An output that does not move is not connected to the data.
11. **List the caveats** a reader needs in order not to misread the result, and check each is stated next to
    the number it limits, not at the end. Name the observation that would show the result wrong, and when
    it will be available.
12. **Give the verdict**: `ready`, `ready with caveats` (list them: they travel with the result) or `not ready`
    (list what must change). Write the findings table: severity, where, evidence, what is asked of the author.
    Add blockers and major findings to `logs/issues.csv`.
13. **Hand it to the person to sign, and the findings to the author.** Change nothing in the analysis. When the
    author has answered, review again: recheck each finding and the headline, and record the new file checksums.

## Outputs

All in `outputs/result-review/`.

- `review.md`: the filled template, with verdict, findings, caveats and the sign-off block.
- `crude_checks.csv`: `claim, reported, reported_lower, reported_upper, crude_low, crude_high, route,
  crude_bias, agreement_rule, agrees`.
- Rows in `logs/issues.csv` for blockers and major findings; a dated line in `logs/decisions.md` with the
  verdict, the reviewer and who signed.

## Rules

- The reviewer does not fix. A reviewer who repairs the result has become its author and it needs another review.
- Rerunning the author's script is a rerun, not a check. Agreement is defined before recomputing, never after.
- `not ready` when any of these holds: a crude check disagrees without a found reason; a headline number cannot
  be traced; the conclusion changes within the plausible range of an assumption and the text does not say so;
  an estimate has no interval and no reason; a blocker is open in `logs/issues.csv`.
- Say what was not checked, and why. A review of part of a result is labelled as that.
- The verdict is about the result as written. A changed result needs a new review.
- A person signs. Claude drafts the review and never fills in the sign-off, and an unsigned review is a draft.
- No personal data in the review: counts and row keys only.

## Stop and ask

- The data or the method behind a headline number cannot be obtained: the number cannot be reviewed.
- The crude route differs from the result by more than the agreed margin and 30 minutes have not found why.
- The question or the decision the result serves is not written anywhere.
- The reviewer produced or shaped the result.
- More than 3 blockers: stop, report them, and let the author rework before the review goes on.

## Next

Back to the author with the findings. Then `disclosure-check` before anything about people is published, and
`data-report`, `build-dashboard` or `export-dataset` to hand over, carrying the caveats.
