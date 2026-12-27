---
name: business-modelling
description: Models how work is done now and how it should be - the current process in swimlanes, confirmed by the people who do it, pain points numbered; a target traced to requirements or objectives; a context diagram; and the gaps between, each with an owner - as editable draw.io files, counted (steps, hand-offs, pains) for reports. Use when asked to map, model or redesign a business process, draw a swimlane or context diagram, or do a gap analysis. Not for other diagrams (use draw-diagram), software design (use architecture-diagram) or tables and keys (use data-model).
metadata:
  category: Business analysis & reporting
  version: "0.2"
  origin: "New in this library"
---

# Business modelling

Answers: **How does the work happen now, how should it happen, and what has to change between the two?**

## When to use

A team needs to understand a piece of work before changing it, show a client what will be different for their
people, or explain why a change is worth making. The current process comes first; a target is drawn only
once the people who do the work have confirmed the current one.

Not for: a free diagram of anything else (`draw-diagram`); how a software system is built
(`architecture-diagram`); tables, keys and how data fits together (`data-model`); running the workshop that
gathers the process (`facilitated-workshop`, whose record this skill reads).

## Needs

- What describes the work: workshop records, transcripts (`project/meetings/*/transcript.csv`), interview
  findings, written procedures. Read only what is pointed to.
- For a target: the requirements or objectives it must meet (`requirements-list`, `business-context`).
- `project/people.csv` for owners' names; the draw.io desktop app for pictures (`draw-diagram` says how).
- [references/modelling.md](references/modelling.md), read before writing the first step.
- Bundled: `scripts/draw_model.py`, `scripts/check_models.py`, `assets/business-models.md`, and
  `plain-report` to check and build the document.

## Steps

1. **Look first.** Read the material. List each step, who does it, and each pain, with where it was said.
2. **Write the current process** in `analysis/models/<name>/current.csv`: lanes are roles, never people's
   names; a step is a verb and an object in 5 words or fewer; every row has a `source`; a pain is written as the
   people said it, never invented.
3. **Draw and look.** `python3 <skill>/scripts/draw_model.py --kind process --in <folder>/current.csv --out
   <folder>/current.drawio --title "<process> today"`, export the PNG, and look at it. Fix the CSV, not the
   picture, until it reads top to bottom without a crossing that misleads.
4. **Confirm.** The project manager shows the picture to the people who do the work. Their yes goes in
   `model.json`: `"confirmed": true`, their name in `confirmed_by`, `confirmed_on`, their words. Claude never
   sets it.
5. **Write the target** in `target.csv`, each row's `source` the requirement, objective or decision it meets.
   Propose it on screen; it is agreed only by a named business lead, recorded in `analysis/decisions.md`.
6. **List the gaps** in `gaps.csv`: what is true now, what must be true, the change, its kind, an owner, the
   source. When the system's edges matter, write `context.csv` and draw it with `--kind context --system`.
7. **Check.** `python3 <skill>/scripts/check_models.py --in <folder> --people project/people.csv`. It refuses a
   target before the current process is confirmed, and writes the `MOD-` facts.
8. **Write** `<folder>/models.md` from `assets/business-models.md`, citing `MOD-` facts and the sources, and
   hand it to `plain-report`. Reply: steps, hand-offs and pains, now and target, and the gaps.

## Outputs

All in `analysis/models/<name>/`.

| File | Contents |
|---|---|
| `current.csv`, `target.csv` | `id,lane,step,kind,next,pain,source`; kind `start`, `task`, `decision`, `end`; next `S4:Yes;S6:No` |
| `context.csv` | `entity,flow_in,flow_out,source`: what flows into and out of the system from each |
| `gaps.csv` | `id,area,current,target,change,kind,owner,source`; kind `process`, `people`, `data`, `technology`, `policy` |
| `model.json` | Who confirmed the current process, when, and their words |
| `*.drawio` and PNGs | Current, target and context pictures, editable |
| `facts.csv` | `MOD-` facts: steps, lanes, hand-offs, choices, pains, gaps |
| `models.md` and `.docx` | The document for the client |

## Rules

- The current process is what people do, not what a procedure says they should do. Where the two differ,
  show what they do and note the procedure.
- Lanes are roles. A named person never labels a lane, and the document never blames one.
- Never invent a step, a pain or a number. A pain with no source is left out.
- No target before the current process is confirmed by name; no target to the client before the business lead
  agrees it.
- A target that removes or changes a role goes to the project manager before anyone outside the team sees it.
- Pictures stay editable: the `.drawio` file is kept beside every PNG.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- More than 4 lanes or 15 steps: propose splitting the process by stage, so each picture reads on an A4 page.
- Two sources describe the same step differently: show both and ask which is true.
- More than 1 in 3 steps have no source: gather more before drawing.

## Next

`requirements-list` for the changes the target needs; `ba-report` (models section); `facilitated-workshop`
to walk the people who do the work through the target.
