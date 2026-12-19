# Every skill's place in a run

Read this when drafting or revising the plan. Each line says when a skill runs, what it needs from earlier
stages, and when it may be skipped. A skip is always written into the plan with its reason.

"Findings" means rows of `outputs/data-profile/findings.csv` whose `route_to` names the skill.

## Plan and receive

| Skill | Runs | Skip when | Gate |
|---|---|---|---|
| `analysis-brief` | First, when the request has a question to answer | The task is only to prepare data, with no question yet. Say so in the plan | the brief's sign-off line |
| `data-project-layout` | Before any file is written; again at the end to prove the inputs unchanged | Never: `data-intake` creates the same folders if it has not run | no |
| `data-intake` | On every delivery of files | Never | its own confirmed plan |
| `data-profile` | After intake; again after the cleaning stages to show what remains | Never on a first run | yes |

## Structure

| Skill | Runs | Skip when | Gate |
|---|---|---|---|
| `schema-map` | When a dictionary or target layout exists or is wanted, or the profile has findings on names and types | Column names and types are already the agreed ones and there is one source | yes, with `data-model` |
| `data-model` | With more than one table, or when no single column identifies a row | One table with a clean key and no links to check | yes |

Later stages use the names `schema-map` writes. If it is skipped they use the source names, and the plan says so.

## Clean

Order matters. Each stage reads the folder of the one before, `data/work/<skill>/`, and writes its own. A stage
folder holds every table: a stage copies through, unchanged, the tables it has no rules for. Check reports go
to `outputs/<skill>/`, never beside the tables.

| Skill | Runs | Skip when | Needs first |
|---|---|---|---|
| `clean-dates` | Any date column has findings: mixed formats, day counts, unreadable or impossible dates | No date columns, or all are already `YYYY-MM-DD` with no findings | `schema-map` if it runs |
| `clean-values` | Findings on spacing, placeholders, label variants, units in numbers, identifier formats | No findings routed to it | `schema-map` if it runs |
| `clean-locations` | Place names or coordinates are used by the questions, or have findings | No place columns, or the brief needs no place analysis | `clean-values` for place labels |
| `find-duplicates` | Identical rows, repeated identifiers, or records that may be entered twice | The profile shows a clean key and no identical rows, and the source cannot hold repeats | dates, values and places cleaned |

One gate after `find-duplicates` covers the four: the person reads `logs/changes.csv` by rule and count, the side
files of removed rows, and the open rows of `logs/issues.csv`.

If `clean-values` is asked to fill missing values from other rows of the same entity, that part runs after
`find-duplicates`, so that copies do not vote twice.

The personal columns agreed at the profile gate reach the cleaning stages through `config/dictionary.json`:
`schema-map` blocks until each is marked personal there under its new name, and every cleaning skill adds the
dictionary's personal columns to its own `personal` list. Mark there too any column `protect-personal-data`
will drop or make coarser. If `schema-map` is skipped, list them under `personal` in each cleaning config. A
value logged before that fails the leak scan on `logs/`, and the cleaning stage must then run again.

After `find-duplicates`, test the model again without recording a stage (`check_model.py --in
data/work/find-duplicates --out outputs/data-model/after`): its open lines in `logs/issues.csv` then describe
the cleaned tables.

## Protect and validate

| Skill | Runs | Skip when | Gate |
|---|---|---|---|
| `protect-personal-data` | A personal column or free text about people exists and a table, extract or row-level result will leave the people cleared to see it | No personal columns were confirmed, or nothing row-level is shared. Record who confirmed that | yes |
| `data-validate` | After the last stage that changes data | Never | yes: its verdict is accepted by a person |

`protect-personal-data` runs after `find-duplicates`: a pseudonym is made from the exact value, so two spellings
of one person would get two pseudonyms. Keep what the analysis stages need: a date made coarser can no longer
be checked or measured in days.

`data-validate` runs on the protected tables; its config records, as skips with reasons, the columns protection
dropped, and under `coarsened` each date it made coarser, which is then checked to the month or year (limits,
order between periods). What only whole days can show is checked by `clean-dates` before protection, or by a
`--check` validation of the tables before protection. It is read-only. When it says ready and its gate is
approved, `data-pipeline` copies the tables it judged to `data/ready/` and fingerprints them
(`run_state.py --promote`).

