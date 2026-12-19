# The shared formats

Every data skill reads and writes these. Read this page before writing to a log, or reading one in code.

## Tables

- CSV, UTF-8 without a byte order mark, comma-separated, one header row, line ends `\n`.
- Dates as `YYYY-MM-DD`, date-times as `YYYY-MM-DDTHH:MM:SS`. A missing value is an empty cell.
- Read a table with every column as text (`pd.read_csv(path, dtype=str, keep_default_na=False)`). Otherwise
  `N/A` becomes missing, `0011998` loses its zeros and `16242.0` gains a decimal before anyone has looked.
- **Table name**: lower case, digits and underscores, taken from the file name (`orders.csv` gives `orders`). A
  workbook with several sheets gives `<file>_<sheet>` for each. Two tables never share a name.
- **`_row`** is the first column: `<table>:<source row number>`.
  - The number is the row a person sees when they open the source file. The header counts. Under a header on
    row 1 the first data row is `orders:2`; under a title row and a header on row 2 it is `orders:3`.
  - In a delimited text file the number counts records, so a cell with a line break inside it is still one row.
  - It never changes. A cleaned table keeps the `_row` of every row it kept. When duplicates are merged the
    surviving row keeps its own `_row` and the side file lists the rows folded into it.
  - A table that is no longer one row per source row (a summary, a pivot) has no `_row`. Its report names the
    source table and the number of rows that went in.
  - A table that never went through `data-intake` is numbered the same way (first data row 2) when first read.
- **Cleaned values** sit beside the original: `<column>__clean` next to the untouched `<column>`.
- **Stage folders.** A stage writes its tables to `data/work/<skill>/`, the folder named after the skill that
  wrote them (`data/work/clean-dates/`), and what it makes for people, check reports included, to
  `outputs/<skill>/`. Nothing but tables sits at the top of a stage folder: side files go in a subfolder
  (`_removed/`). A stage that treats only some tables copies the others through unchanged, so the next stage
  finds every table in one folder. To find the tables to read: the path the person gives; otherwise the outputs
  of the last finished stage in `logs/run.json`; otherwise `data/work/data-intake/`.
- **`data/ready/`** holds only tables that `data-validate` judged ready and a person accepted. `data-validate`
  is read-only: the copy is made by `data-pipeline` at that gate, or by Claude when the person asks.

## logs/changes.csv

One row per changed cell or removed row, appended, never edited. One header line, line ends `\n`. A skill that
runs again replaces its own rows for that table and leaves every other skill's lines exactly as they were.

`when,skill,table,_row,column,old,new,rule`

| Field | Holds |
|---|---|
| `when` | UTC time, written `2026-03-31T14:05:00Z` |
| `skill` | the skill that made the change |
| `table`, `_row`, `column` | where. A removed row has `column` = `(row)`; a renamed or dropped column has `_row` empty or `*` |
| `old`, `new` | the values. For a personal column both are written `[changed]`. For a removed row `new` names the row kept |
| `rule` | the name of the confirmed rule in `config/<skill>.json` that allowed it |

A removed row also goes, whole, to a side file in the stage folder, so that it can be put back.

## logs/issues.csv

What could not be settled. One row per row and column affected, or one row per column with `_row` empty and the
count in `issue` when the same thing affects many rows.

`when,skill,table,_row,column,issue,severity,suggestion,status`

- `severity`: `blocker` (the table cannot be used until this is settled), `major` (a result could be wrong),
  `minor` (worth knowing).
- `status`: starts `open`. A person sets `accepted` (known, left as it is) or `fixed`. A skill never sets either.
- A skill that runs again replaces its own `open` rows and leaves alone every row a person has answered.
- No values from personal columns and no free text copied from the data: say what is wrong, not what the cell holds.

## logs/decisions.md

One line per decision or caveat, newest last:

```
- 2026-03-31 | decision | closed dates before opened dates are left and listed, not swapped | decided by R. (data owner)
- 2026-03-31 | caveat | 12 rows have no site; they are excluded from per-site figures | noted by Claude
```

A decision names the person who took it. Claude records a decision a person stated; it does not take one for them.

## logs/inputs.json

