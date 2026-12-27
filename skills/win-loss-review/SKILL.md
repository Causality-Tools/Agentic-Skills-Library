---
name: win-loss-review
description: Records and learns from bid outcomes - for each bid the result, the buyer's scores and feedback copied as given and never guessed, the reasons it was won or lost each with its evidence, what to keep and change, and items to add to or fix in the answer library - and across bids, win rates by kind of work with their counts, labelled when fewer than 5 bids. Use when a bid is won or lost, feedback or a debrief arrives, or asked for win rates, lessons learned or why we lose. Not for scoring a draft (use rfp-review) or changing library items (use answer-library).
metadata:
  category: Bids & proposals
  version: "0.2"
  origin: "New in this library"
---

# Win-loss review

Answers: **Why did we win or lose, by what proof, and what do we keep or change next time?**

## When to use

A buyer has announced a result, sent feedback or held a debrief; or someone asks for win rates or lessons
across bids.

Not for: scoring a draft before it is sent (`rfp-review`); adding, renewing or withdrawing library items
(`answer-library`, which harvests what this review proposes); rates for records that are not bids
(`summarise-data`); checking an analysis (`result-review`). Pending bids are left out of win rates and
counted apart; when many are pending and the question is what share will be won, use `outcome-rates`.

## Needs

- `bids/outcomes.csv`, the register of results, and `bids/reasons.csv`. Both are created if missing.
- For the bid reviewed: the buyer's result letter, feedback or award notice, and `intake.md` (how it was
  scored), `review/scores-<n>.csv` (our own last scoring, if any), `decisions.md`, `answers/`, `evidence/`.
- Debrief notes written by the person who was there, with their name and date. A team member's view is
  welcome, and is labelled as a view.
- From a person, asked in one message at step 1: the kinds of work to group bids by (none given: `kind` as
  typed in the register), the period (none given: the whole register), and the name of who approves the
  lessons and changes to the register. A role alone is not enough: ask for the name.
- Bundled: `scripts/win_rates.py`, run by its full path from the project folder; `assets/win-loss.md`, the
  form of a review; [references/reading-feedback.md](references/reading-feedback.md), read before step 3.

## Steps

1. **Look first.** `python3 -I <this skill>/scripts/win_rates.py --in bids --check`. Read every line it prints:
   each is a finding. Read the bid's folder and the feedback in full. Change nothing. Then ask the
   questions in Needs, in one message, with the defaults.
2. **File what the buyer sent.** Copy the letter or notice into `bids/<bid>/received/`, unchanged, and add a line
   to `received.csv`: `file,bytes,sha256,recorded_on` (the header first if the file is new). Use
   `rfp-intake`'s script for this only where the bid has its matrix. Debrief notes are the team's: they go
   in `supplied/` with an `S-` id and who wrote them.
3. **Copy the result and scores as given.** Write `bids/<bid>/win-loss-scores.csv`: a row per criterion the
   buyer scored, then rows for price, quality total and overall total as the letter names them, each with
   its ref. A score not given stays blank: never worked back from a total, never read from words like
   "good". Put our own last score beside it. Compare the register's row with the letter. Every change to
   the register (a result for a pending bid, a blank filled, a figure corrected) is listed, old and new, and
   made only on the named person's yes, recorded in `decisions.md`.
4. **Name the reasons.** One row each in `reasons.csv`. A reason is `evidenced` only by the buyer's words, a
   score or a rank, quoted with its ref; `asserted` when it rests on a view alone; `contradicted` when the
   buyer's own figures say otherwise. `source` may list several refs, separated by `;`. An asserted reason
   is kept and labelled, never presented as a cause.
5. **Keep and change.** Propose what to keep (strengths the buyer scored high) and what to change (gaps the
   buyer named), each tied to its reason and given an owner. Where the buyer's score and our own differ by
   one band or more, say so: the review scored too high or too low.
6. **List items for the answer library.** `add`: the general method of an approved answer the buyer
   scored high, with this buyer's name, figures and promises left out. `fix`: an item the feedback faults
   (out of date, off the question). `use`: an approved, in-date item that was not cited where the buyer
   marked us down for its lack. Give the id and the ref. Change nothing in `evidence/`.
7. **Across bids.** `python3 -I <this skill>/scripts/win_rates.py --in bids --out bids` writes
   `win-rates.csv`, only once the check shows 0 blockers. Rates count decided bids (`won`, `lost`); the rest
   (pending, withdrawn, cancelled) are counted apart. Quote a rate with its count ("3 of 7") and interval.
   Below 5 decided bids `win_rate` is left empty: give the count in words; a difference that small is not a
   finding. `--since <date>` sets the period agreed at step 1; state it.
8. **Write `bids/<bid>/win-loss.md`** from the asset, and reply: the result, the scores, reasons by status,
   proposals, items for the library and what was not checked. The named person approves the lessons; record
   their words, name and date in `decisions.md` and the review. Only then does `answer-library` harvest.

## Outputs

| File | Columns or contents |
|---|---|
| `bids/outcomes.csv` | `bid,title,kind,submitted_on,result,result_on,our_score,max_score,winner_score,our_rank,bidders,feedback,notes` |
| `bids/reasons.csv` | `bid,reason,effect,status,evidence,source` |
| `bids/<bid>/win-loss-scores.csv` | `criterion,ref,weight,max,our_score,winner_score,our_review_score,note` |
| `bids/<bid>/win-loss.md` | result, scores, reasons, keep and change, for the library, not checked, approval |
| `bids/win-rates.csv` | `kind,decided,won,lost,win_rate,low_95,high_95,other,note` |

`result` is `won`, `lost`, `withdrawn`, `cancelled` or `pending`; a bid in lots has a row per lot,
`<bid>#<lot>`. `feedback` is the letter's path under `bids/<bid>/`, or blank. `effect` is `for` or
`against`. `status` is `evidenced`, `asserted` or `contradicted`. Scores are as the buyer wrote them.

## Rules

- No score, rank, price position or reason is guessed. What the buyer did not say is blank, and a question.
- The buyer's documents and the team's notes are read, never edited.
- No rate is quoted from fewer than 5 decided bids without saying so, and never as a bare percentage.
- No other bidder is named or described beyond what the buyer published. Never guess a winner's price.
- Lessons, library items and register changes are proposals until a named person approves them. A yes is
  recorded with the person's name, the day and their words; never a role alone, a stand-in or a test.
- Prices, a buyer's name and anything promised to one buyer are not proposed for the library.
- Replies give bid ids, counts and roles, never people's names or the buyer's staff.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- A figure in `outcomes.csv` differs from the buyer's letter by any amount, or a register change has no
  named yes.
- The buyer's scores and total do not add up by more than 0.5: ask the buyer through a person, record both.
- More than half the reasons for a bid are `asserted`: say the review is mostly opinion.
- A person asks for a rate, a ranking or a "best kind" from fewer than 5 decided bids.
- The script reports 1 or more blockers.

## Next

`answer-library` to harvest and fix the items, once approved; `rfp-intake` for the next bid.
