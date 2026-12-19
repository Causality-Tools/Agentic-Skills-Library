---
name: data-pipeline
description: Runs the data skills in the right order on a dataset, from intake and profiling through structure, cleaning, privacy and validation to analysis-ready tables, stopping at gates that only a person can approve. Records every stage so that a run can stop and resume, skips a stage only with a recorded reason, and ends with a readiness summary. Use when asked to clean, prepare or process a whole dataset end to end, to run or resume the pipeline, or to say what stage a project is at. Not for a single step such as fixing dates or finding duplicates (use that skill directly).
metadata:
  category: Plan & organise
  version: "0.1"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A linelist-cleaning-pipeline, Team B data-management-pipeline, full-pipeline and pipeline-harness"
---

# Data pipeline

Answers: **which skill runs next on this dataset, and is the data ready to use?**

## When to use

- A dataset must go from files as received to tables that are safe to analyse, and on to results.
- A run stopped and must resume, or someone asks what has been done and what is left.
- Not for one step on its own: use that skill directly. This skill holds no cleaning or analysis method.

## Needs

- The input files, and ideally a signed brief from `analysis-brief`: the questions decide which stages matter.
- The stage skills installed. A missing one is reported, never improvised.
- Python 3.10+, standard library, for the run record.
- A person to confirm the plan (`config/data-pipeline.json`) and to approve every gate.

## Steps

1. **Look for an earlier run.** `python scripts/run_state.py --out . --check` prints every planned stage, its
   state and what comes next, or says there is no plan yet. If a run exists, show it and ask whether to continue
   or start again. To start again the person moves the old folders away; never delete them.
2. **Agree the plan in one message.** Draft `config/data-pipeline.json` with `"confirmed": false`: the stages in
   the order below, `"gate": true` where marked, and `"skip": "<reason>"` for each stage left out. Read
   [references/stages.md](references/stages.md) for every skill's place and its skip rule. Ask the pace:
   **gate by gate** (default), or **one sitting**, where you run every check-only pass and draft every config
   first, and the person reviews them together before anything is changed. A person sets `"confirmed": true`.
3. **Run each stage in order.**
   1. Say in one line which stage starts. Read that skill's `SKILL.md` now and follow it as written, with its
      own check-only pass, questions and stop rules. Do not do its work any other way.
   2. Give it the folder of the last finished stage that wrote tables (`data/work/<that skill>/`), never the raw
      files (except `data-intake`). Its own tables go to `data/work/<its name>/`, its reports to `outputs/<its name>/`.
   3. Check what it handed back: new files only, in its own folder; every `_row` that went in comes out or is in
      its side file of removed rows; rows in minus rows removed equals rows out.
   4. Record it: `python scripts/run_state.py --out . --stage <skill> --status done --in <folder it wrote>`.
   5. **At a gate, stop.** Say what to review: the files, the counts, the open questions. The person approves in
      their own terminal with `python scripts/run_state.py --out . --approve <skill> --by "<name>"`. Never run
      that command and never type its confirmation.
   6. If a stage fails or stops, record `--status failed --note "<why>"` and stop. No later stage runs on
      half-finished data. After 3 failed attempts at one stage, report and wait.
4. **After the profile gate, revise the plan** if the findings call for it: add or skip stages, with reasons, and
   have the plan confirmed again.
5. **Promote.** `data-validate` is read-only, so the copy is made here: when it says ready and its gate is
   approved, copy the tables it judged (the folder it was given) to `data/ready/`. Not before, and nothing else.
6. **Close.** `run_state.py --check` must exit 0: inputs unchanged, no stage out of date, nothing failed. Write
   `outputs/data-pipeline/summary.md` from [assets/summary-template.md](assets/summary-template.md), taking every
   number from the logs and stage outputs, not from memory.
7. **Go on to the analysis stages** the brief asks for, recording and gating them the same way.

## The order, and why

| Step | Skills, in order | Gate |
|---|---|---|
| Plan | `analysis-brief`, `data-project-layout` | the brief's own sign-off line |
| Receive | `data-intake` | its own confirmed plan |
| Understand | `data-profile` | yes: findings read, stages agreed |
| Structure | `schema-map`, `data-model` | yes: names, types and keys confirmed |
| Clean | `clean-dates`, `clean-values`, `clean-locations`, `find-duplicates` | yes: changes and removals reviewed |
| Protect | `protect-personal-data` | yes |
| Validate | `data-validate` | yes: ready or not ready |
| Analyse | `summarise-data`, `time-series`, `reporting-lag`, `durations`, `outcome-rates`, `spatial-summary`, `estimate-effect`, `forecast`, then `quantify-uncertainty` | |
| Review | `result-review` | yes: before a result informs a decision |
| Publish | `disclosure-check`, then `data-report`, `build-dashboard`, `export-dataset`, `publish-to-wiki` | yes: before anything leaves the team |

- Names and types come before cleaning, so that rules name the right columns.
- Dates, values and places are cleaned before duplicates are sought: copies often differ only in spelling or format.
- Personal data is protected after duplicates are settled, so that one person gets one pseudonym, and before any
  table is shared.
- Validation comes after the last change. `disclosure-check` comes before any figure about people is published.

## Outputs

- `config/data-pipeline.json`: `confirmed`, `pace`, `stages` (each `skill`, optional `gate`, optional `skip`).
- `logs/run.json`: `plan` and `stages` (each `skill, status, outputs, note, when`, and for a gate `approved_by,
  approved_on`). `status` is `done`, `awaiting approval`, `approved`, `skipped` or `failed`.
- `data/ready/<table>.csv`: the validated tables, copied at step 5.
- `outputs/data-pipeline/summary.md`: the readiness summary.

## Rules

- A gate is a person's decision. Never approve, never edit `logs/run.json` by hand, never weaken a stage's rules
  or a check to get past one.
- Never skip silently. A skipped stage has a reason, and its findings stay open in the summary.
- Never skip `data-intake` or `data-validate`; never skip `protect-personal-data` when a personal column exists
  and anything will be shared; never skip `disclosure-check` before figures about people are published.
- Each stage writes new files. The raw inputs and earlier stages' files are never changed.
- No personal values in chat, the run record or the summary: counts, column names and `_row` keys only.

## Stop and ask

- `run_state.py --check` exits 1: an input changed, a recorded output changed (an approval no longer holds), a
  stage failed, or a stage is older than one before it.
- Rows in minus rows removed differs from rows out by even 1 row at any stage.
- A stage's own stop rule fires. Pass it on in its words; do not answer it for the person.
- A stage skill is not installed, or the plan needs a stage the confirmed config does not list.
- At the end, any `blocker` in `logs/issues.csv` is still `open`: the data is not ready, whatever else passed.

## Next

`result-review` before a result is used; `data-report`, `build-dashboard` or `export-dataset` to hand over.
