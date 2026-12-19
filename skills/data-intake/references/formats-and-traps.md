# Formats, the plan file, and what goes wrong at intake

Read this when the script refuses a file, prints a note you need to explain, or you must write a reader yourself.

## How the real format is told

The script reads the first 64 KB of the file. The name's ending is used only to report a mismatch.

| Content | Format | What happens |
|---|---|---|
| Name starts `~$` or `.` | lock or hidden file | Left alone and counted, not read |
| 0 bytes | `empty` | Blocker |
| ZIP holding `xl/workbook.xml` | `xlsx` (also `.xlsm`) | Every sheet with cells becomes a table |
| Any other ZIP | `zip` | Blocker: unpack it, or it is another office format; ask for `.xlsx` or CSV |
| Old compound file (starts `D0 CF 11 E0`) | `xls` | Blocker: an old or password-protected workbook; ask for `.xlsx` |
| Starts `PAR1` | `parquet` | Blocker for the script: write a reader (below) |
| Starts `{` or `[` | `geojson` if it has `features`, else `json` | Copied and fingerprinted as a reference file; no table |
| Starts `<` | `markup` | Blocker: a web page or XML saved under a data name; ask for a real export |
| NUL bytes, no UTF-16 mark | `binary` | Blocker |
| Anything else | `tsv` or `csv` | Read as delimited text |

Delimited text: the separator is whichever of `,` `;` tab `|` is commonest in the first non-empty line. The text is
read as UTF-8 (or UTF-16 where marked). If that fails it is read as Windows-1252 and a `major` note says so:
check the accented letters in the output before trusting it.

## The plan: config/data-intake.json

```json
{
 "confirmed": false,
 "params": {"purpose": null, "source": null, "as_of": null, "period_start": null, "period_end": null,
            "day_first": null, "missing_words": ["", "NA", "N/A"], "sharing": "internal", "inferred": []},
 "inputs": [
  {"file": "orders.xlsx", "format": "xlsx", "sha256": "…", "reference": false,
   "tables": [{"sheet": "Sheet1", "table": "orders", "header_row": 2, "rows": 1250, "expect_rows": null}]}
 ]
}
```

- `table`: change it to rename a table. `header_row`: the row, counted from 1, that holds the column names.
- `expect_rows`: a count the sender stated. Any difference is a blocker. `rows` is what the script counted.
- `"take": false` on a table leaves a sheet out; on an input it leaves the whole file out. Both are noted.
- `"reference": true` keeps a file in `data/raw/` with its fingerprint and makes no table from it, whatever its
  format: a dictionary, a briefing, a boundary file. The draft sets it for GeoJSON and JSON, and for names
  ending `.md`, `.pdf`, `.docx`, `.doc`, `.rtf`, `.pptx`, `.png`, `.jpg`. A person confirms it like the rest.
- `sha256` ties the plan to the file the person looked at. If the sender replaces the file, draft the plan again.
- `params.as_of` is filled from a date in the file names when all of them carry the same one, and then listed
  in `inferred` so that a person confirms it. `sharing` is `internal` or `external`.
- A later delivery: add its files (new names) to `inputs`, have the plan confirmed again, run again. Files already
  in `data/raw/` need not be delivered twice.

## The notes the script prints

| Note | Severity | What to do |
|---|---|---|
| the name ends X but the content is Y | major | Confirm with the sender that it is the right file |
| header found on row N | minor | Check the rows above hold no data; correct `header_row` if the guess is wrong |
| blank or repeated column name, written as `name__N` | major | Name it properly in `schema-map` |
| rows with more or fewer cells than the header | major | Usually an unquoted separator inside a value: ask for a clean export |
| fully empty rows inside the table, kept | minor | They keep their row numbers; remove later only if confirmed |
| not UTF-8, read as Windows-1252 | major | Check accented letters; ask the sender for the encoding |
| the sheet is hidden | major | Confirm it is meant to be data, or set `"take": false` |
| error cells written as empty | major | `#N/A`, `#REF!` and the like hold no value: ask for the values |
| sheet is empty | minor | Nothing to do |

The header is taken to be the first of the first 20 rows that is filled across at least half the table's width.
A title line, a blank line or an export date above the header is left out and counted in a note.

## Workbook traps the script cannot see

- **Merged cells**: only the top-left cell holds the value; the rest read as empty.
- **Two header rows** (a group name above the column names): the script takes one row. Set `header_row` to the
  lower one and record the upper one's meaning for `schema-map`.
- **Formulas**: the saved result is read. A formula never calculated by a spreadsheet program reads as empty.
- **Totals, notes and footers** under a table are read as rows. Find them in step 5 and list them.
- **Several tables on one sheet**, side by side or stacked: the script reads one rectangle. Ask for separate
  sheets, or write a reader.
- **Dates**: a cell formatted as a date is written `YYYY-MM-DD`. A date typed as text, or a day count such as
  `46066` in a text cell, is written as it is and left for `clean-dates`.
- **Numbers**: written with up to 15 significant digits, so `29.0` becomes `29`. An identifier stored as a number
  has already lost its leading zeros in the workbook; say so, it cannot be recovered here.
- **Colour and comments** carry no data into the table. If colour means something, ask for it as a column.

## Text file traps

- A file exported from a spreadsheet in a locale that uses `;` and decimal commas: the separator is handled; the
  decimal commas are values, left for `clean-values`.
- A line break inside a quoted cell is one row. Row numbers count records, as a spreadsheet would show them.
- Opening a CSV in a spreadsheet program and saving it can change dates, long numbers and leading zeros. If a
  file may have been through that, ask for the original export.

## Writing a reader for another format

When the script cannot read a format and a re-export is not possible, write the reader for the data in front of
you, to the same contract:

1. Copy the file unchanged into `data/raw/` and record `path, bytes, sha256, rows, format` in `logs/inputs.json`.
2. Write `data/work/data-intake/<table>.csv`: UTF-8, every value as text, nothing trimmed or dropped.
3. First column `_row` = `<table>:<n>`. Where the source has no visible row numbers (Parquet, JSON records, a
   database table), number the records from 2 in the order stored, as if a header sat on row 1, and say so in
   `logs/decisions.md`. For a database table also record the query and the order-by column.
4. Nested values (a list or object inside a JSON record) are written as JSON text in one cell, not flattened.
5. Read the CSV back as text and check the row and column counts against the source before going on.
6. Save the reader in `scripts/` and name it in `logs/decisions.md`.
