---
name: ba-report
description: Writes the business analyst's two-page report to the sponsor - objectives against their measures, the requirements baseline by priority (agreed, built, accepted, effort share), what changed and who agreed it, gaps, engagement by stakeholder group, models changed, decisions needed and assumptions - every number cited from the analysis skills' facts, monthly or at a phase's end, as a Word document. Use when asked for a business analysis report, BA report, phase-end report or a report to the sponsor. Not for the weekly status (use weekly-update) or one area's own document.
metadata:
  category: Business analysis & reporting
  version: "0.2"
  origin: "New in this library"
---

# Business analysis report

Answers: **Are we building the right thing, for the right reasons, with the right people engaged, and what
must the sponsor decide?**

## When to use

Each month, or at the end of a phase (feasibility, foundations, an increment), the analyst reports to the
sponsor and the client's senior people on the business side of the project: objectives, requirements,
engagement, models and decisions.

Not for: the week's status (`weekly-update`); a timebox's delivery (`timebox-review`); one area's full document
(`business-context`, `requirements-list`, `stakeholder-analysis`, `business-case`, `business-modelling`); a
data analysis (`data-report`).

## Needs

- The period, the kind of report (monthly or a phase's end) and the last report, if there was one.
- The facts files of the analysis skills that the project uses (the reference lists them), dated on or after
  the period's last day; the running log `project/log/`; `project/people.csv`; the risk register if any.
- [references/evidence.md](references/evidence.md), read before step 2; `plain-report` for the checks and the
  Word document.

## Steps

1. **Look first.** Read the last report and each facts file. Change nothing.
2. **Bring the evidence up to date.** A facts file dated before the period's last day: run its own skill's
   script again (as that skill's steps say), or report the section as not updated. Never edit another skill's
   files from here.
3. **Record the other sources** in `analysis/reports/<date>/sources.csv`: models' gaps, risk register rows of
   kind assumption or dependency, decisions, each with its audience.
4. **Propose the judgements on screen**: each objective's status and the three Summary lines. The objective's
   owner or the project manager decides each status.
5. **Draft** `analysis/reports/<date>/ba-report.md` from `assets/ba-report.md`, at the kind's emphasis. Tables
   from the facts; engagement by group only; a decision the sponsor must make goes under Decisions needed with
   options and a recommendation.
6. **Check and build with `plain-report`**: the fact check with `--sources sources.csv` and every facts file
   cited, `--log project/log --people project/people.csv`; the style check against this skill's template; the
   Word document; a look at page 1. Both checks at 0 blockers; two pages at most.
7. **Hand over**: the `.docx`, a covering email of three lines at most naming the decision needed,
   and what was not updated. The analyst or project manager sends it.

## Outputs

| File | Contents |
|---|---|
| `analysis/reports/<date>/sources.csv` | `id,kind,where,dated,audience,says`: sources beyond the facts files |
| `analysis/reports/<date>/ba-report.md` | The draft, with its tags |
| `analysis/reports/<date>/ba-report.docx` | The Word document to send |

## Rules

- The report reports. It never adds a requirement, an objective, a priority or a status of its own.
- Every number comes from a facts file or a recorded source, cited; none is typed from memory.
- No judgement about a named person (stance, influence, interest) in a client copy, in any words.
- Gaps are stated plainly with their effect and a proposal, never softened into "opportunities".
- Two pages at most. Detail belongs in each area's own document, named, never pasted in.
- Never send. The analyst or project manager sends.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- A facts file older than the period that its skill cannot refresh: ask whether to report that section as
  not updated.
- An objective with no owner, or a Must with no objective: put it under Gaps and ask who owns it.
- Musts above about 60% of effort, or a Must with no story within the next timebox: raise it as a decision
  needed, with options, before building.
- Any status Off track, or a status moving two steps: word it with its owner first.

## Next

`plain-report` for changes after the sponsor reads it; `business-case` for a benefits review after delivery;
`publish-to-wiki` when reports are kept in the project's wiki.
