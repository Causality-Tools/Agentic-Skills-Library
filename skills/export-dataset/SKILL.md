---
name: export-dataset
description: Hands over tables as CSV, Excel or Parquet with types, blanks, zeros, leading-zero identifiers, long numbers and dates intact, proves it by reading every file back and comparing each cell, and ships the data dictionary, a manifest and checksums with them. Use when asked to export, save, convert, share, send or hand over a dataset or table in a file format for other people or tools. Not for changing values (use clean-values or clean-dates) and not for a written report (use data-report).
metadata:
  category: Report & publish
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B export-data, fair-package"
---

# Export dataset

Answers: **Will the person who opens this file get exactly the data we have, and can they prove it?**

## When to use

Tables are ready and someone else needs them as files. This skill changes the format, never the content.

Not for: repairing values, dates or types (use `clean-values`, `clean-dates`, `schema-map`); removing
or masking personal columns (use `protect-personal-data`); a table of counts for the public (use
`disclosure-check` first); a research-archive package to a formal metadata standard.

## Needs

- The tables, as CSV in `data/ready/` or `outputs/`. Never export from `data/raw/` as if it were clean.
- From the person, in one message: the formats (do not add one), who receives the files, and whether
  record-level or personal columns may leave.
- The data dictionary, if there is one (`config/dictionary.json`).
- Python. Excel needs `openpyxl`, Parquet needs `pyarrow`: ask before installing either.

## Steps

`--in` takes one CSV or a folder of them.

1. **Look first.** List every table with its rows and columns, say which will be exported and why
   any is left out. Then run the check, which writes nothing and names each column a spreadsheet
   would change:
   `python scripts/export_dataset.py --in data/ready --out outputs/export-dataset --check`
2. **Draft the config** `config/export-dataset.json`: `formats`, a `types` entry per table and column
   (`text`, `integer`, `decimal`, `date`, `datetime`, `boolean`), the `personal` columns, `made_by`
   (which step produced the tables), `dictionary` (`config/dictionary.json` from `schema-map`, whose descriptions
   and personal flags are then used; or a CSV with `table,column,description`) and `leave_out` (`["_row"]`
   when the files leave the team: the row key links back to the raw data). The script's first lines list
   the optional keys. Rules for types:
   - Identifiers, codes, phone and postal numbers, and anything of more than 15 digits are `text`,
     however numeric they look.
   - Only a column whose every value already fits is typed: whole numbers without leading zeros,
     decimals with a dot, dates as `YYYY-MM-DD`. Anything else stays `text`.
   - A typed number keeps its value, not its spelling: `2.50` is stored as 2.5 in Excel and Parquet.
     Where the trailing zeros mean something, the column is `text`.
   Set `"csv_bom": true` only for a recipient whose spreadsheet needs the byte-order mark to read UTF-8.
   Run the check again with `--config config/export-dataset.json`.
3. **A person confirms** the config and sets `"confirmed": true` with their name in `confirmed_by`; note who in
   `logs/decisions.md`. Without it every column is exported as text in every format, which loses nothing. A yes
   given in words is recorded, never inferred: `data-project-layout`'s `scripts/record_confirmation.py --config
   config/export-dataset.json --by "<name>" --words "<their exact words>"` sets that flag and writes `confirmed_by`,
   `confirmed_on` and `confirmed_words` beside it. `"personal_ok": true` is theirs alone to set, never yours.
4. **Export**: the same command without `--check`. Each format is written, read back and compared with
   the source cell by cell. Read every line it prints.
5. **Act on what it found.** A typed column "kept as text" holds values that do not fit: do not edit
   them here. Send the column to the cleaning skill, or type it `text`. A file that reads back
   `DIFFERENT` is not handed over.
6. **Complete the dictionary.** `data_dictionary.csv` comes out with every column, its type and its
   blanks; fill any empty `description` with the person, in the `dictionary` file.
7. **Write `README.md`** in the package from `assets/README-template.md`, with the columns in
   `spreadsheet_risk` from the manifest. Then export once more, so the dictionary is complete and
   the checksums cover the README.
8. **Reply** with the folder, the summary line, each file's read-back result, columns kept as text
   and why, and any personal columns exported and on whose word.

## Outputs

In `outputs/export-dataset/` (or the folder given):

| File | What it is |
|---|---|
| `<table>.csv` | UTF-8, comma, one header row, blank = empty field, values exactly as in the source |
| `<name>.xlsx` | One sheet per table. Text as text cells (format `@`), blank = empty cell; confirmed types as number and date cells |
| `<table>.parquet` | Blank = null; identifiers as strings; confirmed types as typed columns |
| `data_dictionary.csv` | `table,column,type,rows,blank,personal,description` |
| `manifest.json` | `made_by`, `config`; each input and file with rows and SHA-256; per file `read_back` and `cells_different`; per table the column types, blanks, `kept_as_text`, `spreadsheet_risk`, `trailing_zeros_dropped`, `personal` |
| `checksums.sha256` | One line per file, for `shasum -a 256 -c checksums.sha256` |
| `README.md` | Written in step 7 |

Running twice on the same tables gives byte-identical files.

## Rules

- Never change a value: no rounding, trimming, re-casing, date reformatting or filling. A value that
  looks wrong is exported as it is and mentioned in the reply. The CSV always keeps the exact text.
- A blank stays blank and a zero stays zero. Never write `NA`, `NaN`, `NULL` or `None` as text.
- Same rows, same order, same column names. No added index column.
- Never report a file as exported unless it read back the same.
- Never print names, contact details or identifiers in chat; give counts and column names.
- Never overwrite a file this skill did not write; never write into `data/raw/`.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- Any file reads back different after 1 retry.
- More than 5% of a typed column's values do not fit its type: the type or the cleaning is wrong.
- A table has two columns with the same name, or more than 1,048,575 rows and Excel was asked for.
- A `personal` column is in a table to be exported and nobody has said it may leave.
- The recipient will open the CSV in a spreadsheet and the manifest lists 1 or more columns at risk:
  offer Excel as well, or the import-as-text steps in the README.

## Next

`publish-to-wiki` to link the package from the project's pages; `data-project-layout` to prove the inputs
are still as received.
