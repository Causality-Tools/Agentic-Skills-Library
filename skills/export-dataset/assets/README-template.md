# <Name of the dataset>

<One sentence: what this is and who it is for.> Exported on <date> by <role or team, not a person's name>.

## What is here

| File | One row is | Rows | Period covered |
|---|---|---|---|
| `<table>.csv` | <one order, one site, one month by area ...> | <rows> | <from> to <to> |

`data_dictionary.csv` describes every column. `manifest.json` records how the files were made and from
which inputs. <Say here if the data is synthetic, and if it holds personal data and on what terms.>

## Check your copy

```
shasum -a 256 -c checksums.sha256
```

Every line should end in `OK`. If one does not, the file changed on the way: ask for it again.

## Opening the files safely

- **Parquet** <keeps every type: prefer it for analysis. | holds every column as text, as the CSV does.>
- **Excel** (`.xlsx`): identifiers are stored as text<, numbers as numbers and dates as dates>. Do not
  retype a cell in an identifier column, and save under a new name.
- **CSV** carries no types. Do not open it by double-click: a spreadsheet will then strip leading zeros,
  round long numbers and turn some codes into dates. Import it instead, and set these columns to **Text**:
  <columns listed under spreadsheet_risk in manifest.json, with the reason for each>.
- Blank means "not recorded". Zero means zero. They are different in every file here.
- Dates are `YYYY-MM-DD`. <Times are in ... time zone.>

## Known limits

- <What the data does not cover, values exported as received that look wrong, columns kept as text and why.>

## How it was made

<The steps that produced the tables, in one or two lines, and the script that exported them.>
Every file was read back after writing and compared with its source, cell by cell: see `read_back` in
`manifest.json`.
