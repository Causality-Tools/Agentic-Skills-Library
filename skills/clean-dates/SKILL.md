---
name: clean-dates
description: Audits and repairs date columns in any table - mixed ways of writing dates, day and month in either order, spreadsheet serial numbers, impossible dates, dates outside a plausible window, pairs out of order, heaping on the 1st or 15th - and writes an ISO date beside each untouched original with a flag saying what was done. Use when dates will not parse, sort wrongly, give negative durations, or one column mixes formats. Not for time zones or times of day, and not for a pass or fail verdict on a table (use data-validate).
metadata:
  category: Clean
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A date-cleaning, Team B dq-date-clean and dq-date-flags"
---

# Clean dates

Answers: **which dates can be trusted, which were rewritten, and which need a person?**

## When to use

- A date column mixes formats, holds five-digit numbers, will not sort, or gives durations below zero.
- Before anything measured in days: `time-series`, `durations`, `reporting-lag`.
- Not for times of day or time zones. Not for other values (`clean-values`). Not for a verdict (`data-validate`).

## Needs

- One table as CSV, or the folder of the stage before (normally `data/work/schema-map/`), with a `_row` key
  (`data-intake` adds it; the script adds `<table>:<source row>` if it is missing).
- Python with pandas. The script is [scripts/clean_dates.py](scripts/clean_dates.py); run it from the project folder.
- From a person, before any repair: the earliest and latest date that is possible and why; which pairs of columns
  must be in order; whether five-digit numbers are spreadsheet serials; the day-month order of any column the data
  cannot prove. If `logs/run.json` exists, its `as_of`, period and `day_first` are the starting answers.

## Steps

1. **Audit.** `python scripts/clean_dates.py --in <table.csv or stage folder> --out data/work/clean-dates --check`.
   With no config it takes every column whose values are mostly written like dates. It changes nothing.
2. **Read the audit, column by column:** each way of writing found and its count; what serials would read as;
   the range; and, for each numeric way of writing such as `n/n/yyyy`, how many rows prove day first (a first
   number above 12) and how many prove month first. The order is settled per column and per way of writing, from
   those rows only. It needs 3 proving rows and none against. A row is never judged on its own. The
   `column_order` line counts the dates that rest on that order alone: say the number.
3. **Draft `config/clean-dates.json`** from [assets/clean-dates.json](assets/clean-dates.json): per table, the
   columns, the window, the pairs. Leave `order` as `auto` wherever the audit proved it. Read
   [references/date-rules.md](references/date-rules.md) for the config keys, the flags and the pairs that have no fixed order.
4. **Ask, in one message**, only what the data could not settle: the window and its reason; each pair; serials yes
   or no; the order for any column marked "order not proved" or with both orders proved.
5. **Check again with the config**: add `--config config/clean-dates.json --check`. Read
   `outputs/clean-dates/<table>.dates-check.csv`: every cell that would be rewritten, blanked or flagged. Give the
   person the counts by flag. They set `"confirmed": true` with their name in `confirmed_by`.
   A yes given in words is recorded, never inferred: `data-project-layout`'s `scripts/record_confirmation.py
   --config config/clean-dates.json --by "<name>" --words "<their exact words>"` sets the flag and writes
   `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
6. **Repair.** The same command without `--check`.
7. **Report** counts only: cells per flag, issues by kind, blockers, and how many more cells are blank in
   `__clean` than in the raw column. Add the window, the orders and who confirmed them to `logs/decisions.md`.

## Outputs

- `data/work/clean-dates/<table>.csv`: every input column, and after each date column `<col>__clean` (ISO `YYYY-MM-DD`
  or blank) and `<col>__flag`:

  | Flag | `__clean` holds | Meaning |
  |---|---|---|
  | blank | the date | already ISO and passed every check |
  | `reformatted`, `serial` | the date | same day, read with certainty from the cell itself, rewritten |
  | `column_order` | the date | day and month could be either way in this cell alone; read by its column's order |
  | `missing` | blank | empty or a placeholder such as `N/A` |
  | `unreadable` | blank | not a date that exists (`31/02/2026`, `soon`) |
  | `ambiguous` | blank | day and month could be either way and the column gives no proof |
  | `outside_window` | blank | a real date, outside the confirmed window |
  | `out_of_order` | the date | earlier than the date it must follow; both kept |

- Given a folder, every table the config does not name is copied to `data/work/clean-dates/` unchanged, so the
  next stage finds every table there.
- `outputs/clean-dates/<table>.dates-check.csv` (check only): `_row, column, raw, would_be, flag, read_as`.
- `logs/changes.csv`: one row for each cell where `__clean` differs from raw; `rule` is the flag as read. An
  `out_of_order` cell keeps that flag in the table; `rule` and `read_as` still say `column_order`, so every date
  that rests on a column's order can be found.
- `logs/issues.csv`: one row per `unreadable`, `ambiguous`, `outside_window` cell and per out-of-order pair
  (major), per heaped day or spike (minor, `_row` is `*`), and per blocker.

## Rules

- Never invent or fill a date. A blank stays blank; a doubtful date becomes blank in `__clean` and stays in raw.
- Never guess day and month for one row. No proof and no stated order means `ambiguous`.
- Never swap or blank an out-of-order pair: nobody can tell which of the two is wrong. Flag both.
- Never change the raw column, and never write inside `data/raw/`.
- A heaped day or a spike is reported, never repaired.
- For a column listed under `personal`, or marked personal in `config/dictionary.json`, logs hold `[changed]`.
  Never put a person's dates in chat.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The script exits 1: more than 5% of a column's filled values are unreadable or ambiguous, or one way of writing
  has rows proving both orders. Find out which source writes which order before going on.
- A column's order rests on fewer than 3 proving rows, or on a stated order nobody can source.
- More than 5% of a column would be blank in `__clean` that was filled in raw.
- More than 2% of a pair is out of order: the rule, a default date or a batch entry is the likely cause, not typing.
- Serials would read outside the window, or a window was not given: then nothing can be called impossible.

## Next

`clean-values` for the other columns, then `find-duplicates`. `data-validate` gives the verdict on the result.
