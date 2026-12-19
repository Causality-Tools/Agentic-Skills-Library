# Clock points, time zones and sources

Read before building `timeline.csv`. The project's own definitions win where it has written any; say which were used.

## The five clock points

Each is marked on exactly one timeline row, in the `milestone` column. Each is placed from a record (a log, an
alert, a change record), not from a chat message about it, unless chat is the only record and the review says so.

| Milestone | The row that marks it |
|---|---|
| `impact-start` | The first record showing someone affected, under the person's impact definition (the first failed request, the first wrong value written). Not the change that caused it: that is its own row. |
| `detected` | The first moment the team could know: an alert firing, a report arriving, a person noticing in a record. Whichever came first. A customer report passed on in chat is allowed: the chat line is then the record (`kind` `chat`, `ref` `<chat file>#L<n>`), and the review says detection was by report. |
| `acknowledged` | The first response by a person, from the system that records it (the paging tool's acknowledgement, a ticket taken). Not a later message saying when it happened. |
| `mitigated` | The last record showing someone affected, under the same definition. Not the fix (the rollback, the switch-off, the workaround): that is its own row, usually just before. |
| `resolved` | When the incident was declared over by whoever may declare it. |

The review reports these differences in minutes, to one decimal (11.8, not 12), from the UTC times, as the
check prints them:

- **time to detect** = detected - impact-start
- **time to acknowledge** = acknowledged - detected
- **time to mitigate** = mitigated - impact-start (this is the impact's duration)
- **time to resolve** = resolved - impact-start

An alert's own "resolved" time in the paging tool is when the alert cleared, not when the incident was declared
over; it is a row of its own, not the `resolved` milestone.

A milestone that cannot be placed is left unmarked and the review says "not placed" and why. Never place one by
splitting the difference between two sources.

## Time zones

- Write every time in `timeline.csv` three ways: `as_written` (copied exactly, with any date), `utc_offset` (the
  source's offset at that moment, `+01:00`, `-05:00`, `+05:30`), and `when_utc` (ISO with `Z`). The script checks
  that the clock in `as_written` equals `when_utc` shifted by `utc_offset`.
- An offset written in the line wins. A line with no offset takes the zone the source's own note or the person
  gives. Half-hour and quarter-hour offsets exist: do the arithmetic, do not round.
- A daylight-saving change inside the window changes the offset part way through. Check the dates.
- Chat exports often show times in the reader's zone, not the sender's. Ask which.
- Epoch numbers are UTC; say whether they are seconds or milliseconds.
- The date counts as much as the clock: a line written `15/03/2027` or `2027-03-15T...` on the 14th is wrong by a
  day, and the check catches it. `dd/mm/yyyy` and `mm/dd/yyyy` look alike: take the order from the source.

## Refs

`<file>#L<n>` for a text file, lines counted from 1. `<file>#row <n>` for a table, rows counted as a spreadsheet
shows them: the header is row 1 and the first data row is row 2.

## Clocks that disagree

- The same event in 2 sources (an alert in the paging history and its bot message in chat) is one row; the other
  source goes in `what` as "also in <file>#<line>".
- A gap of a few seconds between sources is normal. More than 2 minutes for the same event is a question for the
  person: one clock may be wrong, or one source may record a later step.
- A person's statement of a time ("I acked at 09:20", "it was down 10 minutes") is a claim. Put the record in the
  timeline; put the claim, its source and the difference in the review's "Where sources disagree".

## Counting impact

- Use the definition the person gave, written at the top of the impact section: what makes an item affected,
  which items, which window.
- Count distinct items (accounts, orders, devices), not lines: one item may fail many times.
- Give the window as impact-start to mitigated, in UTC, and the count of failed events in it.
- A log extract that starts after impact-start or ends before mitigated undercounts: say so and ask for more.
- Counts only. The query is kept beside the review so anyone can run it again.

## Contributing causes

Ask at each point where it went wrong: what let this happen, and what made it bigger or slower to see? Typical
answers are a missing check, a default that was unsafe, an alert threshold set too wide, a stage that could be
skipped, a retry that multiplied load, a dashboard nobody had, a runbook that was missing or wrong. Each cause
cites the timeline rows that show it. Each action names the cause it addresses.
