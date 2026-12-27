---
name: pricing-notes
description: Prepares the notes behind a bid's price for a person to set - the buyer's pricing form and rules, what is in and out of scope, cost lines with quantities and rates from approved sources, assumptions and risks with their effect on cost - and checks that the pricing agrees with the written answers and that the form adds up. May put quantities and cost rates into a copy of the form, never a price, margin or discount. Use when asked to cost a bid, build pricing notes, or check a pricing schedule or rate card. Not for drafting answers (use rfp-answer) or reviewing the whole bid (use rfp-review).
metadata:
  category: Bids & proposals
  version: "0.2"
  origin: "New in this library"
---

# Pricing notes

Answers: **What will this bid cost us to deliver as written, on what assumptions, and does the pricing say the same as the answers?**

## When to use

A decision to bid is recorded and the buyer's pricing form is in hand; or a person has filled the form and
wants it checked; or someone asks for the quantities to be put into the pricing schedule.

Not for: writing the answers or filling other forms (`rfp-answer`); the whole bid's review and verdict
(`rfp-review`, which reads these notes); reading the buyer's pack (`rfp-intake`); learning from a result
(`win-loss-review`); a case for investing, with options and benefits (`business-case`).

## Needs

- The bid folder: `received/` (the pricing form, the specification, the terms), `intake.md`, `matrix.csv`,
  `answers/` (what they commit to in hours, staff and service levels).
- Approved sources of rates and quantities, each in `supplied/` with an `S-` id, who supplied it and when:
  a rate card or cost sheet, a delivery plan with days by role. A rate quoted from memory or an old bid is
  not a source. The answer library holds no prices.
- From a person, in one message at step 1: the names of who owns the rates, who owns the quantities and who
  sets the price (a role alone is not enough: ask for the name), and the contract term, start and end.
- Python 3.10+ with `openpyxl` to read the form. Ask before installing anything.
- Bundled: `scripts/check_pricing.py`, run by its full path from the project folder; `assets/pricing-notes.md`;
  [references/pricing-checks.md](references/pricing-checks.md), read before steps 2 and 6.

## Steps

1. **Look first.** `python3 -I <this skill>/scripts/check_pricing.py --in bids/<bid> --form bids/<bid>/received/<form>`
   lists every sheet, hidden sheets, rows and columns, formulas and line tables in the buyer's form. Read the
   form in full, hidden parts too, and the pricing rules. Change nothing. Ask the questions in Needs.
2. **Write the rules and the scope.** Copy `assets/pricing-notes.md` to `bids/<bid>/pricing/notes.md`. Give
   each pricing rule with its ref, then each item `in`, `out` or `unclear` with the buyer's words and ref. An
   `unclear` item is a clarification question for a person to send.
3. **List what the answers commit to**: hours, days, people, roles, service hours, response times, sessions,
   licences, travel, term. Each goes in `notes.md` with its answer id, and needs a cost line or a reason it
   costs nothing.
4. **Build `pricing/costs.csv`**, one line per cost, and one line for every `out` and `unclear` item too.
   Quantity from the plan, with its ref. Where an answer gives another figure, the plan's stays here and the
   other goes to `assumptions.csv` with its cost effect, for a person to settle. Rate from an approved source
   with its id and place (`S-01#row 4`); none: rate blank, a gap for its owner. `cost` is quantity times
   rate, to 2 decimal places. An `out` line has no rate and no cost.
5. **Assumptions and risks** in `pricing/assumptions.csv`: what is assumed, why, and the effect on cost worked
   from cost lines ("+5 days x S-01 rate = 3,100"), or `not costed` with the reason. Never a guessed figure.
   Each is `open` until its owner agrees it by name.
6. **Check.** `python3 -I <this skill>/scripts/check_pricing.py --in bids/<bid> --form <filled copy> --term <start> <end> --out bids/<bid>/pricing`.
   `--term` checks each rate source's end date against the term. Then read what the script cannot judge:
   the cited place gives that rate for that role and unit, and is a rate card, not a plan quoting a rate;
   every form quantity against `costs.csv` and the answers, by eye where a cell was empty; units as the
   buyer asked; every required line filled, hidden ones too; nothing priced that is `out`.
7. **Hand over.** Reply with cost by section and in total, gaps and unclear items by owner, assumptions with
   their effect, and every finding. A person sets the price, margin and discount. While the form has
   blockers nothing is recorded: they are cleared first, or a named person accepts each in their words. Then
   record what that person set, with their name, the date and their words, in `decisions.md`.

Asked to fill the form: quantities may go into the copy in `answers/files/`; quantities and cost rates into a
working copy, `pricing/costed-<form>`, which is never sent. Never a price, margin or discount.

## Outputs

All in `bids/<bid>/pricing/`.

| File | Columns or contents |
|---|---|
| `notes.md` | rules, scope, commitments, cost summary, findings, what a person must set; from the asset |
| `costs.csv` | `line,item,section,scope,quantity,unit,rate,rate_source,cost,form_ref,answer_ref,notes` |
| `assumptions.csv` | `id,assumption,why,effect_on_cost,owner,status,agreed_by,agreed_on` |
| `check.csv` | `where,severity,issue,detail`, from the script |

`scope` is `in`, `out` or `unclear`. `rate` and `cost` are costs to the bidder, never the price. `form_ref` is
`<form file>#<sheet>!<cell>`, the form's quantity cell this line feeds. `status` is `open`, `agreed` or `dropped`.

## Rules

- Claude never sets, suggests or changes a price, margin, discount or contingency. It prepares the notes.
- A rate comes only from an approved source a person can open. No rate is carried from an old bid.
- Nothing in `received/` changes. Prices go in a copy in `answers/files/`, entered by a person.
- What the answers promise and what the pricing covers say the same: a difference is a finding, never
  settled by Claude choosing one.
- A yes is recorded with the person's name, the day and their words; never a role alone, a stand-in or a test.
- Pricing is confidential: notes stay in the bid folder, never in the answer library or a reply to others.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- 1 or more `in` cost lines have no approved rate, or a rate source's end date falls inside the term.
- A figure in an answer and in the pricing differ by any amount (hours, days, people, sessions, levels).
- The form's arithmetic is out by more than 0.01 on any line or total.
- An `out` item has a cost, or an `unclear` item carries more than 10% of the total cost.
- A hidden row or sheet asks for a figure that is not filled.
- Fewer than 2 working days remain before the team's deadline for a person to set the price.

## Next

The person who sets the price; then `rfp-review`, which checks the pricing against the words.