Written when an input is first seen (by `data-intake`, or by this skill's script), then only compared.

```json
{
 "version": 1,
 "inputs": [
  {"path": "data/raw/orders.xlsx", "bytes": 48213, "sha256": "…", "rows": 1250, "format": "xlsx",
   "recorded": "2026-03-31T14:05:00Z", "by": "data-intake",
   "tables": [{"table": "orders", "sheet": "Sheet1", "header_row": 1, "rows": 1250, "columns": 9}]}
 ]
}
```

- `path` is relative to the project. `rows` counts data rows over all tables in the file, header not counted;
  `null` where rows cannot be counted. For a reference file such as GeoJSON it is the number of features.
- `format` is what the content is, not what the name says; `document` for a reference file that is not data.
- `tables` is added by `data-intake`. A record's `path`, `bytes` and `sha256` are never rewritten: a new delivery
  is a new file with a new name.

## logs/run.json

```json
{
 "version": 1,
 "started": "2026-03-31T14:05:00Z",
 "params": {"purpose": "…", "source": "…", "as_of": "2026-03-31", "period_start": null, "period_end": null,
            "day_first": true, "missing_words": ["", "N/A"], "sharing": "internal", "inferred": []},
 "plan": [{"skill": "data-intake", "gate": false, "skip": ""}],
 "stages": [
  {"skill": "data-intake", "status": "done", "outputs": {"data/work/data-intake/orders.csv": "<sha256>"},
   "note": "", "when": "2026-03-31T14:06:10Z"}
 ]
}
```

- `params` are the run parameters a person confirmed at intake. `as_of` is the day the data was taken: no event
  can be later. `inferred` lists the parameters nobody stated.
- `plan` is the confirmed list of stages, in order (`data-pipeline` writes it).
- `status` is one of `done`, `awaiting approval`, `approved`, `skipped`, `failed`. A stage with no entry is pending.
  `skipped` and `failed` carry a reason in `note`. `approved` carries `approved_by`, `approved_on`,
  `approved_words` and `approved_how`: it is a person's decision, recorded in their own words or made at their
  own terminal, never inferred. `seq` and `changed` are the helper's own counts, which tell it when a later
  stage is out of date.
- `outputs` maps each file the stage wrote to its SHA-256 at the time. If a file no longer matches, the stage
  is out of date, and an approval of it no longer holds.
- `ready`, once tables are promoted: the folder they came `from`, `when`, and `tables`, each file of
  `data/ready/` with its SHA-256. `data-pipeline` writes it; both checks compare it.

## config/<skill>.json

Rules a skill needs, drafted by Claude and confirmed by a person: one file per skill, named after it. Every file
has `"confirmed": false` until a person makes it `true`. A script that writes data refuses to run without
it. Rules only: never data values about people.

### A yes given in words

`"confirmed": true` is a person's decision. They set it in the file themselves, with their name in `confirmed_by`
(the scripts refuse the flag without a name, or with a test or stand-in), or they say yes in words and
Claude records exactly that, for any skill's config, with this skill's script:

```
python scripts/record_confirmation.py --config config/<skill>.json --by "<name>" --words "<their exact words>" [--on YYYY-MM-DD]
```

It sets the flag, writes beside it `confirmed_by`, `confirmed_on` (the day they said it, today unless `--on`),
`confirmed_words` (word for word) and `confirmed_how`, adds a line to `logs/decisions.md`, and changes nothing
else in the file. It refuses an empty name or empty words and then confirms nothing. `--check` writes nothing.

- Show the config, or the check made with it, first. Ask one plain question. Record only a reply that says yes
  to this config as it now stands, with no condition. An unclear reply, a yes to something else and no reply
  are not a yes: ask again. If you do not know the person's name, ask.
- Never write, tidy, translate or shorten the words. If the config changes after the yes, set
  `"confirmed": false`, show it and ask again.
- It records `confirmed` and nothing else: never `personal_ok`, never an issue's `accepted`. A gate of a run is
  recorded by `data-pipeline`'s helper, by the same rules and with the same four fields named `approved_`.

- **`"personal"`**: where the skill touches rows, a list of column names whose values must never reach a log or
  a report. Their `old` and `new` are logged as `[changed]`. Columns marked personal in
  `config/dictionary.json` are added by the cleaning skills, so mark them there once; without a dictionary,
  give every cleaning skill the same list. Include a column `protect-personal-data` will drop or make coarser.
- **Three shared files keep their own names**: `config/dictionary.json` (written by `schema-map`; read by
  `data-validate`, `export-dataset` and others), `config/measures.json` (`summarise-data`) and
  `config/analysis-brief.md`.

## What goes in Git

`private/` never. `data/` only after a person has decided the data may live in the repository. `config/`, `logs/`,
`scripts/` and `outputs/` normally do, once `outputs/` has passed `disclosure-check` where it holds figures about
people.
