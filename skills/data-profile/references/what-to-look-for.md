# What can be wrong with a table, and who deals with it

Twelve questions to ask of any data before it is changed. The script answers some; the rest are step 5 of the
skill: write the check for the data in front of you, and put each finding in `extra-findings.csv`.
Every column is checked on every question that applies to it, or you say why it does not apply.

## Asked of every column

| # | Question | What to look for | Script | Skill that deals with it |
|---|---|---|---|---|
| 1 | **Written one way?** | Case, spacing and spelling variants of a label; a letter or two out; units, symbols or decimal commas inside numbers; several formats in one column; padding | yes | `clean-values`, `clean-dates` for dates |
| 2 | **Allowed?** | A label outside the agreed list; a number outside what is possible (a negative count, a share above 1); a date that cannot exist | impossible dates and coordinates only | `data-validate`, once `schema-map` has the lists and ranges |
| 3 | **There?** | Blank cells, cells of spaces, placeholder words (`N/A`, `unknown`, `-`), number codes (`99`, `999`) | yes | `clean-values`; you label each gap expected or not |
| 4 | **Likely?** | Possible but odd values: far from the rest, heaped on round numbers, a sudden jump from one period to the next | far-out values only | `data-validate` |
| 5 | **Personal?** | Names, contact details, addresses, birth dates, identity numbers; free text that mentions people | by name and shape | `protect-personal-data` |

## Asked of every table

| # | Question | What to look for | Script | Skill that deals with it |
|---|---|---|---|---|
| 6 | **Shaped as described?** | Missing or extra columns against the dictionary; names that differ only by case or punctuation; wrong type; totals rows inside the data | names and empty columns only | `schema-map` |
| 7 | **Filled together?** | A field that needs another: a status with no date for it, a closing date on an open item, a quantity with no unit | no | `data-validate` |
| 8 | **Each record once?** | Identical rows; one identifier on several rows; the same thing entered twice with small differences | first two | `find-duplicates` |
| 9 | **Consistent within a row?** | Dates out of their natural order (closed before opened); a status that disagrees with other fields; a place that disagrees with its region | no | `clean-dates` for date order, `data-validate` for the rest |
| 10 | **Consistent across tables?** | Values that should be found in a reference table and are not; totals that should match between a summary and its records | shared values only | `data-model` |
| 11 | **On time and complete?** | Records dated after `as_of`; recent periods that look low because records are still arriving; long or changing gaps between event and record | no | `data-validate`; `reporting-lag` if recent counts matter |
| 12 | **As the sender said?** | Row counts, counts by category, totals, number of sites, first and last date: compare every stated figure with the data as it is, and say how far apart | no | `data-validate`; ask the sender |

## Checks to write yourself (step 5)

Use column names from `columns.csv`. Read every table as text; convert only inside a check, and give
`pd.to_datetime` an explicit `format`. Each finding is one row of `extra-findings.csv`:
`table, column, finding, rows_affected, share, severity, route_to, example_rows` (up to 5 `_row` keys, no values).

- **Date order.** For each pair of date columns with a natural order, count rows where the later is before the
  earlier. Use only values already in `YYYY-MM-DD`; say how many rows that leaves out, because mixed formats are
  not yet cleaned. Route to `clean-dates`.
- **After `as_of`, before the period.** Count dates after the `as_of` date in `logs/run.json`, and before
  `period_start`. With no `as_of`, say the check was not possible.
- **Fields that go together.** From the dictionary or plain logic, list the pairs and count rows with one and
  not the other. A blank that has a meaning ("blank until closed") is not a gap.
- **A key of two columns.** Where no single column identifies a row, try pairs of identifier, category and date
  columns (at most 8 columns, so 28 pairs) and report any pair with no repeats. Route to `data-model`.
- **Grain.** Say what one row is ("one request", "one site per month"). If you cannot, that is a finding.
- **Gaps by group.** For each column with missing values, the share missing by the main grouping columns and by
  month. Report a group whose share is more than twice the table's.
- **Heaping.** In a number column, the share of values ending in 0 or 5 against the 20% expected; in dates, the
  share on the 1st or 15th.
- **Stated figures.** One line per figure the sender or brief gave: stated, found, difference, share.

## Reading the script's guesses

- **Type** is what most filled values look like: `date` at 60% or more date-shaped, `number` at 80% or more
  number-shaped (symbols and units allowed), `flag` for yes/no pairs, `identifier` when nearly every value is
  distinct and code-like, `category` with up to 20 distinct values or 5% of rows, otherwise `text`. A column with
  a mixed type is itself a finding.
- **Minimum and maximum** of a date column use only values already written `YYYY-MM-DD` that are real days.
- **Key** `candidate` means no blanks and no repeats in a table of 10 rows or more, or an id-like name. It is a
  candidate, not a decision: `data-model` settles keys.
- **Personal** is decided by the column name (`email`, `phone`, `first_name`, `customer_name`, `address`, `dob`
  and the like) or by shape (half the values or more look like email addresses or phone numbers; most values look
  like two or three capitalised words and at least 20 are distinct). A short list of two-word labels, such as
  site names, is not marked. These are rules of thumb: a staff column holding 8 first names will be missed, and
  a product column called `name` may be withheld. A person confirms the list.
- **Links** are pairs of identifier or category columns in different tables where half or more of one column's
  distinct values are found in the other. A finding is raised only when the far column has one row per value,
  which is what a reference table looks like.
- **Placeholders** are matched whole and without regard to case: `na`, `n/a`, `nan`, `null`, `none`, `nil`,
  `unknown`, `unk`, `not known`, `not available`, `missing`, `tbc`, `tbd`, `-`, `--`, `?`, `.`. Change the list
  with `missing_words` in the config.

## Likely causes, for step 3

| Cause | Typical sign |
|---|---|
| Entry error | A single odd value; day and month swapped; a digit too many |
| Repeated record | Same identifier or same details twice, often entered minutes or days apart |
| Coding or definition | A whole group uses another label, unit or scale; changes at a date or by site |
| Export or format | Day counts instead of dates; lost leading zeros; `.0` on identifiers; decimal commas |
| Late or partial record | Blanks concentrated in the most recent period |
| Broken link | Values that match a reference list only after case and spacing are ignored |
| Real but unusual | Odd, but consistent with the row's other fields |

State the cause as likely, not known. Only the data's owner can confirm it.
