---
name: find-duplicates
description: Finds repeated records in any table in three tiers - exact copies (removed to a side file, so any removal can be undone), the same key with different values (a review list, never resolved automatically) and likely the same entity under different keys (a review list). Conservative, and never merges rows. Use when asked to deduplicate, find duplicates, check an identifier is unique, or explain counts that are too high. Not for testing keys and links across tables (use data-model), tidying the values compared (use clean-values first) or linking two different datasets.
metadata:
  category: Clean
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A linelist-deduplication, Team B deduplicate-records, dq-data-clean"
---

# Find duplicates

Answers: **which rows are the same record entered twice, and which need a person to decide?**

Only exact copies are removed. Everything else is listed and left in the data.

## When to use

- A table should have one row per thing and the count looks too high.
- `data-model` or `data-validate` reports a key that is not unique.
- Before counting, summing or joining a record-level table.

Not for: removing rows from summary or reference tables, where a repeated combination is a fault to report
(`data-model` tests the key; `--check` here lists the rows and removes nothing); values that differ only in format
(`clean-values`, `clean-dates` first); matching records between two different sources; grouping support tickets
about one underlying problem (`support-triage`).

## Needs

- A record-level table as CSV, normally the latest cleaning stage under `data/work/`, with `_row`.
- The table's grain and key from `config/data-model.json`, or from the person.
- Python with pandas.
- Run from the project folder. `scripts/` and `assets/` are in this skill's folder; every other path is in the project.
- A person who confirms the key, the fields that describe one entity, and sets `"confirmed": true` with their name
  in `confirmed_by`.

## Steps

1. **Check the table is record-level.** One row per order, person, visit, reading. If identical rows can both be
   real (two identical sensor readings, two identical purchases), say so: the table then needs a key before
   anything is removed.
2. **Draft `config/find-duplicates.json`** from `assets/find-duplicates.template.json`:
   `key` (the columns that identify one record); `ignore` (columns that differ between copies for no reason of
   substance, such as a load time); `entity.same` (fields that must match exactly for tier 3) and `entity.near`
   (name-like fields that may differ by a typo). Read [references/tiers.md](references/tiers.md) for how each
   tier compares and how to choose the entity fields.
3. **Ask once.** One message: the key; the ignored columns; the entity fields; the limits. Name columns only.
4. **Look.** Nothing is removed.
   `python scripts/find_duplicates.py --in <stage folder> --out data/work/find-duplicates --check`
   Read the printed counts and `outputs/find-duplicates/review.csv`.
5. **Sense-check the counts** with the person. Many exact copies, or a long tier 3 list, usually mean the key or
   the entity fields are wrong.
6. **Confirm.** The person sets `"confirmed": true` with their name in `confirmed_by`.
   A yes given in words is recorded, never inferred: `data-project-layout`'s `scripts/record_confirmation.py
   --config config/find-duplicates.json --by "<name>" --words "<their exact words>"` sets the flag and writes
   `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
7. **Apply.** Run without `--check`. Exact copies move to the side file. The script then rebuilds the input
   from kept plus removed rows and stops if they differ.
8. **Hand over the review list.** For each group the person decides at the source which row stands. Record each
   decision in `logs/decisions.md`. Do not resolve a group yourself, even when one row "looks newer".
9. **Report** rows in, exact copies removed, rows out; tier 2 keys by kind; tier 3 groups; and that counts from
   this table are provisional until the review list is settled.

## Outputs

- `data/work/find-duplicates/<table>.csv`: the table without its exact copies. Same columns, same order, no
  value changed. Tables the config does not name are copied through unchanged.
- `data/work/find-duplicates/_removed/<table>.csv`: every removed row in full, plus `kept_row` (the `_row` it
  copies). It holds whatever the table holds, personal data included: treat it as data, not as a log.
- `outputs/find-duplicates/review.csv`: `table, tier, group, _row, rows_in_group, kind, differs_in, reason`.
  `kind` is `exact-copy`, `conflict`, `complementary`, `format-only`, `likely-same` or `identical-no-key`.
  Column names only, never values. This is the one full list of every row that shares a key: `data-model` and
  `data-validate` report a repeated key in one line and point here.
- `logs/changes.csv`: one line per removed row (`column` = `(row)`, `rule` = `exact-copy`, `new` names the row
  kept).
- `logs/issues.csv`: one line per row on the review list, exact copies apart (`conflict` and
  `identical-no-key` are `major`, the rest `minor`), and a `blocker` line for each limit passed.

To undo: append the rows of `_removed/<table>.csv` (without `kept_row`) to the table and sort by the number
after the colon in `_row`.

## Rules

- Remove a row only when it is identical, as stored, in every compared column to a row that is kept, and its
  key is filled. The first row in file order is kept.
- Never merge rows, never fill one row from another, never choose between conflicting rows.
- Never remove on similarity. Tiers 2 and 3 are lists for a person.
- A row without a key is never removed, even when identical to another.
- Refer to rows by `_row`. Never print key values, names or the content of rows.
- Keep `_removed/` with the data it came from; it never goes into a report or a repository.
- Never set `"confirmed": true` on your own judgement: only the person's edit, or their yes recorded in their words. Never raise a limit yourself.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

The script prints `LIMIT`, exits 1 and removes or lists nothing for that tier in the first two cases.

- Exact copies are more than 5% of a table's rows (`max_remove_pct`).
- Tier 3 would list more than 5% of rows (`max_review_pct`), or one block of matching rows exceeds 200.
- More than 1% of keys are on the review list as `conflict`: the key is probably not the key.
- Any group has more than 3 rows.
- No key can be agreed, or the table may be a summary table.
- The person expected a row count and the result differs from it by more than 1%.

## Next

`protect-personal-data` when a table holds personal columns, then `data-validate` (its `unique` rule fails
until the review list is settled or accepted). Run `clean-values` fill rules only after conflicts on that key
are resolved.
