# Dates, working days, and the sources register

Read before the survey in either mode. It fixes which day is today, how working days are counted, how the buyer's
time zone is written and checked, and how `wiki-sources.csv` is kept.

## Today

Today is the computer's date. If it falls before the latest date on which a document in the workspace was issued,
published, sent or written (as the document itself states, never its file time, and never a due, review or valid-to
date), the bid is invented, copied or archived: use that date instead. Either way, say in the first message which
date is today and why. Every rule that counts days counts from it: a submission deadline fewer than 2 working days
away, a question unanswered for more than 5 working days, proof that runs out before the deadline.

## Working days

- Monday to Friday. Public holidays only when the person gives the calendar; otherwise say they were not counted.
- **"N working days from A to B"** counts the working days after A, up to and including B. From a Wednesday to the
  Friday of the same week is 2.
- **A deadline "fewer than 2 working days away"**: fewer than 2 from today to the deadline's day.
- **A team deadline "within 2 working days" of the buyer's**: 2 or fewer from the team's date to the buyer's.
- **Team deadlines** are those a recorded decision sets, cited on Timeline. A backlog due date is not one: mention
  it only when it falls after the buyer's deadline.

## Time zones

- On Timeline, "As written" copies the source's words, the weekday and time included: the script looks for them.
  The opening line gives the zone as the buyer wrote it.
- The ISO time carries the offset that applies on that day in that zone: check whether clocks change between now
  and the date. A date with no time stays a date (`YYYY-MM-DD`).
- For the script's `--tz`, use the IANA zone name that matches the buyer's words (the zone of the place the buyer
  names, or of its own address). Say in the reply which name was used and why. If no single zone fits, leave
  `--tz` out and say the offsets were checked by eye.
- "Midnight", "close of business" and "end of day" are unclear: copy them, leave the ISO time out, and ask.
- When the buyer names no zone, write "not stated" and ask. Never assume the team's own zone.

## The sources register

`wiki-sources.csv`, in the workspace and never in the wiki:
`page,section,says,source,checked_against,approved_by,approved_on`.

- **Which rows.** Building: one row per section written. Keeping: one row per section changed, and on a first visit
  one row per section read, so the next visit knows what was checked and against what.
- **page**: the file name without `.md`. **section**: the heading; `opening` for the text above the first heading;
  a table row's id (`R-06`) for a row that rests on its own source. A whole table may have one row when each table
  row cites its source. A page and section may repeat when their claims rest on different sources. A section that
  states no fact (an opening that only says what the page holds) needs no row.
- **Read or changed.** On a first visit, `says` ends with `(changed)` or `(added)` for each section this visit
  changed; the rest were read.
- **says**: the claim in a few words. Never a contact detail or a figure that is not approved.
- **source**: workspace-relative paths, with the place after `#` (`received/<file>#4.2`). `the wiki as found` for a
  fact with no other source; it is then also listed for the person.
- **checked_against**: what the claim was compared with to confirm it, besides its source: the clause read word for
  word, a recomputed fingerprint, a code path, the backlog, a document's issue date. Blank when nothing was compared.
  A document's issue or publication date is not the day it was received: received-on dates come from
  `received.csv`, a covering message or the portal's notice.
- **approved_by, approved_on**: a person's approval of what the section says (a price approval, a decision), with
  the date, copied from where their own words record it. Copying it records what they said; it is not Claude
  approving. Blank otherwise: never from a role, a backlog state, a file name, or Claude's own judgement.

A section you write that has no source is a gap line, never a claim.
