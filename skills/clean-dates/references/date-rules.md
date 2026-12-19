# Date rules: how the script reads, flags and logs

Read this when drafting `config/clean-dates.json`, when a flag needs explaining, or when a pair of dates may have
no fixed order.

## Ways of writing the script recognises

| Printed as | Examples | Read as |
|---|---|---|
| `yyyy-mm-dd`, `yyyy/mm/dd`, `yyyy.mm.dd` | `2026-03-05`, `2026/3/5`, `2026-03-05T10:15:00Z` | year, month, day. A time of day is dropped |
| `n/n/yyyy`, `n-n-yyyy`, `n.n.yyyy` | `05/03/2026`, `3-5-2026` | day and month in the order proved for that column and that way of writing |
| `d mon yyyy` | `5 Mar 2026`, `5th March 2026`, `05-Mar-2026` | certain |
| `mon d yyyy` | `Mar 5, 2026`, `March 5th 2026` | certain |
| `serial` | `46066` | days since 30 December 1899, if `serials` is true |
| `missing` | empty, `N/A`, `NULL`, `unknown`, `-`, `?`, `TBC` | no date |
| `other` | `soon`, `Q1 2026`, `03/05/26`, `2026-03` | not read |

Not read, on purpose: two-digit years (the century is a guess), a month or a year without a day, week numbers,
month names in other languages, other calendars. They are flagged `unreadable`. If a table holds many, write a
reader for that one shape, show the person, and add its result as a new column before running this skill.

## How day and month are settled

`05/03/2026` is 5 March or 3 May. One row cannot say which. A column can:

1. Rows are grouped by column and by way of writing. `n/n/yyyy` and `n-n-yyyy` in one column are separate groups,
   because mixed writing usually means mixed sources and each source has its own habit.
2. In a group, a row with a first number above 12 proves day first. A second number above 12 proves month first.
3. Three or more proving rows one way and none the other way settle the group. Every row in it is read that way.
   A row that proves itself, or whose day equals its month, is flagged `reformatted`. A row that could be read
   either way alone (`05/03/2026`) is flagged `column_order`: its date is only as sure as the column's order.
   The audit counts them per column. If the order is later found wrong, these are the cells to read again.
4. Otherwise the order is not proved. Rows that prove themselves (`25/03/2026`) and rows where day equals month
   are still read. The rest are `ambiguous` and blank in `__clean`.
5. A person who knows the source can state the order in the config. A row that cannot be a date under the stated
   order (`03/25/2026` in a day-first column) is `unreadable`.

Both orders proved in one group is a blocker. The usual cause is two sources merged into one file. If a column
says which source a row came from, split the table by it and run each part; otherwise ask the supplier. Stating one
order makes the rows that contradict it `unreadable`, which is honest but loses them.

`yyyy-dd-mm` exists but is rare. If the audit shows many ISO-shaped values unreadable with a "month" above 12,
suspect it and ask.

## Spreadsheet serials

A spreadsheet stores a date as a count of days. A five-digit whole number in a date column is usually one that
lost its format on export. The audit prints the range the serials would read as. Accept them (`"serials": true`)
only if that range sits inside the window. Two traps: workbooks made on old Mac software count from 1904, which
puts every date 1,462 days out; and a five-digit number can also be an identifier typed into the wrong column.

## The window

The window is the person's statement of which dates are impossible, with a reason: "the service opened on
1 March 2024", "the extract was taken on 19 December 2026". Outside it, `__clean` is blank. Without a window nothing
can be called impossible, only odd. Typical finds: placeholder dates (`1900-01-01`, `1970-01-01`, `9999-12-31`),
future dates, and a mistyped year. When the same day one year earlier or later would be inside the window the
issue says so, as a hint for whoever checks the source. The script never applies it.

Different columns can need different windows (a date of birth against a delivery date): give that column its
own `window` inside `columns`. It replaces the table's window for that column.

## Pairs

List a pair only when the order is a fact about the world: opened before closed, ordered before delivered, born
before hired. Many pairs look ordered and are not:

- the record of a thing can be dated before the thing (a visit booked ahead, a planned closing date);
- something can be recorded late, so "logged" before "happened" is impossible but "reported" before "closed" is not;
- two columns filled by different teams may use different clocks or different meanings of "start".

Write the pairs left out, and why, in `logs/decisions.md`.

An out-of-order pair is flagged on both cells and both dates are kept. It is not swapped, because three different
faults look the same: the two values entered in each other's box; one of them wrong; or one of them a default (the
day a batch was keyed in). The issue row helps a person tell them apart: it says when reading one of the dates
with day and month the other way round would restore the order, and a spike issue on the later column points to
a batch date. Analyses in days must leave flagged pairs out, or show the result with and without them.

## Heaping and spikes

- **Heaping**: a day of the month holds far more than its share. The script tests the 1st and the 15th: at least
  twice the expected count (1 in 30.4) and at least 10 more than expected. It usually means "day unknown". The
  month can be trusted, the day cannot.
- **Spike**: one calendar day holds 20 or more rows and at least 3 times the median of the 7 days each side. It is
  a backlog keyed in at once, a system default, or a real surge. Only the data owner can say which.

Both are minor issues with `_row` set to `*`. Nothing is changed.

## Config keys

| Key | Meaning |
|---|---|
| `confirmed` | `true` only when a person has read the check and agreed. The script will not repair without it |
| `tables` | one entry per table to clean, each holding its own `columns`, `window` and `pairs`. Given a folder, a table not named here is copied through unchanged. For a single table the three keys may sit at the top level instead |
| `columns` | the date columns. Per column, `order` is `auto`, `dmy`, `mdy`, or one of those per way of writing: `{"n/n/yyyy": "dmy"}`. A column may also hold its own `window` |
| `window` | `min` and `max`, ISO dates. Either can be left out |
| `pairs` | lists of two columns: the earlier, then the later |
| `serials` | `true` to read five-digit numbers as spreadsheet serials |
| `personal` | column names: date columns about a person (a date of birth, or any date `protect-personal-data` will not keep as it is). Their values are written `[changed]` in logs and the check file. Columns marked personal in `config/dictionary.json` (beside this config) are added, under the names `schema-map` gave them |
| `max_unreadable_pct` | share of a column's filled values that may be unreadable or ambiguous before it is a blocker. Default 5 |

## After the repair

- `__clean` has more blanks than raw. Report completeness on `__clean`, not on raw.
- Join other work on `_row`. Use `<col>__clean` for analysis and keep `<col>__flag` beside it.
- Running again with the same config gives the same files. Log rows keep their first `when`, and an issue keeps the
  `status` a person gave it.
- A changed config replaces this skill's rows for that table in both logs.
