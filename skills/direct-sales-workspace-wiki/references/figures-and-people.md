# Figures, prices, competitors and people

Read before writing any price, pipeline figure, competitor note or person's name on the wiki. Every rule here
follows from one: a sales team acts on what the wiki says, so it says only what a source a person can open says.

## The CRM export

- **Which is the latest.** The export with the latest date in its file name or in its own content (a header
  line, an `exported_on` column). Never the file's modified time: copies and downloads change it. Two exports
  with the same date, or none with a date: stop and ask.
- **Read it whole.** Count the rows, list the columns, list each stage with its count. The script finds a
  column whose name holds `stage`, one holding `value` or `amount` and one holding `close`; name a column in the
  config (`stage_column`, `value_column`) only where it would not find it or would pick another; `close_column`
  always goes with `closed_since` (below), so the page and the check date closes the same way.
  Note rows with a blank stage or value: they are counted apart and named in the reply by their id, never
  guessed.
- **Check it against the one before.** Fewer than half the rows of the previous export, a stage that vanished,
  or values in another currency mean the export may be partial or filtered: stop and ask.
- **Figures.** Count and value by stage, in the team's stage order, summed from the rows. A Total row is the sum
  of the stages the table lists. Values keep the export's currency and are written in full ("46,700 GBP"); a
  rounded form ("47k") only if the page says so once.
- **Closed deals.** Counted apart from the open pipeline, by the team's won and lost stages, for one period:
  the one the person names; by default the period the page already uses, else the current quarter. A deal is
  dated by the export's close-date column; with none, by the expected-close date on a closed row, and the page
  says which column. Put the period's start in the config as `closed_since` and the column as `close_column`,
  so the script checks the sentence against the same rows.
- **No other figure.** No forecast, weighted pipeline, win rate or average deal size unless the team's own
  method is written down and a person asks for it; then the method is named on the page.
- **Its date goes with it.** Every page or sentence with a pipeline figure names the export and its date. A
  ranking or comparison drawn from the export ("our largest open opportunity") counts as a pipeline figure. A
  figure from an older export is a finding in keep mode: list it, then replace it from the latest export. A
  sentence's figure counts too, not only the table's: on the pipeline page the script checks each one against
  the export's stage totals, but on other pages only reading finds it.
- **The sales backlog instead.** With no CRM, the backlog (a board, a list) is the source: name it and the date
  it was read, count its items by the team's stages, and say on the page that it is the backlog.

## Stages

The team's stages come from one place the team agreed: a process note, the CRM's own stage list, a decision
record. Copy the names exactly, in order, into the config with `stages_source`. A page whose stages or
criteria differ from the definition (an extra stage, a changed entry or exit) is brought back to it, with a gap
line saying the question is open, and the difference is asked of the definition's owner (whoever the
definition names, else the person who approves the playbook). Never add a stage or
pick the nearest name. Stop instead when the export uses a stage outside the definition (its figures cannot be
placed) or the definition has 2 versions.

## Prices

- **The price register** `sales/prices.csv`, in the workspace: one row per item, unit and price in an offer
  sheet or price list, with `valid_from` and `valid_to` where the source gives a term, and `status`
  `approved`, `draft`, `withdrawn` or `expired`. Not deal totals from proposals, not competitors' prices.
  `approved` only where the source records the approver and the date (a signed price list, an approval note:
  see Approvals); copy who and when into the row. A price marked draft, proposed, for discussion, for a later
  year, or with no approver is `draft`, kept in the register so the check can find it on a page; who proposed
  it goes in `source`. A term named by a year runs 1 January to 31 December unless the source says otherwise.
- **On the wiki** only `approved` rows appear, as the source states them: same unit, same currency, same term.
  A price in a proposal is that deal's price, not a list price. A discount appears only as a rule the source
  states, never as a figure Claude worked out.
