---
name: answer-library
description: Keeps the approved library of reusable bid answers and proof - wording, case studies, credentials, policies, figures - one file per item with source, owner, approver, review date and status. Adds an item only with a source and a named approver, marks items past review as expired, never deleting them, finds items that fit a question, and harvests items from a finished, approved bid. Use when asked to add to, update, check, search or tidy the answer or evidence library, or what proof backs a claim. Not for drafting a bid's answers (use rfp-answer) or a customer story (use case-study).
metadata:
  category: Bids & proposals
  version: "0.2"
  origin: "New in this library"
---

# Answer library

Answers: **What can we truthfully say about ourselves, where is the proof, and who approved it?**

## When to use

Before a bid, to see that the proof is current. When someone offers a new answer, case study, certificate, policy
or figure. When a question needs proof. After a bid is finished, to keep what was good.

Not for: writing the answers to one buyer's questions (`rfp-answer`); reading a buyer's documents (`rfp-intake`);
judging a draft bid (`rfp-review`); why a bid was won or lost (`win-loss-review`, which proposes items to add or
fix). Claims for public pages have their own register.

## Needs

- `evidence/` in the project folder: `index.csv` and one file per item. It is created if missing.
- For a new item: its source (a document a person can open, and the place in it), its owner, and a named
  approver. For a customer's name, words or results: that customer's permission, with who gave it and when.
- The date of the next submission deadline, if a bid is in hand.
- Bundled: `scripts/check_library.py`, run by its full path from the project folder; `assets/evidence-item.md`, the form of an item; and
  [references/item-kinds.md](references/item-kinds.md), read before adding or harvesting.

## Steps

1. **Look first.** `python scripts/check_library.py --in evidence --by <submission deadline>`. Report the counts
   by status, each blocker, and each item that passes its review date before the deadline. Change nothing.
2. **Mark what has expired.** The same command with `--mark-expired` sets `expired` on each approved item past
   its `review_by`, in the index and in its file. List them by owner with what a renewal needs. An item marked `approved`
   that lacks a source, an approver or a needed permission is not approved: tell its owner, and set it to
   `draft` when they agree.
3. **Find items for a question.** Read `index.csv`. Shortlist on `kind` and on the words of `title` and `claim`,
   then open each shortlisted file. For each give its id, claim, limits on use, `review_by`, and whether it
   answers the question, part of it, or is background only. Offer as usable only items that are `approved`,
   have no blocker, and are inside their review date on the day of submission. List the rest apart as "exists,
   cannot be used", with the reason. If nothing fits, say so: it is a gap, and name who might own it.
4. **Add an item.** Copy `assets/evidence-item.md` to `evidence/<id>-<short-title>.md` with the next unused id.
   Open the source and check the claim against it: the claim is one sentence that says no more than the source,
   keeping its period, scope and unit. The item is `draft`. It becomes `approved` only when the named approver
   has said yes: record their words, their name and the date in the file, and set `review_by` to the day the
   source itself runs out, or else a date the owner gives. Add the line to `index.csv`.
5. **Change an item.** A new claim or new wording is a new item with a new id. The old one is set `withdrawn`
   and says which item replaced it. A renewal (the same claim, a new source and date) updates the item and is
   approved again.
6. **Settle repeats.** Two items with the same claim: propose which stays; the owner decides and the other is
   `withdrawn`. Two items with the same claim and different figures: neither is used until a person has
   settled it from the sources.
7. **Harvest from a finished bid**, only where its answers were approved by a named person in that bid's
   `decisions.md`. For each approved answer, propose passages worth keeping, each as a `draft` item whose
   source is the answer file and the evidence it rested on. Take out the buyer's name and anything promised to
   that buyer alone. Do not copy what an item already says: point to it. Each draft waits for its approver.
8. **Check again and reply**: items added, marked or withdrawn by id, what awaits an approver, and the gaps.

## Outputs

| File | Columns or contents |
|---|---|
| `evidence/index.csv` | `id,title,kind,claim,source,owner,approved_on,review_by,status,file` |
| `evidence/<id>-<short-title>.md` | a header repeating the index fields, plus `approved_by` and `permission`; then `## Approved wording`, `## Limits on use`, `## Approval` and `## History` |

`id` is `E-001`, `E-002` and so on, never reused. `kind` is `answer`, `case-study`, `credential`, `policy`,
`figure` or `profile`. `status` is `draft`, `approved`, `expired` or `withdrawn`. Dates are `YYYY-MM-DD`.

## Rules

- No item is approved without a source and a named approver. Claude never fills in `approved_by` on its own
  judgement, and never approves its own draft.
- Nothing is deleted. An item that is out of date is `expired`; one that is wrong or replaced is `withdrawn`.
- A claim says no more than its source. No rounding up, no "over", "leading" or "many" that the source does not give.
- A customer's name, words or results need that customer's recorded permission. Without it the item may be
  approved only in a form that does not identify them.
- A person's experience is approved by that person, and holds nothing they did not agree to.
- No prices, and nothing promised to one buyer only, are kept as reusable items.
- An expired, draft or withdrawn item is never offered as proof.
- The library is confidential. Replies give ids and counts, not people's names.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- More than 20% of approved items are past their review date: tell the owner before a bid relies on the library.
- 2 items give different figures for the same claim.
- A source cannot be opened, or does not say what the claim says.
- A bid to harvest from has no recorded approval, or would yield more than 30 drafts.
- Fewer than 14 days remain between an item's `review_by` and the submission deadline.

## Next

`rfp-answer` to draft from the library; `rfp-intake` when a new request arrives.
