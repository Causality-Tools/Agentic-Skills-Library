# The claims register

`Claims-and-Proof` is the one page that says what the product's marketing may claim. Every other page cites it
and adds nothing of its own; `Site-Pages` lists, for each page of the website, which of these claims it makes.
Read this before entering or using a claim.

## The table

| Column | Holds |
|---|---|
| `id` | `C-001`, `C-002` ... in the order entered. Never reused, never renumbered |
| `claim` | The claim in words a page may use, as narrow as the proof. One claim per row |
| `proof` | What shows it is true, in a sentence: what was looked at and what it showed |
| `source` | Where a person can open the proof: a file and version, a page and the date it was read, a record's id |
| `approved by` | The name of the person who approved it for use. Blank until they have. Never the assistant |
| `date` | The day they approved it, `YYYY-MM-DD` |
| `review by` | Optional. The day the claim must be looked at again |

A claim with a blank approver is a draft. It may sit in the register, and one page cites it: `Site-Pages`, when
the live site already makes the claim, because the inventory records the site as it is. No other page uses a
draft. In a wiki that people outside the company can read, write the approver's role and keep the name in the
team's own record.

A source is a file a person can open. If its file name names a customer who may not be named, cite it by kind
and date ("call notes, 2026-11-18") and keep its path in `private/sources.csv` (`ref,path`), so it can still be
opened; ask its owner to rename the file.

On a page, the id goes inside the sentence that makes the claim, before the full stop: `Matches a month of
payments in one pass [C-004].` A sentence that leans on two claims carries both ids. The check reads sentence by
sentence, so an id in the next sentence does not cover this one.

## What counts as a claim

Anything a reader could rely on and later say was untrue: what the product does, how fast, how much, for whom,
compared with what; who uses it; what a customer gained; an award, a certificate, a standard met; a date
something will ship. Opinion that nobody could test ("we care about clear screens") is not a claim. If in
doubt, it is a claim.

## The proof each kind needs

| Kind | Proof that will do | Proof that will not |
|---|---|---|
| What the product does | The code, the documentation or a release note for a named version, opened and read; better, the feature tried | A roadmap, a slide, a memory of a demo |
| A limit or a speed | The limit as set in the code or documentation; a measurement with its method, date, version and conditions | "Up to" a number nobody measured; one lucky run |
| A figure about use or results | The table or report it came from, the period, the denominator, who worked it out | A figure passed on by word of mouth |
| A customer's name, logo or result | That customer's permission record (who, when, which uses), and the source of the figure | A contract existing; a logo on an old slide |
| A customer's words | The words as given, in writing or a recording, and permission to use them | A paraphrase in quotation marks |
| A comparison | The other product's own public page or documentation, with its address and the date read; the same measure for both | A reseller's page, a forum post, a test on unlike settings |
| An award, certificate or standard | The certificate or listing, its scope and its expiry | "Compliant with" a standard nobody assessed |
| Something planned | A published roadmap or announcement | An intention inside the team |

## Wording a claim to match its proof

- Say exactly what was shown. If the test imported 50,000 rows, the claim is "50,000 rows", not "any size".
- Keep the conditions: the version, the plan or edition, the set-up, the period.
- Never round in the product's favour. 38% is not "about 40%" and not "nearly half".
- "Up to" needs the top of the range to have happened and to be typical enough not to mislead.
- A result one customer had is that customer's result, not what "customers" get.
- Superlatives and absolutes ("best", "the only", "fastest", "guaranteed", "100%", "always", "never") need proof
  that covers every case and every rival. That proof rarely exists: say the specific thing instead.
- A comparison names what was compared, on which date, from which public source, and is fair: like with like,
  the other product's current version, and its strengths stated on the page as well as its limits.
- Planned work is called planned. No date unless one is published.

## Gaps and aims

What the team would like to say, cannot prove, and the site does not already say goes under `## Gaps` on the
register page, with what is missing, who could supply it, and the day it was recorded (`asked on`). A wanted
claim in Gaps never appears on another page. A claim the live site already makes is a row, not a gap (next
section). A missing fact that is not a claim, such as a page's owner, is marked where it belongs with
`> **Gap:** <what is missing> - <who could supply it>`.

An ambition may appear on a page only as an aim, in its own sentence or list item that opens with the label
`Aim:` and reads as an aim ("Aim: to cut set-up to under an hour by the next release"). A fact is never labelled
as an aim, and an aim is never used as proof.

## Claims the live site already makes

The site is read as it is, not as it should be. For each site page, list every sentence a visitor could rely on,
its title and description included, and find the register row that says it.

- A row says it: put the id in the page's `claims` cell on `Site-Pages`.
- No row, but proof exists: add a draft row, approver blank, and cite it on `Site-Pages`. The check reports it
  as WAIT until the approver says yes, which is the true state: the site says something nobody approved.
- No proof found: add the row with proof `none found` and the site file and line as its source, and cite it on
  `Site-Pages` (WAIT). In the reply, and as a proposed backlog item, the page is reworded or the claim proved.
- The page says more than the row (a superlative, a rounder figure, "customers" for one customer): the row
  stays as narrow as its proof. What the page adds gets its own row (proof `none found` unless something proves
  it), cited on `Site-Pages` so the check shows it as WAIT, and goes in the reply as a change the page needs.
- Never change the site from the wiki. A change the site needs is the backlog's.

The copy a visitor reads carries no ids. The inventory is what ties a site page to its claims, so a changed site
page means its row is read again.

## Approval and review

- The approver is a person named when the wiki was set up: usually whoever answers for the product. A second
  approver for legal or regulated claims is common; record both names in the cell.
- Show the approver the claim, the proof and the source together. Record their approval only from their own
  words, with the date they gave it. Silence, or an approval of the page in general, approves nothing.
- A changed claim is a new approval: clear the approver and date when the wording or the proof changes. It keeps
  its id.
- A row its own source does not show (an approved "under 2 minutes" whose measurement says 2 minutes 44): narrow
  the claim to what the source shows, clear the approver and date, and ask the approver. That is not two sources
  disagreeing, which is two documents giving different facts: then stop and ask which is right.
- Give a `review by` date to anything that goes stale: comparisons (3 to 6 months), figures about use, a
  certificate (its expiry), anything tied to a version (the next version, or 12 months from the proof's date if
  nothing says). When the date passes, the check fails the pages that use the claim until it is looked at again.
- When a claim stops being true, remove the row and every sentence that cites it, the same day. A row with no
  proof that no page and no site page uses is removed and its wanted claim listed under Gaps. An id is never
  reused.

## Use by other work

Web pages, decks, posts and bid answers are written from the wiki and cite the same ids in their drafts. The
register may feed a bid team's evidence library, entry by entry; a bid's own answers are not marketing pages.