- **Claude never** sets, suggests, rounds or approves a price, a discount or a margin, and never moves a draft
  into the register as approved. A draft found on a page as a price is a finding: replace it with the approved
  price for the same item, or, if there is none, a gap line; say in the reply, for the person who approves
  prices, that the draft was on the wiki and who proposed it if the source says.
- **A term.** A price list with a term ("for 2026") says so on the page. If the term ends within 30 days and only
  a draft exists for the next, add a gap line for the next term's prices.
- **Two approved values** for one item and unit: neither goes on the wiki until a person settles it.

## Competitor notes

- A note is a fact about the competitor that its own public material shows: its pricing page, its documentation,
  its published terms. Record the page by name and the date it was read.
- Say what the competitor does well, as fairly as what it lacks. Compare like with like (same unit, same plan).
- Leave off: rumour, opinion ("losing customers", "support is poor"), anything from a private or leaked
  document, a price that is not on its public pages, anything about its staff. An unsourced claim in a note is
  listed in the reply as a gap with who wrote it; it is never copied onto a page.
- A note read more than 12 months ago is checked again before it is relied on.

## People and accounts

- **An organisation** may be described by what it publishes or what it told the team in a recorded call: sector,
  size, sites, how it works today. Each fact has its source and date.
- **A person** appears by name and role in the deal (budget holder, evaluator, signer, user) and nothing else.
  Never their phone number, email, address, home town, family, health, habits, hobbies, travel, or the team's
  opinion of them. Never a stance, influence or relationship rating: those belong in `stakeholder-analysis`'s
  register, which is internal and stays out of the wiki.
- **Who can read the wiki** decides how far names go. Readable by the sales team only: names and roles.
  Readable more widely (partners, customers, the public): stop; offer roles only, and no prices or pipeline.
- **A personal detail found on a page** is reported by page and line and what kind it is ("a phone number"),
  never repeated in the reply, the change list or a commit message. Its removal is in the change list; with
  nobody to answer, it is removed, since no rule allows it to stay. Removing it from the page does not remove it from the wiki's history: say so, and leave any
  history rewrite to the person. Claude never rewrites or pushes history.
- **A customer named on a page** is fine inside the team. A customer who asked not to be named, or one under a
  confidentiality term, is described without the name ("a regional haulier").

## Approvals

An approval counts only as a source records it: who approved, and when. In the approver's own words, or noted
by whoever wrote it down ("Agreed by <name>, <date>" in a team note): record the approver's name and date, and
say in `source` who recorded it. A group's agreement ("agreed at the team meeting") is recorded as the group and
the date, with who recorded it. An approval is never inferred from a role, a habit or silence, and Claude never
records one for itself or for anyone it has not seen recorded.

## The sources register

`wiki-sources.csv`, in the workspace, never in the wiki:
`page,section,says,source,checked_against,approved_by,approved_on`. One row per section written or changed.
`source` is a file and a place in it (`crm/<export>.csv`, `offers/<sheet>.md#price-list`); `checked_against`
what it was checked against (the export's row count, the register row), or `not checked` where the page cites a
source outside the workspace (a website, call notes): keep such a fact, say so in the reply, and make it a gap
only if nobody can open the source. `approved_by` and `approved_on` as the Approvals section says. A section
being written or changed that has no source at all is made a gap or taken out; facts not checked in sections
left alone are named in the reply.

## The config

`config/direct-sales-workspace-wiki.json` holds `stages` and `stages_source` (always), `currencies`,
`closed_since` with `close_column` (when the pipeline page has a closed sentence), and `kind`, `stage_column`,
`value_column` only where the script would guess wrong. The export, the price register and `--today` go on the
command line, not in the config.

## Before saying it is done

- Every figure on a changed page traced to its source, and every pipeline figure to the latest export.
- Every price on the wiki an `approved` row of the register, with approver and date; drafts stay `draft`.
- Every stage name in the team's definition.
- No contact detail or personal detail on any page; the script's contact check and a reading both clean.
- Gaps listed with who could fill each.
