# Reading a buyer's documents

Read this before reading the pack. It says how to read each file type in full, where requirements hide, how to
fill the harder columns, and how to write a clarification question.

## Each file type, in full

- **Word (`.docx`).** A zip of XML. The body is `word/document.xml`; read the headers, footers, footnotes,
  comments and text boxes too (`word/header*.xml`, `footnotes.xml`, `comments.xml`). Tables often hold the
  questions. Tracked changes and comments left in by the buyer are information: quote them, do not rely on them.
- **Workbook (`.xlsx`).** List every sheet with its state: visible, hidden or very hidden. Read hidden sheets,
  hidden rows and hidden columns. Look at merged cells, cell comments, the lists a cell allows (they are the
  permitted answers), and formulas that hold weights or totals. Note which cells are for the bidder to fill.
- **PDF.** If a page has no text it is a scan: say so and ask for a text copy. Never work from a guess at it.
  Fillable forms are forms: each gets a row.
- **A portal.** Questions that exist only on a portal are not in `received/` until a person exports or copies
  them. Ask for that. Do not sign in.
- **Covering messages and notices.** They often carry the dates and later changes. They are received too.
- **Archives.** Unpack a copy outside `received/` to read it; the archive itself stays as it came.

Count before and after: pages, sheets, tables, questions. A question list of 40 with 38 rows has lost two.

## Where requirements hide

| Place | What is usually there |
|---|---|
| Terms and conditions | insurance levels, certificates to hold or supply, guarantees, where data is kept, audit rights, notice periods, liability, anything "to be supplied with the tender" |
| Instructions to bidders | route, file types, naming, language, fonts, signatures, number of copies, how long the offer stays open |
| Evaluation section | weights, the scale, minimum scores, tie-breaks, what is not read |
| Specification | every "must", "shall", "is required to" and "at least" |
| Forms, declarations, appendices | things only a person may sign; lists to complete; conflicts of interest |
| Pricing notes | currency, tax, fixed or indexed prices, caps, what must be included |
| Definitions | a defined term can widen a requirement |
| Addenda and question-and-answer logs | changes that override the first issue |
| Footnotes and small print in tables | limits and exceptions |

Words that make a row mandatory: must, shall, is required to, will be rejected, pass or fail, minimum, at least,
no later than. Words that do not: should, may, desirable, preferred. When a document mixes them loosely, keep
the buyer's word in `text` and ask.

## Filling the columns

- **kind.** `question`: answered in prose and usually scored. `requirement`: something to meet, answered with a
  compliance statement. `form`: a document of the buyer's to complete. `attachment`: something of the bidder's
  to supply, such as a certificate or a case study. `pricing`: any price or rate. `declaration`: a statement a
  person signs. A yes-or-no confirmation is a `requirement` where proof can show it, and a `declaration` where
  only a person with authority can make it.
- **One row or several.** One row for each thing scored or checked on its own. A question with three parts and
  one score is one row. A clause with two separate obligations is two rows. A document asked for inside a
  question stays in that question's row, noted, unless the buyer also lists it as a part of the response.
  Where the buyer asks for two of something, each with its own limit, make two rows.
- **weight.** Weights nest: a question may be 20% of quality, and quality 60% of the whole. Put the figure the
  buyer printed beside the row and say in `notes` what it is a share of. Do not multiply them through in the
  matrix; do it in the summary and show the sum.
- **limit.** Record what counts towards it (headings, tables, captions, attachments) in `notes`, and what
  happens beyond it. A limit given for a section applies to each row in it only if the buyer says so.
- **mandatory.** `pass-fail` for a test or an item where the buyer says a failure ends the bid, or where a
  document says the tender "will be rejected" without it. `yes` for an obligation with no such wording. A
  minimum score on a scored question is not pass-fail: the row is `yes`, and the threshold goes in `notes`
  and in the rule-out list.
- **ref.** The main place. If the requirement is stated in one document and its form sits in another, the
  second place goes in `notes`.
- **Terms.** One row for accepting the terms as a whole, which a person with authority decides. One more row
  for each clause that puts on the supplier something the bid must show it can meet: a document to supply, a
  level of service, a time limit. Payment, liability and termination stay with the person accepting the terms.
- **Overlap.** Two rows that ask for the same thing both stay. Note each in the other's `notes`. The buyer may
  score them with different people, and may forbid one answer from pointing at another.

## Dates

- Write the date as printed, then as an ISO time with its offset (`2030-03-04T12:00:00+01:00`), then in the
  team's own time zone. Check whether clocks change between now and the deadline.
- "Midnight", "close of business" and "end of day" are unclear: ask which minute is meant.
- "Working days" follow the buyer's calendar. Ask if public holidays differ.
- The portal's clock decides. An upload that starts before the deadline and ends after it is late.
- Record file size limits and how many files the portal takes.

## What rules a bidder out

Late; sent by the wrong route or in the wrong file type; a missing signature or form; a mandatory item left
unanswered; a fail; a score under a stated minimum; text beyond a limit; a changed form; terms accepted "subject
to" something where the buyer forbids it; contact with the buyer outside the stated route; an undeclared conflict
of interest; a variant bid where none is allowed; an offer that does not stay open for the stated time.
List only those this buyer states, each with its `ref`.

## Clarification questions

- One question each, with the `ref`, in neutral words: "Clause 2.3 gives 8 March and the workbook gives 10 March.
  Which applies?"
- Give nothing away about the approach, the price or a weakness. Ask what the requirement means, not whether a
  particular solution would be acceptable, unless a person decides to.
- Ask early. Answers usually go to every bidder.
- A requirement that cannot be met as written is a question for a person first: ask the buyer, offer an
  alternative, or do not bid.

## Questionnaires

A security or supplier questionnaire is the same job with fewer documents. Each question is a row. Record the
answer choices the form allows and whether proof must be attached. Dates and scoring are often not stated:
write "not stated", and ask the person who sent it.
