---
name: schema-map
description: Agrees a target schema and data dictionary for any tables (names, types, units, allowed values, required, personal), drafts the mapping from source columns, and once a person confirms applies it into new tables, reporting every unmapped or unexpected column. Use when column names are cryptic or inconsistent, when files from different sources must share one layout, or when a data dictionary must be written or applied. Not for changing values (use clean-values or clean-dates), keys and links (use data-model), or testing data against the dictionary (use data-validate).
metadata:
  category: Structure & model
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A schema-standardization, Team B data-mapping-configs"
---

# Schema map

Answers: **what should each table and column be called and hold, and which source column feeds it?**

Two steps, kept apart: decide (a dictionary and a mapping, confirmed by a person), then apply (a script).

## When to use

- Headers are abbreviations, differ between files, or carry spaces and punctuation.
- Several deliveries or sources must land in one layout.
- A data dictionary is missing, out of date, or must be checked against the data.

Not for: tidying or converting values (`clean-values`, `clean-dates`, `clean-locations`); grain, keys and links
(`data-model`); testing the data against the dictionary (`data-validate`).

## Needs

- Tables as CSV in one folder, normally `data/work/data-intake/` from `data-intake`, with the row key `_row`. Without
  `_row` the script numbers rows itself as `<table>:<n>`.
- Any existing dictionary, codebook or specification, and `data-profile` output if there is one.
- Python with pandas.
- Run from the project folder. `scripts/` and `assets/` are in this skill's folder; every other path is in the project.
- A person who answers one message of questions and sets `"confirmed": true` with their name in `confirmed_by`.

## Steps

1. **Look.** List every table and its headers exactly as written, with row counts. Read column names, counts and
   the distinct values of non-personal columns only.
2. **Draft the dictionary.** Copy `assets/dictionary.template.json` to `config/dictionary.json`. One entry per
   target column: `name`, `type`, `unit`, `allowed`, `required`, `personal`, `description`. Read
   [references/naming-and-types.md](references/naming-and-types.md) for the naming rule, the eight types and what
   each field means. If a dictionary already exists, start from it and compare it with the data both ways:
   described but absent, present but not described. Mark `personal` every column whose source column is on the
   confirmed list in `config/data-profile.json`: later skills read the mark from here, under the new names, and
   the script blocks if one was lost in the rename.
3. **Draft the mapping.** Copy `assets/schema-map.template.json` to `config/schema-map.json`. For each target
   table name its source table, then target column to source column. Every source column gets one of three
   fates: mapped, kept (carried through unchanged, outside the dictionary), or dropped with a reason.
4. **Ask once.** Put every doubt in one numbered message, grouped by table, each with options and one marked
   recommended. The reference lists what must always be asked (ambiguous abbreviations, generic names, one name
   with two meanings, which columns are required, units, the personal flag). Wait for the answers.
5. **Record** each answer in `decisions` in the mapping and as one dated line in `logs/decisions.md`.
6. **Check.** Nothing is written but two reports.
   `python scripts/apply_schema_map.py --in data/work/data-intake --out data/work/schema-map --check`
   Read `outputs/schema-map/column-map.csv`. Clear every blocker. Look at `fit_pct`, the share of filled values
   that already look like the declared type: a low figure means the wrong source column, or values that need
   cleaning. Say which.
7. **Confirm.** Show the person the column map and the dictionary. They set `"confirmed": true` with their name in
   `confirmed_by` in `config/schema-map.json`. A yes given in words is recorded, never inferred:
   `data-project-layout`'s `scripts/record_confirmation.py --config config/schema-map.json --by "<name>" --words
   "<their exact words>"` sets the flag and writes `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
8. **Apply.** Run the same command without `--check`. It stops, writing no table, while any blocker remains.
9. **Report** the counts printed, the issues left open, and which skill takes each.

## Outputs

- `config/dictionary.json`: the target, read by `data-validate`, `clean-values`, `protect-personal-data` and
  `export-dataset`.
- `config/schema-map.json`: the confirmed mapping, with the decisions behind it.
- `data/work/schema-map/<table>.csv`: `_row` first, then the dictionary's columns in the dictionary's order, then
  kept columns. Same rows, same order, same values as the source.
- `outputs/schema-map/column-map.csv`: `table, source_table, source_column, target_column, action, type, personal,
  fit_pct, note`. `action` is `mapped`, `kept`, `dropped`, `absent` or `undecided`.
- `outputs/schema-map/dictionary.csv`: the dictionary as a flat table, for people.
- `logs/changes.csv`: one line per renamed column (`_row` empty, `rule` = `rename`). No cell is changed.
- `logs/issues.csv`: dictionary faults, columns with no source, undecided columns.

## Rules

- Rename, select and order only. Never change a value, a type or a row here.
- Never drop a column silently. A source column with no decision is a blocker, not a default.
- Never guess what an abbreviation means. Ask.
- The dictionary describes what the data should be, not what it happens to be today. Do not widen `allowed` or
  loosen `required` to make messy data fit.
- `personal` is a person's decision. When unsure, propose `true`.
- Never print or store values from personal columns. Configs and reports hold column names and counts only.
- Never set `"confirmed": true` on your own judgement: only the person's edit, or their yes recorded in their words.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The check prints any blocker.
- A mapped column has `fit_pct` below 50.
- More than 10% of a table's source columns would be dropped.
- Two source columns could each feed the same target.
- An existing dictionary and the data disagree on more than 20% of columns: ask which one is right.
- A source that already has a confirmed mapping arrives with even one column added, removed or renamed. Show the
  difference and ask before changing the mapping.

## Next

`data-model` to state grain, keys and links on the mapped tables; then `clean-dates`, `clean-values` and
`clean-locations`; then `data-validate`.