## Analyse

Run only what the brief's questions need, on `data/ready/`. Where a column has a `__clean` twin, give the
analysis the `__clean` one. No gate between them; `result-review` gates them all.

| Skill | The brief asks for | Needs first |
|---|---|---|
| `summarise-data` | Counts, rates, shares or ratios by group | |
| `time-series` | A measure over time, growth, a trend | |
| `reporting-lag` | Recent counts, when records arrive late | It reads the records itself; `time-series` then takes its last complete date |
| `durations` | Time between two dated events | |
| `outcome-rates` | The share ending in an outcome while many items are still open | It measures the time to the outcome itself; `durations` describes that time in full |
| `spatial-summary` | Figures by area or on a map | `clean-locations` |
| `estimate-effect` | Whether a change made a difference | `time-series` or `summarise-data` |
| `forecast` | A projection | `time-series`; `reporting-lag` if recent periods are incomplete |
| `quantify-uncertainty` | Any estimate that will be quoted | the estimate |
| `method-check` | Before a new or complex method is trusted on the real data | `synthetic-data` for a known answer |

## Review and publish

| Skill | Runs | Skip when | Gate |
|---|---|---|---|
| `result-review` | Before a result informs a decision or leaves the team | The run ends at ready data, with no results yet | yes |
| `disclosure-check` | Before any count, rate or table about people is published | No output describes people, or nothing leaves the team | yes |
| `data-report` | A written report is wanted | | |
| `build-dashboard` | An interactive page is wanted | | |
| `export-dataset` | Tables are handed over as files | | |
| `publish-to-wiki` | The report goes on the project's wiki | | the person publishes |

## Not stages of a run

- `synthetic-data`: makes invented data for demos, tests and `method-check`. Never a substitute for a stage.
- `skill-author`, `skill-review`: for the skills themselves.

## The plan file

```json
{
 "confirmed": false,
 "pace": "gate by gate",
 "stages": [
  {"skill": "analysis-brief"},
  {"skill": "data-intake"},
  {"skill": "data-profile", "gate": true},
  {"skill": "schema-map"},
  {"skill": "data-model", "gate": true},
  {"skill": "clean-dates"},
  {"skill": "clean-values"},
  {"skill": "clean-locations", "skip": "the brief needs no place analysis"},
  {"skill": "find-duplicates", "gate": true},
  {"skill": "protect-personal-data", "gate": true},
  {"skill": "data-validate", "gate": true}
 ]
}
```

- A stage is recorded once per plan. To profile again after cleaning, run `data-profile` into a second folder
  inside its own (`outputs/data-profile/after/`) and compare; do not record it as a stage.
- The helper refuses to record a stage while an earlier one is pending, failed or awaiting approval.
- Redoing an earlier stage makes the later stages out of date only if its files changed: see
  [run-record.md](run-record.md).
- Changing the plan after it was confirmed needs the person to confirm it again.

## What a person looks at, gate by gate

| Gate after | Show |
|---|---|
| `analysis-brief` | Nothing more: its sign-off line is the gate. Record it done only once that line is filled |
| `data-profile` | The ranked findings, the personal columns, the gaps labelled expected or not, the proposed stages and skips |
| `data-model` | The column mapping, each table's grain and key, links that do not match |
| `find-duplicates` | Changes by rule with counts, 10 changed rows by `_row` for each rule, every removed row's side file, open issues |
| `protect-personal-data` | Each column's treatment, where the key is kept, the leak scan result |
| `data-validate` | The verdict, every failed rule with its count, open blockers |
| `result-review` | The reviewer's verdict, the headline number redone by a second route, the caveats |
| `disclosure-check` | The cells hidden or rounded, and the rule applied |

## The two paces

- **Gate by gate.** Each stage runs its check-only pass, asks its questions, is confirmed, applies, and is
  reviewed before the next begins. Slower; best when the data is unfamiliar.
- **One sitting.** After the profile gate, run the check-only pass of every stage in the plan on the current
  tables and draft every config. The person reviews all of them together and confirms each. Then the stages apply
  in order. A later stage's check was made on tables an earlier stage has since changed, so run each check again
  before applying: if it would now change more than 5% more or fewer rows than the person saw, stop and show them.
  Gates still need the person.
