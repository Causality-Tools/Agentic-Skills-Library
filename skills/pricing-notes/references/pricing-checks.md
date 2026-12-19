# Pricing checks

Read before writing the rules (step 2) and before checking (step 6).

## Reading the buyer's pricing rules

Find each of these, with its ref, in the invitation, the form's instruction sheet, the terms and the
specification. A rule the buyer did not state is a question, not a default.

| Rule | Look for |
|---|---|
| Currency and tax | the currency, whether prices exclude or include tax, which tax |
| Units | per day, per hour, per user, per year, per session; what a "day" is in hours |
| Fixed or indexed | how long rates hold, any index or review date, a cap on rises |
| What must be included | travel, expenses, licences, hosting, support, exit and handover |
| What must not be priced | items the buyer does itself or buys elsewhere; optional items priced apart |
| Term | the contract length and any extension, and whether each year is priced |
| Price evaluation | the formula (lowest price over this price times weight, or another), and any abnormally low test |
| Form rules | cells not to change, rows not to add, formulas not to overwrite, the file format to return |

## Reading the form

- Open every sheet, including hidden and very hidden ones. Unhide nothing in the received file: read it
  with a program that reports state without saving, which the script does.
- A hidden row or column may hold a required line, a formula the total depends on, or an old version.
  Report each with what it holds and whether the buyer requires it.
- Note formulas: a total typed over a formula breaks the buyer's own check. A formula with no saved value
  must be opened in a spreadsheet program by a person to see its result.
- Note cells locked or shaded by the buyer, and where the buyer wants a figure, a word or nothing.

## Scope

- `in`: the specification or the form requires it. Quote the words.
- `out`: the buyer says it does it itself, buys it elsewhere, or does not want it. Quote the words.
- `unclear`: neither. Write a clarification question that gives nothing away about the price or the approach.

An item that is `out` is never costed or priced, even as "optional", unless the buyer's form asks for options.

## Commitments in the answers

Walk every answer and supplied document for figures that cost money. Typical ones:

- people: named roles, how many, how many days or hours a week, for how long;
- service: hours of cover, response and fix times, availability, reporting meetings;
- delivery: sessions of training, workshops, site visits, phases and their lengths;
- things bought: licences and their count, hosting, third-party services, travel.

Put each in the commitments table with its answer id and its figure. Then match it to a cost line. Convert
units openly: "one day a week for 46 weeks" is 46 days; say which weeks were counted and why.

Where the plan and an answer give different figures, `costs.csv` keeps the plan's, and the answer's goes to
`assumptions.csv` with the cost of the difference ("answer Q3: 46 days, not 24: +22 days x S-01 row 3 =
12,320"). A person settles which is right; the answer or the plan is then changed by its owner.

## Rate sources and the term

- A rate source is a rate card or cost sheet supplied by its owner. A plan that quotes a rate, an old bid,
  or a figure from memory is not one, even when it sits in `supplied/`.
- Each source should say until when its rates hold. Give `--term <start> <end>`; the script reads the end
  date from a `valid_to` column in `supplied/index.csv`, or else from a line in the source such as "valid
  up to 2027-09-30", and reports a source that ends before the term does. A source with no end date: ask.
- The script finds the rate in its source's text and flags a line that says the rate came from an earlier
  bid. It cannot tell whether the line it found is the right role and unit: read the cited place.

## Arithmetic

- Each line: quantity times rate equals the line total, within 0.01. A line with no quantity or rate in the
  form is not checked by the script: read it, and check its quantity against `costs.csv` by eye.
- Each subtotal: the sum of its lines. Each total: the sum of its subtotals or lines, before tax.
- Totals including tax: tax at the buyer's stated rate on the stated base. The script does not check these;
  do it by hand and show the working.
- Years: where each year is priced, check the years add to the whole-term total.

## Assumptions and risks

An assumption is something the costs depend on that the buyer has not stated ("the buyer provides test data
by week 4"). A risk is something that would change the cost if it happened. For each:

- the effect, worked from cost lines: quantity change times the sourced rate;
- or `not costed`, with the reason (no rate, no basis for a quantity);
- the owner who agrees it, and its status.

Never put a contingency figure in on your own judgement: a contingency is part of the price, and a person's.

## What goes to the person who sets the price

- total cost by section, with the number of lines and the number of gaps;
- the assumptions with their effects, open ones first;
- the findings, worst first;
- the buyer's price formula, so they can see what a change in price does to the score.

They set the price, the margin and any discount. While the form has blockers, nothing is recorded: each is
cleared, or a named person accepts it in their words. Then record the decision with their name, the date
and their words. A role alone, a stand-in or a test is not a decision.

## Filling the form

- Quantities from `costs.csv` may go into the copy in `answers/files/`, where the person enters prices.
- Quantities and cost rates may go into a working copy, `pricing/costed-<form>`, so a person sees the cost in
  the buyer's shape. It is labelled as costs and never sent.
- Prices, margins and discounts are never written, in either copy.
