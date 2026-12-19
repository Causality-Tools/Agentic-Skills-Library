# Reading a buyer's feedback

Read before copying scores or naming reasons. The letter is evidence; the team's memory of the bid is not.

## What a result letter usually holds

| Part | What to take | What to leave |
|---|---|---|
| Result | won, lost, lot by lot | the tone of the covering words |
| Scores | each criterion's score, its maximum and weight, as printed | a score worked back from a total |
| Totals | quality, price and overall, ours and the winner's where given | a total you added up yourself, except as a check |
| Rank | our place and the number of bidders, only where stated | "close second" unless the letter says it |
| Comments | the evaluator's words, quoted, with the criterion they belong to | adjectives turned into scores |
| Price | our price score or rank, where given | the winner's price; it is almost never given |

Copy a figure with the same decimals, scale and unit as the letter. A score of "3 (good)" on a 0 to 5 scale
is `3`, max `5`. A weighted score of 18 out of 30 is `18`, max `30`, weight `30`. Do not convert one into the
other in the scores file: the note column can say how the buyer weighted it.

## Checking the figures

- Weighted scores should add to the quality total, and quality plus price to the overall total. Add them up.
  A difference of more than 0.5 is listed and asked about; both figures are recorded as printed.
- Copy price, quality total and overall total as rows of the scores file too, named as the letter names them.
- The register (`outcomes.csv`) was often typed by hand from a call or an email. Compare each figure with the
  letter. A transposed digit (61.5 typed as 71.5) changes the lesson.
- A score with no letter behind it is not a score: list it, and ask where it came from.

## Naming reasons

A reason says what about the bid moved the result, and which way.

- **Evidenced**: the buyer's comment on a criterion, a score at the top or bottom of the scale, our price
  rank or price score. Quote the words, or give the figure, with its ref.
- **Asserted**: a view from the team with nothing from the buyer behind it ("we lost on price", "they wanted
  the incumbent"). Keep it, with who said it, as a question for the next debrief.
- **Contradicted**: the buyer's figures say otherwise. A team that says it lost on price, when the letter
  gives it the full price score, lost on quality.

One comment can carry two reasons (a strength and a gap). One reason can rest on several comments, and a
contradicted one on two sources (the view and the buyer's figure): list them in `source`, separated by `;`.

## Comparing with our own scoring

Where `review/scores-<n>.csv` exists, put our score for each criterion beside the buyer's. A difference of one
band or more is a lesson about the review itself: which part of the question did the reviewer think was
answered, and what did the evaluator say was missing? Never use the gap to argue with the buyer's score.

## Across bids

- A rate needs a stated period, a stated set of kinds, and a count. "3 of 7 implementation bids won in
  2025-01-01 to 2026-12-31" is a finding; "43%" alone is not.
- With fewer than 5 decided bids in a kind, give the count only. Two wins from two bids is not a 100% rate:
  the interval runs from about 34% to 100%.
- Withdrawn, cancelled and pending bids are not losses. Count them apart. When many are pending, the share
  won so far is biased: say so, or use `outcome-rates` for a delay-adjusted share.
- Reasons across bids: count bids, not mentions, and only `evidenced` reasons. A theme in 2 bids of 10 is
  worth watching, not yet a pattern.

## Proposals for the library

- `add` only an answer approved in that bid's `decisions.md` and scored in the buyer's top two bands, and only
  its general method: the buyer's name, its figures and every promise made to that buyer are left out.
- `use` an approved item, in date on the day of submission, that would have answered a part the buyer marked
  us down for, but was not cited. The lesson is for the drafter; the item needs no change.
- `fix` an item the evaluator faulted: name what is wrong (age, scope, a missing figure), not a new wording.
- Neither prices nor anything promised to that buyer alone.
