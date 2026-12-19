# Records, consent, withdrawal and approval

Read when filling `participants.csv`, when material is handed over after the round has run, when a participant
withdraws, and before recording any approval.

## A round that has already run

The usual case: transcripts and notes are handed over and nobody wrote a plan first.

- `plan.md` is written as a record, its status line `as run; not yet approved`. Each part comes from the material
  (the request, the consent log, the transcripts); a part the material does not give is written `not given`,
  never guessed. Typical gaps: the consent wording, how participants were found, who was left out and why.
- `guide.md` lists the questions actually asked, by topic, with the interviews each was asked in. A question
  the script flags keeps its wording and is marked `[led]` (leading, hypothetical, price) or `[closed]`
  (yes or no). The script does not flag a line already marked.
- Gaps in the plan go in the reply as questions for the person, one message.

## Is the consent enough?

| The material gives, for a participant | Then |
|---|---|
| A row with `recorded` and quote use, and the wording agreed (in the plan or on the form) | Enough |
| A row with `recorded` and quote use, but no wording | Enough to use their words that far. Mark the wording `not given` in `plan.md` and ask for it |
| A row with no quote use | Treat quote use as `none` and ask |
| No row, or "consent not taken" | The consent-missing stop: none of their words are used until the person answers |

A partial or unclear answer ("happy for notes", "only inside the team") is the narrower choice. Recording with
`recorded` = `no` means no transcript exists: only words the interviewer marked verbatim are quotable.

## The group

`group` is the plan's group for that participant. When the consent log and plan have none, take it from what
the participant said about their role, in general words (`team lead`, `buyer`, `new user`), the same words for
everyone who said the same, and list the grouping in the reply for the person to confirm. Never a group that
identifies one person (a rare job title at a named site).

## Withdrawal

- A withdrawal is final however it is worded ("I'd rather you didn't use anything after all").
- When it arrives in a message and the consent log's `withdrawn_on` is blank, set `withdrawn_on` to the message's
  date and record in `decisions.md`: `<date>: P04 withdrew, by message dated <date>; notes and quotes removed,
  findings recounted out of <n>.` Use the id, never the name, and do not copy the message.
- Claude takes out the participant's notes, quotes and citations in `research/<study>/`. The recording, the
  transcript, the `people.csv` row and the consent form belong to whoever holds them. Ask for their deletion and
  record it: `<date>: P04 deletion asked of <role> on <date>.` The script then reports the transcript still kept
  as a note, not a major. Delete them yourself only on that person's yes.

## Quotes for a second audience

Findings may be internal while someone wants quotes for public use (a page, a deck). Candidates are rows of
`quotes.csv` with `audience` = `public`. Each comes from a participant whose `quote_use` is `public`, is not an
answer marked `[led]` or `[closed]`, and has no detail beside it that identifies the speaker. The script blocks a
`public` row from anyone else. Whoever approves public claims chooses among them; list them in the reply.

## Approvals

- A yes is recorded only from a person's own words: in `decisions.md`, one dated line with their name, the day
  and their words: `2027-02-03: findings approved by <name>: "<their words>".`
- Given only a role ("the product lead approves"), ask for the name before recording anything.
- Then the status line of the document approved (`plan.md`, `guide.md`, `findings.md`) becomes
  `Status: approved by <name> on <YYYY-MM-DD>.` Until then it says `not yet approved`.
- Never a stand-in, placeholder or test name. The script blocks an approver that reads `STAND-IN` or `TEST`, an
  `approved` status with no name and date, and reports one with no matching line in `decisions.md`.
