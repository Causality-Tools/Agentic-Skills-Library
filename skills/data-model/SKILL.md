---
name: data-model
description: Designs or checks how tables fit together - the grain of each table in one sentence, primary and foreign keys, cardinality intended against cardinality found, normalised or star shape - and tests it on the data (unique keys, orphans, join fan-out), writing a model a diagram can be drawn from. Use when tables must be joined, a join changes the row count, or a data model, entity-relationship diagram or star schema is asked for. Not for naming columns (use schema-map), removing repeated rows (use find-duplicates), value rules (use data-validate) or drawing the picture itself (use draw-diagram).
metadata:
  category: Structure & model
  version: "0.2"
  origin: "New in this library"
---

# Data model

Answers: **what is one row of each table, how do the tables join, and do the keys really hold?**

## When to use

- Before joining tables, or when a join gives more or fewer rows than expected.
- When a table's meaning is unclear ("is this one row per order, or per order line?").
- When asked for a data model, an entity-relationship diagram, or a star schema for reporting.

Not for: column names and types (`schema-map`); repeated records (`find-duplicates`); ranges, allowed values and
date order (`data-validate`); personal data (`protect-personal-data`); how the business works and the
process around the data (`business-modelling`).

## Needs

- Tables as CSV in one folder, normally `data/work/schema-map/`, with `_row`.
- `config/dictionary.json` and `data-profile` output if they exist: they name candidate keys.
- Python with pandas.
- Run from the project folder. `scripts/` and `assets/` are in this skill's folder; every other path is in the project.
- A person who knows what the tables stand for, to confirm grain, keys and links.

## Steps

1. **Look.** For each table: row count, columns that are unique or nearly so, columns whose values appear in
   another table. Read counts, not values.
2. **State the grain.** One sentence per table: "One row per order." "One row per site per day." If the sentence
   needs "or", "usually" or "sometimes", the table mixes grains: stop and ask.
3. **Name the key.** The fewest columns that identify one row at that grain. A key may take several columns.
   Prefer an identifier to a name. Add other column sets that must be unique under `unique`.
4. **Name the links.** For each: the child table and columns (the side that refers), the parent table and
   columns (the side referred to), the cardinality intended (`many-to-one` or `one-to-one`), and whether the
   child may be blank (`optional`). A many-to-many link is not declared: it needs a bridge table.
5. **Choose the shape**, `normalised` or `star`, and give each table a role.
   Read [references/shapes.md](references/shapes.md) for when each fits and for the join traps.
6. **Write and ask.** Copy `assets/data-model.template.json` to `config/data-model.json`. Put the grain
   sentences, keys, links and shape to the person in one message, with what you could not tell.
7. **Test.** Read-only.
   `python scripts/check_model.py --in data/work/schema-map --out outputs/data-model`
   Add `--check` to write the two reports without touching `logs/issues.csv`.
8. **Read `model-check.csv`** line by line. The reference says what each failure usually means. A key that is
   not unique means repeated records or a wrong grain sentence: decide which before anything else.
9. **Confirm.** When the model matches what the person means, they set `"confirmed": true`.
   A yes given in words is recorded, never inferred: `data-project-layout`'s `scripts/record_confirmation.py
   --config config/data-model.json --by "<name>" --words "<their exact words>"` sets the flag and writes
   `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
   Run again so
   `model.md` says so, and again after a later stage (`--in data/work/find-duplicates --out
   outputs/data-model/after`) to show the keys now hold: it reads `<col>__clean` where there is one.
10. **Reshape only if asked.** To split a wide table into a fact and dimensions, or flatten for a report, write
    code for these tables into `data/work/data-model/`, keep `_row` on the fact, and prove it: fact rows equal
    source rows, each dimension has one row per key, and joining back reproduces the source columns.

## Outputs

- `config/data-model.json`: shape; per table `role`, `grain`, `key`, `unique`; `relationships`; `decisions`.
- `outputs/data-model/model-check.csv`: `test, table, columns, intended, found, rows, failed, result, note`.
  Tests: grain stated; key not blank; key unique; parent key unique; no orphans (and separately, orphans that
  match once case and spacing are ignored); link not blank; cardinality, with the row count a join gives;
  parents in use. `result` is `pass` or the severity.
- `outputs/data-model/model.md`: tables with their grain and key, links with intended and found cardinality, and
  a Mermaid `erDiagram` block to draw from.
- `logs/issues.csv`: one line per failing row, by `_row`. A key or a parent key that repeats is one line with
  the counts: `find-duplicates` owns the list of rows (`outputs/find-duplicates/review.csv`).

## Rules

- Read-only. Never delete, merge or re-key rows to make a key hold.
- Never join on a key that failed its uniqueness test: the join multiplies rows and every total after it is wrong.
- A name is a poor key. If tables link on names, say so, and test the link before and after cleaning.
- Report the cardinality found, even when it is better than intended.
- An orphan is a finding, not a row to drop. Dropping orphans silently changes every count.
- Logs hold `_row`, column names and counts; never key values or names.
- Never set `"confirmed": true` on your own judgement: only the person's edit, or their yes recorded in their words.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- A grain cannot be written as one plain sentence.
- A declared key is blank or repeated on any row. More than 1% of rows repeated points at a wrong grain, not at
  stray duplicates.
- A link's found cardinality is many-to-many.
- More than 5% of a child's rows have no parent, after ignoring case and spacing.
- A join would change the child's row count at all.
- The only link between two tables is a name or free text.

## Next

`find-duplicates` if a key repeats; `clean-values` or `clean-locations` if orphans differ only by spelling;
then `data-validate`, which takes each key as a `unique` rule and each link as an `in_table` rule.
