---
name: data-project-layout
description: Sets up and keeps the standard folders of a data project - raw inputs that are never changed, one folder per stage, outputs, confirmed rules, logs and a private folder - together with the row key, the log formats and the run record that every other data skill relies on. Fingerprints the inputs and later proves they are unchanged. Use when starting a data project, when asked where a file should go, to tidy or organise a project, to check that nothing has changed, or to see where a run stopped. Not for bringing files in (use data-intake) or running the stages in order (use data-pipeline).
metadata:
  category: Plan & organise
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A project-organisation, Team B pipeline-harness"
---

# Data project layout

Answers: **where does every file go, and has anything changed that should not have?**

## When to use

- Before the first file of a data project is written, or when joining one that has no clear layout.
- "Where should this go?", "tidy this project", "has the raw data changed?", "where did we stop?"
- Not for copying files in and extracting tables (`data-intake`), or for running stages (`data-pipeline`).

## Needs

- The project folder: the current folder unless told otherwise.
- Python 3.10+, standard library only. With `openpyxl` installed it also counts the rows of workbooks.
- A person decides: whether row-level data may go into Git (default no), and every move of an existing file.

## Steps

1. **Look first.** `python scripts/project_layout.py --out . --check` changes nothing. It lists what is missing, inputs
   not yet recorded, inputs, recorded stage outputs and promoted tables that changed, and top-level items outside
   the layout.
2. **Create what is missing.** The same command without `--check`. It makes the folders, the empty logs with their
   headers, a `.gitignore`, and records a fingerprint (SHA-256, size, rows) of each file in `data/raw/`.
   It never moves, changes or deletes a file that is already there, and never re-records a recorded input.
3. **Tidy, if files sit elsewhere.** List each stray file with the folder you propose, in one message, and wait.
   Then move with `git mv` where the file is tracked, fix the paths in any code that read it, and write each move
   as a line in `logs/decisions.md`. Raw data found elsewhere moves into `data/raw/` once, byte for byte, and is
   fingerprinted by running step 2 again. Never delete: a file with no clear home is listed and left.
4. **Hold every skill to the layout.** When another skill names a different path, this layout wins: keep that
   skill's method and file names, change only the folder, and say so in its report.
5. **Check again** before any result is shared and whenever work resumes: `--check`. Exit 1 means an input, a
   recorded stage output or a table promoted to `data/ready/` changed or is gone.
6. **To resume**, read `logs/run.json`: the first stage that is not `done`, `approved` or `skipped` is next.

## Outputs

```
data/raw/            inputs exactly as received; never changed
data/work/<skill>/   each stage's tables, as new files (CSV, UTF-8, ISO dates), in a folder named after the skill
data/ready/          tables data-validate judged ready and a person accepted; copied in by data-pipeline or on request
outputs/<skill>/     tables, figures and reports for people, check reports included
config/<skill>.json  rules a person confirmed, one file per skill ("confirmed": true is a person's decision)
logs/                inputs.json, run.json, changes.csv, issues.csv, decisions.md
private/             keys and lookups; owner-only, never committed, never published
scripts/             code written for this project; no data and no results
.gitignore           private/ and data/ (a person removes the data/ line once the data is cleared for the repository)
```

- **Row key.** Every table carries `_row` = `<table>:<source row number>`, for example `orders:17`. The number is the
  row a person sees on opening the source: the header counts, so data under a header on row 1 starts at 2. Logs name
  rows by `_row`, never by the data's own identifiers. A table that is no longer one row per source row (a
  summary) drops `_row` and states its source table and row count.
- **`logs/changes.csv`**: `when,skill,table,_row,column,old,new,rule`.
- **`logs/issues.csv`**: `when,skill,table,_row,column,issue,severity,suggestion,status`.
- **`logs/decisions.md`**: `- YYYY-MM-DD | decision or caveat | what | decided by whom`.
- **`logs/inputs.json`** and **`logs/run.json`**: the fingerprints and the run record.
- **A yes given in words** to a config is recorded, never inferred: `python scripts/record_confirmation.py
  --config config/<skill>.json --by "<name>" --words "<their exact words>"` sets `"confirmed": true` and writes
  `confirmed_by`, `confirmed_on` and `confirmed_words` beside it. It refuses an empty name or empty words.

Exact formats, allowed values and worked examples: read [references/formats.md](references/formats.md) before
writing to any log or reading one in code.

## Rules

- Nothing is ever written, renamed or deleted in `data/raw/` except a new delivery arriving once.
- A stage writes new files in its own folder. It never edits an earlier stage's files.
- No data and no results at the top of the project or in `scripts/`; no code in `data/` or `outputs/`.
- Keys, lookups and anything that links a pseudonym to a person live only in `private/`.
- Logs hold counts, column names and row keys. For a personal column, `old` and `new` are written `[changed]`.
- A fingerprint that no longer matches is reported, never quietly re-recorded.
- File names: lower case, hyphens or underscores, ISO dates (`2026-03-31`), no spaces.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- Any input in `logs/inputs.json` changed or is gone (the script exits 1): stop all work on the data and ask which
  version is right. Results made from a changed input are not trusted until it is settled.
- A recorded stage output changed after it was approved: its approval no longer holds; ask for a new review.
- More than 5 files, or any file over 100 MB, would move in a tidy-up: show the list and wait.
- The project sits in a folder that syncs to a cloud service and the data is personal or confidential.
- Two files could both be "the" raw input (for example an original and a hand-edited copy).

## Next

`data-intake` to receive files and give every row its key; `analysis-brief` if the questions are not yet agreed.
