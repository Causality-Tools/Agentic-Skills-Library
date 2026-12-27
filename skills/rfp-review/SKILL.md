---
name: rfp-review
description: Reviews a draft bid, tender or questionnaire response the way the buyer's evaluator will score it - mandatory rows answered and compliant, each answer scored on the published criteria with reasons, limits kept, claims checked against evidence that is approved and in date, contradictions, placeholders, another buyer's name, attachments - then a submission checklist and a verdict for a named person to sign. Never fixes what it reviews. Use when asked to review, score, red-team or sign off a bid or proposal. Not for drafting answers (use rfp-answer) or for data analyses (use result-review).
metadata:
  category: Bids & proposals
  version: "0.2"
  origin: "New in this library"
---

# RFP review

Answers: **If the buyer scored this today, what would it get, and is it safe to submit?**

## When to use

A draft response exists, in whole or in part, and someone must decide whether it can go. Also after a redraft.

Not for: writing or repairing answers (`rfp-answer`); reading the buyer's documents (`rfp-intake`); renewing proof
(`answer-library`); reviewing a data analysis, a report of findings or a model (`result-review`); checking a
document or process against an internal policy or standard (`policy-check`); the cost lines behind the price
(`pricing-notes`); learning from a result once it is known (`win-loss-review`); keeping the bid team's wiki
(`rfp-workspace-wiki`).

## Needs

- The bid folder: `received/`, `received.csv`, `matrix.csv`, `intake.md`, `answers/`, `supplied/`. And `evidence/`.
- The submission deadline: proof is judged on that day.
- A reviewer who did not draft the answers. If Claude drafted them in this session, review in a new session
  that is given the folder and not the working notes.
- From a person, if they have one: a list of names that must not appear (other buyers, earlier bids), one a line.
- A named person to sign the verdict.
- Bundled: `scripts/check_answers.py`, run by its full path from the project folder; `assets/review-report.md`; and
  [references/evaluator-checks.md](references/evaluator-checks.md), read before step 5.

## Steps

1. **Fix what is under review.** Number the round `<n>`, one more than the last round in `review/` or
   `decisions.md`. Note the rows covered and the date. Copy `assets/review-report.md` to `review/review-<n>.md` and
   fill it as you go.
2. **Run the mechanical check.**
   `python3 -I <skill folder>/scripts/check_answers.py --in bids/<bid> --on <deadline> --names <file> --out bids/<bid>/review`.
   Every line it prints is a finding. It cannot count pages, open attachments or judge an answer.
3. **Go back to the buyer's documents**, not the team's summary of them. Read the evaluation rules and the scale in
   `received/`. Compare the matrix with the source for every pass-fail row and for 5 other rows or 20% of all rows,
   whichever is more: the text, the limit, the weight, mandatory or not. Look for a requirement with no row, such
   as a terms clause with a deliverable or a time limit: a row accepting all terms does not cover it.
4. **Mandatory and pass-fail rows first.** Each is answered. Its statement is `comply`, `partly` or `do-not`, and
   is true to its proof: a "comply" whose proof covers only part of the requirement, or only a promise, is a
   finding. List every `partly` and `do-not` for the signer, with what the buyer's rules say follows.
5. **Score each scored answer as the evaluator would**, on the buyer's published scale. List the parts of the
   question. Mark each part found, weak or missing in the answer. Give the band whose words fit, quote those words,
   and say why. If no band's words are all true, give the one that fits best and name the words that do not. When a
   pass-fail row fails, still score, labelled as scores if it is put right. Say what is missing for the next band:
   an observation, not a rewrite. Write `review/scores-<n>.csv` and the weighted total with its arithmetic.
6. **Check every claim.** For each marker open the item or the supplied document. The sentence says no more than
   the item: the same figure, period, scope and unit, within its limits on use. A sentence that states a fact
   with no marker is a finding. A customer is named only as its item allows.
7. **Check across answers**: figures, dates, hours, names of things and promises that differ between answers,
   or between an answer and a form, the pricing notes or the terms being accepted. Read rows that overlap side
   by side. Check each win theme in `decisions.md` is used in the same words, and that the words are the buyer's.
8. **Check the pack**: each attachment opens, is the type and name the buyer asked for, and is within its page
   limit by eye. A buyer's form sent back unchanged is not filled in. Forms are complete, and signed by a person.
   Nothing the buyer said not to send is included.
9. **Fill the submission checklist** from the buyer's submission rules and rule-out conditions, each with its
   `ref`: done, not done, or for a person. Include the deadline in the team's time zone and who will upload.
10. **Give the verdict**: `ready`, `ready with caveats` (listed; they go to the signer) or `not ready` (what
    must change, and who owns it). Write the findings table: severity, row, evidence, what is asked of whom.
11. **Hand over.** The verdict goes to the named person to sign, the findings to the owners. Add a dated line
    to `decisions.md`: round, verdict, reviewer. After a redraft, start a new round: run the script again,
    recheck every finding and re-score the answers that changed.

## Outputs

All in `bids/<bid>/review/`.

| File | Columns or contents |
|---|---|
| `review-<n>.md` | the filled template: verdict, findings, scores, checklist, what was not checked, sign-off |
| `scores-<n>.csv` | `id,weight,max,score,band,parts_found,parts_weak,parts_missing,reason,missing_for_next_band` |
| `check.csv` | `id,severity,issue,detail`, from the script |

## Rules

- The reviewer does not fix. No answer, matrix row or evidence item is edited. A reviewer who rewrites an
  answer has become its author, and it needs another review.
- Score only on the buyer's published criteria. Never invent a scale, guess at other bidders or predict a win.
- A claim is supported only by an item that exists, is approved, is inside its review date on the day of
  submission, and says what the sentence says.
- `not ready` when any of these holds: the script reports a blocker; a pass-fail row is not `comply` with
  proof; a mandatory row is unanswered; an answer is over its limit; a stated fact has no usable proof; two
  answers contradict each other; an attachment or signature is missing; an answer would score at or below the
  buyer's rejection threshold.
- Prices are checked for completeness and for agreement with the words. The price itself is a person's.
- Say what was not checked, and why. A review of part of a response is labelled as that.
- A person signs. Claude never fills in the sign-off, and never uploads or submits anything.
- The review names rows, ids and roles. No personal details.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The reviewer drafted the answers.
- The script reports more than 10 blockers: report them, and score only if the owner asks for scores anyway.
- The buyer published no scale or criteria: ask whether to review for completeness and proof only.
- 1 or more sampled rows of the matrix disagree with the buyer's documents: intake must be redone first.
- Fewer than 2 working days remain: review mandatory rows and the pack first, and say what was not reviewed.
- `evidence/` is not available.

## Next

Back to the owners and `rfp-answer` with the findings; `answer-library` for proof that has run out. After the
bid is submitted and approved, `answer-library` to harvest.
