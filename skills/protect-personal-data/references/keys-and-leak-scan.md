# The key, the codes and the leak scan

Read this before handling the key, when a link between tables breaks, or when the leak scan fails.

## How a code is made

`code = <domain>-` + the first 16 hex characters of `HMAC-SHA-256(key, domain + U+001F + normalised value)`.

- **Normalised** means: accents removed, lower case, runs of spaces made one, ends trimmed. `José  Marsh` and
  `jose marsh` get the same code. Spelling differences do not: fix those in cleaning first.
- **Domain** keeps kinds apart and lets the same kind match across tables. It defaults to the column name.
- A blank stays blank. Placeholders such as `N/A` get a code like any value, so tidy them first.
- The script stops if two different values ever receive the same code.

Why a keyed hash: a plain hash of a name or a phone number can be undone by hashing every likely name or number
and comparing. With a secret key that attack needs the key.

## The key

- Made on the first real run: 32 random bytes from the system's secure generator, written as hex to
  `private/pseudonym.key`, readable only by its owner. A `--check` run uses a throwaway key and creates nothing.
- The script adds `private/` to the project's `.gitignore` before writing the key. Check it is there before any commit.
- **One key per project.** The same key gives the same codes in next month's extract, which is what makes trends
  by person possible. A new key breaks every link to tables already made.
- **Back it up** where the project's other secrets live. If it is lost, old and new tables can no longer be linked.
  If it leaks, every code can be recomputed from a list of likely names: treat every table made with it as
  identified, make a new key and re-issue the tables.
- Never print it, paste it into chat, put it in a config, a log, a notebook or an environment dump, or send it
  with the data. The leak scan searches every scanned file for it.
- No lookup table of code to person is written. To find who a code is, a key holder runs the script again on the
  raw table and joins on `_row`. One copy fewer of the personal data exists that way.

## What the leak scan searches for

| Check | What | Where it reports |
|---|---|---|
| `value` | every value of every column classed `direct`, and of every pseudonymised column, normalised as above, as whole words, 4 characters or longer | file, column, count, first 5 row keys |
| `removed_value` | every value of every other column that is dropped or generalised and not classed `safe` (exact dates, sites, job titles, whole notes), as a whole table cell. Left out: bare numbers, and any value the plan keeps in another column. In a table named after a planned table, and in a log line that names one, only what that table itself keeps is left out | the same |
| `email_shape` | anything shaped like `name@domain.tld` | the same |
| `phone_shape` | an international number (`+` or `00`, then 8 to 18 digits and separators), a national number starting with 0 (9 to 14 digits), or a 3-3-4 number. Dates and times are ignored | the same |
| extra patterns | regular expressions a person adds under `leak_scan.extra_patterns`, such as a national identity number format | the same |
| `dropped_column` | under a column header that has the name of a dropped column, each cell holding a value that column held and its table keeps in no other column | file, column, count, first 5 row keys |
| `same_name_as_dropped` | a note, never a hit: a header has the name of a dropped column and none of its values are under it (another table's own `category`, or the kept clean values under the old name) | file and column, 0 hits |
| `key` | the pseudonym key itself | file |

It reads CSV, TSV, Parquet and Excel files cell by cell, and text formats (Markdown, JSON, HTML, scripts, logs)
as a whole. It skips the project's `private/` and `data/raw/`, which hold the originals by design,
and says how many files it skipped. If a path does not exist or no file is left to read it prints
`LEAK SCAN FAILED` and stops with exit 2: a scan of nothing is never clean. Give `--source` the whole stage
folder: a value one table drops and another keeps is allowed only when the scan has read both tables.

Scan everything that will be read by someone else: the protected tables, `outputs/`, `logs/`, a report, a
dashboard file, a wiki page before it is pushed. Tables from the stages before protection still hold personal
columns: they are not outputs, and they must not be shared.

## Reading a failed scan

| Finding | Usual cause | Fix |
|---|---|---|
| `value` hits in a free-text column | notes quoting a name or a number | drop the column, or set its action to `scan` |
| `value` hits in a column of place or team names | a short surname that is also a word (`Lane`, `Field`) | check the rows. If it is not a person, add the column to `leak_scan.ignore_columns` and record why |
| `phone_shape` in an identifier column | long numeric identifiers | the same, after checking |
| `value` or shape hits in a log or a report | a script or a person quoted a value | rewrite the line with a count or a row key |
| `removed_value` in `logs/` | an earlier cleaning step logged old and new values of a column that is now classed as identifying | list the column under `personal` in that step's config and run the step again: its log lines become `[changed]` |
| `removed_value` in an output table | exact dates or places where the plan says months or regions; or a generalised value that equals an original | rebuild from `data/work/protect-personal-data/`. If a person agrees the column is safe, `ignore_columns` |
| `dropped_column` | an output built from the unprotected table: the dropped column is there with its values | rebuild it from `data/work/protect-personal-data/` |
| `not_scanned` | an image, a PDF, a slide deck | a person opens it. If it is clean, list its path under `leak_scan.checked_by_eye` |
| `key` | the key was copied or printed | remove it, then treat the key as leaked |

`ignore_columns` and `checked_by_eye` are decisions by a person. Each gets a line in `logs/decisions.md`. The scan
prints how many of each were used, so a reader of the result sees them.

## What the leak scan cannot see

- A name that is in no `direct` column: a third person mentioned in notes.
- A removed indirect value that is a bare number (an age, a spreadsheet serial date) or that sits inside a
  sentence: only whole cells are compared, because such values are ordinary words and numbers elsewhere.
- A value written differently: a misspelled name, a phone number with its digits grouped another way and no
  recognisable shape, initials.
- Values shorter than 4 characters. The summary line says how many were left out.
- Text inside images, and anything in a file type it does not read.
- A dropped column's name in a workbook, which is read without a header row. Its values are still searched for.
- Identification without an identifier: "the only engineer at the smallest site". That is what the small-groups
  count and `disclosure-check` are for.

A clean scan means none of the known values and shapes are present. It does not mean the file is anonymous.

## Config keys

| Key | Meaning |
|---|---|
| `confirmed` | `true` only when a person has agreed the classification |
| `key_file` | where the key lives. Must sit directly inside a `private/` folder. Default `private/pseudonym.key` |
| `k` | smallest acceptable group on the indirect identifiers left. Default 5 |
| `tables.<table>.<column>` | `class`, `action`, and for the action: `domain` (pseudonymise); `how` plus `edges`, `length` or `file`, `from`, `to` (generalise); `as` to rename |
| `leak_scan.min_length` | shortest value searched for. Default 4 |
| `leak_scan.ignore_columns` | columns of scanned tables left out of the value and shape checks, by a person's decision |
| `leak_scan.checked_by_eye` | paths of files the scan cannot read that a person has opened and cleared |
| `leak_scan.extra_patterns` | `{"name": "regular expression"}` for identifier formats used where the data comes from |
