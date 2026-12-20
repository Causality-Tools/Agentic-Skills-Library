# The page set

What each page of a sales team's wiki owns, what it is written from and what it must not hold. Read before
proposing the structure (build mode) or adding a page (keep mode). Propose a page only if it has a source or a
named owner: a small true wiki beats a large hollow one. Drop what the team does not need. The columns below are
what a page must carry, not a layout to impose: a page that exists keeps its own layout where it already carries
them (a unit inside the price cell is fine).

## The set

| Page | Owns | Written from | Must not hold |
|---|---|---|---|
| Home | What the team sells and to whom, in one paragraph; one line per page | Every other page, so it is written last | Figures; news |
| What-We-Sell | Each offer: what it includes, its unit, its approved list price with who approved it and when, its term | The offer sheet and the approved price list | A draft, proposed or discounted price; a price from one proposal |
| Ideal-Customer-Profile | Who buys and who does not: size, sector, the event that starts a search, who signs, what rules a buyer out | Won and lost deals, the team's own agreed profile | A profile nobody agreed; one customer's details |
| Accounts | One row per account worked: sector, size band, open opportunities by stage, owner role, its page | The CRM export, account notes | Anything personal; figures from an older export |
| Account-<Name> | One account: facts about the organisation with sources, people in the deal by name and role, each open opportunity's stage and value with the export's date, links to its proposals | Public pages of the organisation (with the date read), call notes, proposals | Phone numbers, emails, addresses, home towns, habits, opinions of people; stances |
| Pipeline | Counts and values by the team's open stages, from the latest export, with its date; closed won and lost in the agreed period | The latest CRM export, or the sales backlog if there is no CRM | A forecast nobody made; any figure from an older export |
| Proposals | One row per proposal: account, offer, status, sent on, valid until, a link to it | The proposals folder | Prices that differ from the price list without saying so; drafts as sent |
| Objections | Each objection in the buyer's words, the agreed answer in full, its proof where a source gives one, who agreed and when | Objection notes that record the approval | An answer nobody agreed, or one shortened from the agreed words; a promise the product cannot keep |
| Competitors | Each alternative buyers name: provable notes, each with source and date read, and where it is stronger | Its own public pages, a dated competitor note | Rumour, opinion, a guessed price, anything not public |
| Playbook | The stages, as the team defines them: names, order, enters when, leaves when, who leads | The team's stage definition, its sales process notes | A stage the team has not defined; people's names where a role will do |
| Win-Loss-Lessons | Lessons approved after a deal closed, each with its evidence and count | Win-loss reviews or notes a named person approved | A reason no buyer gave, presented as fact; a rate from under 5 deals without saying so |
| Wiki-Conventions | How this wiki is kept | `assets/Wiki-Conventions.md`, filled in | Anything about the offers |
| Index | Every page, once | The agreed structure | Anything that is not a link |

A glossary only where 5 or more of the team's own terms need one. Accounts get their own page only where there is
more to say than the Accounts row: usually the open opportunities in Propose or later, and won customers.

## How a page opens

One or two plain sentences: what the page holds and, where it helps, what it does not and where that is. The
same style on every page, written on the conventions page. Examples of the shape:

- Pipeline: "Where open opportunities stand, by our stages, from the CRM export named below."
- Account: "<Account> is <what the organisation does, in a clause>. Our open work with it: <link>."
- Objections: "What buyers say most, and the answer the Head of Sales agreed for each."

## Page by page

**What-We-Sell.** One table: offer, what it includes, unit, list price, source. Under it, one line naming who
approved the price list and when, in their words if the source gives them. A price that is proposed, under
discussion or for a later year is not on this page; list it in the reply. A discount rule appears only as the
source states it.

