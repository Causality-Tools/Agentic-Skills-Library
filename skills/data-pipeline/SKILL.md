---
name: data-pipeline
description: Runs the data skills in the right order on a dataset, from intake and profiling through structure, cleaning, privacy and validation to analysis-ready tables, stopping at gates that only a person can approve. Records every stage so that a run can stop and resume, skips a stage only with a recorded reason, and ends with a readiness summary. Use when asked to clean, prepare or process a whole dataset end to end, to run or resume the pipeline, or to say what stage a project is at. Not for a single step such as fixing dates or finding duplicates (use that skill directly).
metadata:
  category: Plan & organise
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A linelist-cleaning-pipeline, Team B data-management-pipeline, full-pipeline and pipeline-harness"
---

# Data pipeline

Answers: **which skill runs next on this dataset, and is the data ready to use?**

## When to use

- A dataset must go from files as received to tables that are safe to analyse, and on to results.
- A run stopped and must resume, or someone asks what has been done and what is left.
- Not for one step on its own: use that skill. This skill holds no cleaning or analysis method.

## Needs

- The input files, and ideally a signed brief from `analysis-brief`: the questions decide which stages matter.
- The stage skills installed. A missing one is reported, never improvised.
- Python 3.10+, standard library.
- A person to confirm the plan (`config/data-pipeline.json`) and to approve every gate.

## Steps

1. **Look for an earlier run.** `python scripts/run_state.py --out . --check` prints every planned stage, its
   state and what comes next, or that there is no plan yet. If a run exists, show it and ask whether to continue
   or start again. To start again the person moves the old folders away; never delete them.
2. **Agree the plan in one message.** Draft `config/data-pipeline.json` with `"confirmed": false`: the stages in
   the order below, `"gate": true` where marked, and `"skip": "<reason>"` for each stage left out. Read
   [references/stages.md](references/stages.md) for every skill's place, its skip rule and the two paces. Ask
   the pace: **gate by gate** (default) or **one sitting**. A person sets `"confirmed": true`; a yes in words
   is recorded with their words by `data-project-layout`'s `scripts/record_confirmation.py`, never inferred.
3. **Run each stage in order.**
   1. Say in one line which stage starts. Read that skill's `SKILL.md` now and follow it as written, with its
      own check-only pass, questions and stop rules. Do not do its work any other way.
   2. Give it the folder of the last finished stage that wrote tables (`data/work/<that skill>/`), never the raw
      files (except `data-intake`). Its own tables go to `data/work/<its name>/`, its reports to `outputs/<its name>/`.
   3. Check what it handed back: new files only, in its own folder; every `_row` that went in comes out or is in
      its side file of removed rows; rows in minus rows removed equals rows out.
   4. Record it: `python scripts/run_state.py --out . --stage <skill> --status done --in <folder it wrote>`.
   5. **At a gate, stop and ask.** Say what to review: the files, the counts, the open questions. Ask for a yes
      or a no. When the person approves in words, record what they said: `python scripts/run_state.py --out .
      --approve <skill> --by "<their name>" --words "<their reply, word for word>"`. Never reword it. A reply
      that is unclear, conditional or about something else is not an approval: ask again. Silence never is.
      Read [references/run-record.md](references/run-record.md) first.
   6. If a stage fails or stops, record `--status failed --note "<why>"` and stop. No later stage runs on
      half-finished data. After 3 failed attempts at one stage, report and wait.
4. **After the profile gate, revise the plan** if the findings call for it: add or skip stages, with reasons, and
   have the plan confirmed again.
5. **Promote.** `data-validate` is read-only, so the copy is made here: `python scripts/run_state.py --out .
   --promote <the folder it judged>` copies the tables to `data/ready/` and fingerprints them. It refuses unless
   the verdict is ready, the gate approved and each table the one judged. Nothing else goes there.
6. **Close.** `run_state.py --check` must exit 0: inputs and `data/ready/` unchanged, no stage out of date or
   failed. Write `outputs/data-pipeline/summary.md` from [assets/summary-template.md](assets/summary-template.md),
   every number from the logs and stage outputs, not from memory.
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
- `logs/run.json`: `plan`, `stages` (each `skill, status, outputs, note, when`; an approval adds `approved_by,
  approved_on, approved_words, approved_how`) and `ready` (fingerprints of `data/ready/`). `status` is `done`,
  `awaiting approval`, `approved`, `skipped` or `failed`.
- `data/ready/<table>.csv`: the validated tables, copied at step 5.
- `outputs/data-pipeline/summary.md`: the readiness summary.

## Rules

- A gate is a person's decision. Record only an approval the person gave, in their words and under their name;
  never infer one. Never edit `logs/run.json` by hand or weaken a stage's rules or a check to get past a gate.
- Never skip silently. A skipped stage has a reason, and its findings stay open in the summary.
- Never skip `data-intake` or `data-validate`; never skip `protect-personal-data` when a personal column exists
  and anything will be shared; never skip `disclosure-check` before figures about people are published.
- Each stage writes new files. The raw inputs and earlier stages' files are never changed.
- No personal values in chat, the run record or the summary: counts, column names and `_row` keys only.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- `run_state.py --check` exits 1: an input changed, a recorded output or a table in `data/ready/` changed (an
  approval no longer holds), a stage failed, or an earlier stage's files changed after a later one was recorded.
- Rows in minus rows removed differs from rows out by even 1 row at any stage.
- A stage's own stop rule fires. Pass it on in its words; do not answer it for the person.
- A stage skill is not installed, or the plan needs a stage the confirmed config does not list.
- At the end, any `blocker` in `logs/issues.csv` is still `open`: the data is not ready, whatever else passed.

## Next

`result-review` before a result is used; `data-report`, `build-dashboard` or `export-dataset` to hand over.
