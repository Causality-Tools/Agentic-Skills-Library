---
name: weekly-update
description: Writes the week's one-page report to a client - overall status beside last week's, each workstream's owner and the fact behind its status, outcomes and who delivered them, next week, every open client request and where it stands, decisions needed with a recommendation, risks, thanks, milestones - numbers counted from the running log and merged code, as a Word document for the project manager to send. Use when asked for a weekly update, status report, highlight report or progress report. Not for one meeting (use meeting-follow-up) or the analyst's report to the sponsor (use ba-report).
metadata:
  category: Business analysis & reporting
  version: "0.2"
  origin: "New in this library"
---

# Weekly update

Answers: **Where does the project stand this week, what did the team deliver, and what does the client need
to do?**

## When to use

The end of a working week on a project with a client, or whenever someone asks for a status, highlight or
progress report for a period.

Not for: one meeting (`meeting-follow-up`); a timebox's end (`timebox-review`); the business analyst's report
on objectives, requirements and engagement (`ba-report`); an incident (`incident-review`).

## Needs

- The week: `--from` and `--to` dates. Last week's update folder, for each status's "Was".
- The running log `project/log/`, `project/people.csv`, the week's follow-ups in `project/meetings/`.
- Where they exist: `timebox-review` or `requirements-list` facts, the risk register (`governance/risks.csv`),
  and the merged code, saved by Claude as `git log --merges --since <from> --date=short --format="%ad %s"`.
- [references/sections.md](references/sections.md), read before step 4; `scripts/log_status.py`;
  `plain-report` for the checks and the Word document.

## Steps

1. **Look first.** Read last week's draft, this week's follow-ups and the log. Change nothing yet.
2. **Check and count the log.** `python3 <skill>/scripts/log_status.py --log project/log --from <date> --to
   <date> --out project/updates/<to> --people project/people.csv [--code <saved log>]`. Put every blocker
   right with the project manager first. It prints each late action and open ask: each one is in the update.
3. **Record the other sources** in `project/updates/<to>/sources.csv` (`S-` rows, with audience): the risk
   register rows used, a test result, a document. Facts files from other skills are cited as they stand.
4. **Propose each workstream's status** on screen with its fact and last week's status. The project manager
   decides each one; a Red, or a move of two steps, is worded with them.
5. **Draft** `project/updates/<to>/weekly-update.md` from `assets/weekly-update.md`, section by section as the
   reference says. Every line ends with its tag. Every open ask has a row.
6. **Check and build with `plain-report`**: the fact check with `--sources sources.csv facts.csv
   <other facts> --log project/log --people project/people.csv`, the style check against this skill's
   template, the Word document, a look at page 1. Both checks at 0 blockers.
7. **Hand over**: the `.docx`, a covering email of three lines at most naming the one thing that
   needs the reader, and what was not checked. The project manager sends it.

## Outputs

| File | Contents |
|---|---|
| `project/updates/<to>/facts.csv` | `id,kind,where,dated,audience,says`: the week counted from the log, `WK-` ids |
| `project/updates/<to>/sources.csv` | Every other source the draft cites |
| `project/updates/<to>/weekly-update.md` | The draft, with its tags |
| `project/updates/<to>/weekly-update.docx` | The Word document to send |

## Rules

- A status is the project manager's decision, never Claude's. Claude proposes it with its fact.
- Outcomes, not activity: what exists or works now, who delivered it, the number that shows it.
- Never drop an open ask. An ask leaves the update only after it was shown as Done or Declined.
- Bad news first in its section, with the effect, the next step, a date and an owner.
- Nothing internal in a client update: the fact check refuses it.
- The same sections in the same order every week, as the template has them.
- Never send. The project manager sends.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- Any log blocker: put the log right with the project manager before drafting.
- A workstream with no named owner: ask who owns it.
- More than 3 late actions, or an ask open over 14 days: raise them with the project manager before drafting;
  the update says what happens next for each.
- A status would move two steps or turn Red: word it with the project manager first.

## Next

`plain-report` for any change after the project manager reads it; `timebox-review` at a timebox's end;
`ba-report` at the month's end.