**Ideal-Customer-Profile.** Each line traces to a source: a pattern in won deals (with the count, "4 of 6 won
deals had a finance team of 5 or more"), or the team's agreed profile with who agreed it. A pattern from fewer
than 5 deals is labelled as such. What the team has not agreed is a gap, not a guess.

**Accounts and account pages.** Organisation facts only, each with its source and the date it was read. People
in the deal: name and role in the deal (budget holder, evaluator, signer), nothing else. If the wiki can be read
outside the sales team, roles only. Each open opportunity gets one line: what it is, its stage and value, naming
the export and its date (the Pipeline page holds only totals by stage, so a link cannot show this). A ranking from
the export ("our largest open opportunity") is a pipeline figure too: name the export, or leave it out. Each
proposal is linked to Proposals, or named by its path where there is no Proposals page.

**Pipeline.** Copy `assets/Pipeline.md`, its closing note included. The source line names the export file, its
date and how many rows it has in all (open and closed). The table lists the team's open stages in their order,
each with a count and a value, then a Total row. The closed sentence names the team's won and lost stages as the
definition names them, the period agreed (default: the period the page already uses, else the current quarter)
and the column that dates a close (see the figures reference). Every figure on the page comes from that one
export. If the team has no CRM, the sales backlog is the source, named with the date it was read.

**Proposals.** One row per proposal file: account, offer, status as the file states it (draft, sent, accepted,
declined, replaced), sent on, valid until, and a link: to the proposal's address where a reader can open it (a
shared folder, a document store), otherwise its path in the workspace as code. A proposal replaced by
a later version says so. A total that differs from the list price times the term is a finding, not a fix.

**Objections.** The objection in the buyer's words, the agreed answer as agreed (a shortened answer is drift:
restore it), its proof where a source gives one, and who agreed it and when. An answer that is only a draft is
not on the page; the objection may be, with a gap line naming who must agree an answer.

**Competitors.** One row per note: competitor, the fact, the source (a public page by name), the date read. Say
what the competitor does well. A note with no source or date stays off the page and is listed in the reply as a
gap. A note older than 12 months is checked again before it is used.

**Playbook.** The stage table exactly as the team's definition gives it: same names, same order, same entry and
exit criteria. Who leads each stage by role. A difference (an extra stage, a changed criterion) is brought back
to the definition, and asked of the definition's owner in the reply, with a gap line on the page saying the
question is open. The wiki follows the definition until they decide; a new stage goes into the definition and
the CRM first, then the wiki.

**Win-Loss-Lessons.** Only lessons a named person approved, each with its evidence (the buyer's words, a score,
a recorded debrief) and how many deals it rests on: from `win-loss-review` if it is installed, otherwise from a
review or note that records the approval (see the figures reference, Approvals). A reason with no buyer evidence is labelled a
view, not a cause. With no approved lessons, the page is a gap with who could supply them. Win rates as counts
("3 of 7"), never a bare percentage under 5 decided deals.

## The proposal (build mode)

Show it as a table and wait:

| Page | File | Owns | Sources | Gaps |
|---|---|---|---|---|

Under it: the index as it would read, the kind of wiki, who can read it, the opening style, the size limit, and
the questions still open. One round of changes is normal. Write nothing before the yes.

With nobody to answer, write each question with its default, the proposal and the list of pages to be written
in full before the first edit, take the defaults and carry on: write the registers, then build every proposed
page that has a source, from its sources only, with each gap marked, then `Home` and the index. Pages with no
source stay proposed, not built. Commit nothing. The reply shows the structure, the pages written, every
default taken and the gaps.

## The change list (keep mode)

| Page | Line | Says now | True now | Source | Change |
|---|---|---|---|---|---|

One row per change, from the check and from reading: every edit has a row, a reworded opener or a reordered
list included. A personal detail is described ("a phone number"), never copied into the list. Under it: pages
from the set that the wiki lacks but has a source for (proposed, not built, until the person says yes); what was
found but is not for this skill (a decision for the playbook owner, a draft price for the person who approves
prices); and what was not checked.

With nobody to answer, write each question with its default and the change list in full before the first
edit, take the defaults and carry on, making only the changes these rules make clearly right: figures from the latest export, the approved price in place of a draft one, a personal detail removed,
a page put in the index, a page brought back to the stage definition, an agreed answer restored. New pages,
renames, moves and open questions wait, listed. Commit nothing. The reply shows the change list, every default
taken and what waits.
