---
name: clean-values
description: Tidies non-date values by rules a person confirmed - placeholders for missing, whitespace and case, category synonyms and typos through a confirmed table, units and currency symbols inside numbers, decimal commas, identifier formats - and fills a blank only from agreeing rows of the same entity, marked. Writes a __clean column beside each original and logs every change. Use when categories have several spellings, numbers will not parse, or N/A stands in for blanks. Not for dates (use clean-dates), places (use clean-locations), repeated rows (use find-duplicates) or estimating missing values.
metadata:
  category: Clean
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B dq-data-clean; Team A missing-value-imputation, schema-standardization"
---

# Clean values

Answers: **which values can be tidied with one clearly right answer, and which must a person decide?**

## When to use

- A category column holds the same thing under several spellings, cases or abbreviations.
- Numbers carry units, currency symbols, decimal commas or thousands separators.
- `N/A`, `unknown`, `-` or a code such as `99` stands for "no value".
- Identifiers differ by spaces, case or a trailing `.0`.
- A value is blank on one row but present on other rows of the same entity.

Not for: dates and times (`clean-dates`); place names and coordinates (`clean-locations`); repeated records
(`find-duplicates`); renaming columns (`schema-map`); hiding personal data (`protect-personal-data`). It never
estimates a missing value.

## Needs

- Tables as CSV in one folder: the stage before (`data/work/clean-dates/`, or `data/work/schema-map/`), with `_row`.
- `config/dictionary.json` if there is one: it gives each column's kind, allowed values, unit and personal flag.
- `data-profile` output if there is one: it lists the variants.
- Python with pandas.
- Run from the project folder. `scripts/` and `assets/` are in this skill's folder; every other path is in the project.
- A person who confirms every mapping and sets `"confirmed": true` with their name in `confirmed_by`.

## Steps

1. **Draft `config/clean-values.json`** from `assets/clean-values.template.json`. Give each column to clean a
   `kind`: `text`, `category`, `number`, `integer` or `id`. Start with empty `map` and `units`. Leave out date
   and place columns. Read [references/config.md](references/config.md) for every option and rule name.
2. **Look.** Nothing is changed.
   `python scripts/clean_values.py --in data/work/clean-dates --out data/work/clean-values --check`
   Read `outputs/clean-values/value-summary.csv`: each distinct change (`status` = `change`) and each value
   with no clear answer (`status` = `flag`), with row counts. Numbers and identifiers are shown as patterns
   (`£999.99`), categories as values. Expect `LIMIT` lines on this first look: they show where a mapping is needed.
3. **Propose mappings** for the flagged values: category variants into `map`, unit and currency tokens into
   `units`, a column's own missing codes into its `missing`. Propose only what you would defend; leave the rest
   flagged.
4. **Ask once.** One message: the placeholder list; each proposed mapping with its row count; every value you
   could not place; whether `1,234` means a thousand or a decimal; which blanks may be filled from the same
   entity and on what key. Never ask about, or show, values of personal columns.
5. **Check again** with the answers in the config, until the summary shows what the person agreed. They set
   `"confirmed": true` with their name in `confirmed_by`. A yes given in words is recorded, never inferred:
   `data-project-layout`'s `scripts/record_confirmation.py --config config/clean-values.json --by "<name>" --words
   "<their exact words>"` sets the flag and writes `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
6. **Apply.** Run without `--check`. The script reads the output back and stops if any original column differs.
7. **Report** cells changed by rule, cells still flagged, cells filled, and any limit passed.

## Outputs

- `data/work/clean-values/<table>.csv`: every input column unchanged; `<col>__clean` directly after each cleaned
  column; `<col>__filled` (`true` or `false`) after columns with a fill rule. Tables the config does not name are
  copied through unchanged.
- `outputs/clean-values/value-summary.csv`: `table, column, status, rule, old, new, rows, suggestion`.
- `logs/changes.csv`: one line per changed cell, with its rule (the reference lists them). For personal columns
  `old` and `new` read `[changed]`.
- `logs/issues.csv`: one line per cell with no clear answer (`major`), per blank whose sources disagree
  (`minor`), and per limit passed (`blocker`).

## Rules

- Change a value only when one answer is clearly right: a confirmed mapping, a confirmed unit, or an allowed
  value that differs only by case or spacing. Never by closeness of spelling: the nearest match is offered as a
  suggestion, never applied.
- A value with no clear answer stays as it was, trimmed, in `<col>__clean`, and is listed.
- Never convert between currencies. Convert units only by a factor a person confirmed.
- A number is read only if it has one reading. `1,234` alone is ambiguous until the config says which.
- Never strip leading zeros from an identifier, and never repair one by guessing.
- A placeholder becomes blank; it never becomes zero, "no" or "other".
- Fill a blank only from other rows of the same entity that all agree. Never from an average, the commonest
  value, a model or the row above. Every filled cell is marked.
- Do not fill columns that may properly differ between rows of one entity (status, amounts, dates).
- Never set `"confirmed": true` on your own judgement: only the person's edit, or their yes recorded in their words.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

For the first three the script prints `LIMIT`, exits 1 and, in a real run, writes no table.

- More than 5% of a column's filled values have no clear answer.
- More than 20% of a column's filled values would become blank as placeholders.
- More than 5% of a table's rows would be filled.
- A mapping would merge two values that might be different things (`closed` and `cancelled`).
- A value could be a real value or a missing code (`0`, `99`, `none`).
- Two raw identifiers become one after tidying.
- The key for a fill is not unique per entity, or `find-duplicates` lists it with conflicts: resolve those first.

## Next

`clean-locations` for place names and coordinates, then `find-duplicates` (tidy values make copies comparable),
`protect-personal-data` and `data-validate`. `clean-dates` owns the date columns and usually runs first.
