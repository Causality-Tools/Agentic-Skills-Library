---
name: result-review
description: Reviews a finished result independently before it informs a decision or leaves the team - redoes each headline number by a crude second route, traces every number to its table and rows, checks the question, the denominator, the period, the assumptions and the uncertainty, runs through the usual failures, and gives a verdict of ready, ready with caveats or not ready for a named person to sign. Works on anyone's result and never fixes what it finds. Use when asked to review, sanity-check, QA, audit or sign off an analysis, report, dashboard or model, or when asked can we trust this number.
metadata:
  category: Review & assure
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B human-review-report, modeling-audit; Team A e2e-workflow-review"
---

# Result review

Answers: **Is this result justified by the data and the method, and is it ready to be used?**

## When to use

A report, dashboard, table or model output is about to inform a decision or be shared, whoever made it. Also
when a number is doubted, or a result from elsewhere must be judged before use.

Not for: checking that tables are well formed (`data-validate`); testing a method on data with a known answer
(`method-check`); what may be published about people (`disclosure-check`); grading a skill (`skill-review`); whether
a process or document keeps to a policy (`policy-check`).

## Needs

- The result as it will be used: the report, page or table, and the tables in `outputs/` behind it.
- The data it came from (`data/ready/`, and `data/raw/` to recount from), the scripts or the method, the logs.
- The question and the decision it serves: `config/analysis-brief.md`. With no brief, take the question the
  result itself states as the brief and record "no brief" as a major finding.
- A reviewer who did not produce the result. If Claude produced it in this session, review in a new session
  given the result, the data and the brief, not the working notes.
- A named person to sign the verdict. With none, go on and record "no signer" as a major finding.

## Steps

1. **Fix what is under review.** List up to 5 headline claims word for word: value, interval, unit, who or
   what is counted, period. Record each file reviewed with its date and SHA-256. Copy
   `assets/review-report.md` to `outputs/result-review/review.md` and fill it as the steps go.
2. **Say what agreement will mean, before recomputing**: same direction, same side of the decision
   threshold, and within a stated factor or inside the crude range.
3. **Redo each headline by a crude route.** Start from the earliest table, use simpler handling than the
   analysis, and do not reuse its code. Give a range, and say which way the crude route is biased:
   [references/crude-checks.md](references/crude-checks.md) has a route for each kind of result. If the two
   disagree and no reason is found, the result is not supported.
4. **Trace every number.** Each number in the text, each chart and each table cell sampled leads to a table in
   `outputs/`, the command that wrote it and the input it read: `commands.json` beside the table gives the
   command and any stop rule a person accepted. A table with no recorded command is a finding. Numbers quoted
   twice agree. Parts add up to totals. Row counts from raw to analysed reconcile with `logs/changes.csv`
   and the files of removed rows.
5. **Check the question.** Does the result answer what was asked: the brief's population, measure, comparison
   and period? Name any gap and what it does to the reading.
6. **Check the denominator and the period.** Who is in the base, who was left out and why; whether the
   numerator is a subset of it; whether the latest periods were complete when counted; whether a definition,
   a form or a source changed inside the period.
7. **Check the assumptions.** For each the headline rests on: its source, whether it was tested, and whether a
   plausible other value changes the conclusion.
8. **Check the uncertainty.** Every estimate has an interval or a stated reason for none, of the right kind
   and resampling the right unit; the text claims no more than it allows; the decision threshold sits clearly
   outside it, or the text says the result is uncertain. Note whether `method-check` was run.
9. **Go through the usual failures** in [references/usual-failures.md](references/usual-failures.md), each
   with its 5-minute check. Record each as checked, found or not applicable.
10. **Check it reruns and responds.** Run the command recorded in `commands.json`, with `--out` set to a
    folder of the review: the same inputs give the same file, and a deliberate change to a copy of the input
    (drop the latest period, halve one group) moves the output as it should. One that does not move is not
    connected to the data.
11. **List the caveats** a reader needs so as not to misread the result, each stated next to the number it
    limits, not at the end. Name the observation that would show the result wrong, and when it will exist.
12. **Give the verdict** by the rule below: `ready`, `ready with caveats` (list them: they travel with the
    result) or `not ready` (list what must change). Write the findings table: severity, where, evidence,
    what the author is asked. Add blockers and major findings to `logs/issues.csv`.
13. **Hand it to the person to sign, and the findings to the author.** Change nothing in the analysis. When
    the author has answered, review again: recheck each finding and the headline, with the new checksums.

## Outputs

All in `outputs/result-review/`.

- `review.md`: the filled template, with verdict, findings, caveats and sign-off block.
- `crude_checks.csv`: `claim, reported, reported_lower, reported_upper, crude_low, crude_high, route,
  crude_bias, agreement_rule, agrees`.
- Rows in `logs/issues.csv` for blockers and major findings; a dated line in `logs/decisions.md`: the verdict,
  the reviewer, the signer.

## Rules

- The reviewer does not fix. One who repairs the result has become its author, and it needs another review.
- Rerunning the author's script is not a check. Agreement is defined before recomputing.
- An estimate is a figure another sample or a later extract would change, or a model produced: a share, rate,
  mean, median, ratio, difference, adjusted count, forecast, effect. A count of every record of settled
  periods, or a total or average of such counts, is not one: the review writes that reason beside it. An
  estimate has no interval when neither its quotation nor its source table gives a range or a reason.
- The verdict is the first that applies. (1) `not ready`: a crude check disagrees without a found reason; a
  headline number cannot be traced; the conclusion changes within the plausible range of an assumption and the
  text does not say so; an estimate has no interval; a blocker is open in `logs/issues.csv`. Listing the gap
  as a caveat does not lift it. (2) `ready with caveats`: a major finding is open, a reader needs a caveat,
  part of the result was not checked, or there is no brief or no signer. (3) `ready`.
- Say what was not checked, and why. A review of part of a result says so.
- The verdict is about the result as written: a changed result needs a new review.
- A person signs. Claude drafts the review and never fills in the sign-off. Unsigned, it is a draft.
- No personal data in the review: counts and row keys.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The data or method behind a headline number cannot be had.
- The crude route differs by more than the agreed margin and 30 minutes have not found why.
- Neither a brief nor the result states the question or the decision it serves.
- The reviewer produced or shaped the result.
- More than 3 blockers: report them, and let the author rework before the review goes on.

## Next

Back to the author with the findings. Then `disclosure-check` before anything about people is published;
`data-report`, `build-dashboard` or `export-dataset` to hand over, with the caveats.
