# Keeping a bid wiki true

Read before changing a page that exists. It says which sources to read, which source wins, what to do with each
kind of drift, how the list of drift is shown, and what follows from each change.

## Which sources to read

- **First visit**: there is no `wiki-sources.csv` in the workspace. Read every source in full.
- **Later visits**: read every source the register lists whose file changed since the register was last written
  (by the commit log where Git may be used, otherwise by file times), and every file in the workspace it does not
  list. Say which rule you used.

| Source | Look for |
|---|---|
| The received folder | A file not on Received-Documents; a listed file whose size or SHA-256 differs |
| The buyer's clarification answers and addenda | An answer that changes a requirement's words, a limit, a weight, mandatory or not, or a date; a requirement added or withdrawn; detail that changes no words |
| The questions the team sent | A question not in the log; one asked more than 5 working days ago and still unanswered |
| Draft answers | A draft no compliance row points to; a row that points to a draft that is not there; evidence ids; a reused passage |
| The backlog | Owners and states that differ from the wiki |
| Pricing notes and approvals | A figure with a person's recorded approval; a figure without one |
| Decisions: notes, messages, minutes | A decision with who made it, their words and the date |
| Code the bid describes | A capability an answer claims: it is in the code, or the claim is a gap |
| The result | The buyer's letter or feedback: the time for Lessons |

## Which source wins

1. A later document from the buyer over an earlier one. The row takes the words now in force and cites both places.
2. The buyer's documents over anything of ours: a summary, a note, the backlog, the wiki as it was.
3. A person's recorded words over a draft: a price, an approval or a decision exists only where they said it.
4. The code over an answer's description of what the product does.
5. For owners, the Team page and the person's answers over the backlog. Two pages that disagree, or a page and the
   backlog, are listed, never settled.

Two buyer documents that disagree, with no later one settling it, are not resolved here: show both on the page,
work to the earlier date and the stricter reading, and draft a clarification question for a person to send.

## Each kind of drift

"Tell" means: name the person, by role, in the reply's list of what waits for whom. Claude sends nothing.

| Drift | Action | What to do |
|---|---|---|
| A date or time differs from the clause or answer it cites | Fix | Copy the source's words, recompute the ISO time and offset. `Changed by` names only a buyer's document: a correction of the wiki's own error leaves `-` and is said in the reply |
| A deadline restated on another page | Fix | Replace it with a link to Timeline |
| A requirement in a buyer document with no register row | Add | The next unused id, placed where its clause falls (ids are never renumbered); the buyer's words; the source; mandatory as its words say. A compliance row in the same place: `-`, compliance blank, `open`, Owner blank, Notes `owner asked` |
| A clarification changed a requirement's words and the register has the old ones | Fix | The words now in force, both sources, `Changed by` set. Then the knock-on below |
| A clarification adds detail and changes no words | Add | `Changes` stays `none`. Detail a drafter needs goes in the compliance row's Notes, `see <id>`. Detail about a submission rule goes in the Submission-Checklist row for that clause, in its words and Source. An answer that only says the clause is unchanged needs no note |
| A compliance row points at an answer that is not there | Fix the pointer | If a draft for that row exists under another name, point to it. Otherwise `-`, compliance blank, `open`. Tell the owner. Never write the answer |
| A draft no compliance row points to | Fix | When the draft names its requirement; otherwise list it |
| A reused answer not marked | Fix | When its source is shown (a library id, an earlier bid's file); otherwise list it |
| A phone number, email, home address or other contact detail | Fix | Take it out, with any column that holds only contact details. Report the page and line, never the detail. Where Git may be used, search the wiki's log for it (`git log -S`); otherwise say the history was not checked. Rewriting history is the person's decision |
| A figure with no recorded approval, on Pricing-Notes or anywhere | Fix the page | Take the figure off now and set the row `awaiting`. Prose calling it final or agreed becomes the "Awaiting a decision" line: the item and whose decision, no figure. Tell the person who sets the price. Never record an approval or call a figure final |
| An approval, decision or owner that no one's words record | List | Leave the page as it is, and ask who decided |
| A statement whose only source is the wiki itself (a role, a received-on date, a context line) | List | Keep it. Its row in `wiki-sources.csv` gives `the wiki as found` as source, and `checked_against` what it was compared with, if anything. Ask the person to confirm or source it. A Decisions entry is never rewritten |
| The backlog and the wiki disagree on a state or an owner | List | The wiki changes only when a draft, an approval or a buyer's document shows it |
| The team's own deadline falls after the buyer's, or within 2 working days of it | List | Tell the person who set it |
| Proof an answer cites runs out before the submission deadline | List | The item and the answer; tell the item's owner (`answer-library` renews it) |
| A question sent more than 5 working days ago is still unanswered | List | Tell the person who sent it |
| A received document changed since it was listed | Stop | Nothing on the wiki changes until the person says which file is the buyer's |
| A new page, a rename, or a section moving between pages | Propose | On screen first |

## How the list is shown, and when

Before the first edit, show the whole list in one message. Each item: the page and line, what the wiki says, what
the source says with its ref, and the action from the table. Write a contact detail or an unapproved figure as
"(not repeated)".

- **A person is present**: wait for their go-ahead, then make the Fix, Fix the pointer, Fix the page and Add
  changes. List, Stop and Propose items wait for their answer.
- **Nobody can answer** (an unattended run): write the same full list where the run's output goes (its reply, or
  the report file the request names) before the first edit, and say no one has confirmed it. Then make the same
  Fix, Fix the pointer, Fix the page and Add changes; List, Stop and Propose items wait, listed. A flag touches
  only what depends on it, except those that SKILL.md says touch everything. Whether work waits is for the person's own rules.

The reply ends with the same list, each item marked done or waiting, and for whom by role.

## Knock-ons

- **A requirement changed or added.** Its compliance row: a draft written to the old words keeps its path, its
  compliance goes blank, its status `gap`, and Notes reads `changed by <id>` and what the draft no longer meets,
  never a date. The draft itself is not edited: its owner redrafts (`rfp-answer`). Check Submission-Checklist and
  Timeline for the same clause.
- **A requirement withdrawn.** The row stays; its compliance status is `withdrawn`, citing the buyer's words.
- **A date moved.** Timeline, then every checklist item and team deadline that depends on it (see the dates
  reference for counting working days).
- **A new buyer document.** Received-Documents (the script prints its bytes and SHA-256), then read it in full for
  requirements, dates and changes.
- **An answer approved.** Status `approved` only when a named approval is recorded in Decisions or the bid's
  decisions file.
- **A result.** Propose Lessons; Home's stage changes; nothing else is rewritten.

## Approvals and names

- An approval is a person's own words, with their name and the date. A role alone, a backlog state, a file name
  such as "final", or a figure in a draft is not an approval.
- The Team page holds names and roles where the person agreed names belong; otherwise roles alone.
- Replies and reports name pages, rows and roles. They never repeat a contact detail or a figure taken off a page.

## What the script cannot see

It checks ids, links, headers, fingerprints, wording and figures. It cannot tell whether a register row says what
its clause says, whether a draft still meets a changed requirement, whether an approval was really given, whether
a reused answer was marked, or whether a decision is recorded in the decider's words. Read those every time.
