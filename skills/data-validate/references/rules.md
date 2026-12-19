# Rules, severity and coverage

Read this when drafting `config/data-validate.json` and when reading `checks.csv`.

## 1. What the dictionary gives for free

For every column in `config/dictionary.json` the script runs, with no rule written:

| Check | Fails when | Default severity |
|---|---|---|
| `present` | The column is not in the table | `blocker` if required, else `major` |
| `required` | A required value is blank or a placeholder. For optional columns it passes and notes the blank share | `major` |
| `placeholder` | Text such as `N/A` or `unknown` stands where a blank should be | `minor` |
| `type` | An `integer`, `number`, `date`, `datetime` or `boolean` is not written as one (dates must be real days, `YYYY-MM-DD`) | `major` |
| `allowed` | A `category` value is not in the list, or not in the named `<table>.<column>` | `major` |

Per table it also runs `documented` (a column in the data that the dictionary does not describe; columns starting
`_` or holding `__` are companions and exempt).

Blank and placeholder values count under `required` and `placeholder` only. Type, range and pattern look at the
filled values, so one bad cell is one finding.

## 2. Rules you write

```json
{"id": "orders-amount", "table": "orders", "check": "range", "column": "amount", "min": 0, "max": 100000,
 "severity": "major", "why": "No order has exceeded 100,000."}
```

Every rule has `id`, `table`, `check`; `severity` and `why` are optional but `why` is how a reviewer judges it.

| `check` | Fields | Fails when |
|---|---|---|
| `range` | `column`, `min`, `max` (either may be left out) | A valid number or date lies outside. `"as_of"` stands for the extract date |
| `pattern` | `column`, `regex` | A filled value does not match the whole pattern |
| `unique` | `columns` | The same filled value (or combination) is on more than one row. One line in the log, with the counts; `find-duplicates` lists the rows when the table and these columns are the key in its config (`--check` removes nothing) |
| `order` | `earlier`, `later`, optional `strict` | `earlier` is after `later` (or equal, with `strict`). Works on dates and numbers |
| `when_then` | `when`, `then` | A row meets `when` and not `then` |
| `in_table` | `columns`, `ref`, `ref_columns` | A filled value has no matching row in the other table |
| `rows` | `min`, `max` | The table's row count is outside |

A `when` or `then` condition is one of `{"column": c, "in": [...]}`, `{"column": c, "not_in": [...]}` (filled and
not one of them), `{"column": c, "blank": true}` or `{"column": c, "blank": false}`.

Do not write an `in_table` rule for a column whose `allowed` already names the table: it is the same check twice.

## 3. Coverage: every column, every check that applies, or a reason

| Column type | Must have |
|---|---|
| every type | present, required, placeholder (automatic) |
| `integer`, `number`, `date`, `datetime` | type (automatic), and a `range` rule |
| `boolean` | type (automatic) |
| `category` | allowed (from the dictionary) |
| `id` | a `pattern` rule |
| each table | a `unique` rule |
| each table in the folder | an entry in the dictionary |

Anything missing is written to `checks.csv` as a `gap`, and one gap makes the verdict `not ready`. To leave a
check out on purpose:

```json
"skip": [{"table": "sites", "column": "site_id", "check": "pattern",
          "reason": "Site codes come from three systems and share no format."}]
```

`column` and `check` may be `"*"`. A reason says why the check cannot or should not apply; it is read by the
reviewer. Reasons that do not pass: "not needed", "later", "too many failures".

After `protect-personal-data` the tables no longer match the dictionary, on purpose. A column it dropped gets a
skip with `"check": "*"` (or `"present"`) and the reason; a column it made under a new name (`"as"`) gets one
with `"check": "documented"`. A raw column dropped while its `<col>__clean` stays needs nothing: the column
counts as present and is checked on the cleaned version. Remove any `order` or `when_then` rule that names a
column no longer there.

A date made coarser is not skipped: declare it, and it is still validated, as far as a month or a year can be.

```json
"coarsened": [{"table": "orders", "column": "ordered_on", "as": "ordered_month", "to": "month"}]
```

`column` is the dictionary's date column, `as` the column that holds it now, `to` is `month` (`YYYY-MM`) or
`year` (`YYYY`). Its checks then run on `as`: present, required, placeholder, type (a real month or year),
`range` (the limits are made coarser too, so a month is outside only if the whole month is) and `order` (both
sides taken to the coarser period; `strict` is not applied). The notes say "checked to the month". What cannot
be seen any more is said, not hidden: an order inside one period, and a day outside the limits inside a month
that straddles one. If those matter, run this skill with `--check` on the tables before protection as well,
into `outputs/data-validate/before-protection/`, and quote both.

## 4. Severity

Severity says what the finding does to the work that follows, not how bad it looks.

| Severity | Meaning | Typical |
|---|---|---|
| `blocker` | The table cannot be used as it stands: rows cannot be counted once or joined | missing required column, repeated or blank key, row count far outside, rule naming a missing column |
| `major` | Results would be biased or wrong for the rows affected | value outside its range, not an allowed value, not a valid date, impossible order, required value blank |
| `minor` | A fault of form that a cleaning step removes without judgement | placeholder text, identifier pattern |

Guides:

- A fault that a cleaning rule repairs the same way every time is `minor` or `major`, not `blocker`.
- Keep `blocker` for integrity. If everything blocks, nothing does.
- Raise a default with `"severity": {"required": "blocker"}` at the top of the config, or per rule.
- `not_ready_on` lists the severities that stop the verdict: `["blocker"]` by default, `["blocker", "major"]` for
  a strict gate. A person chooses.

## 5. Rules across columns: impossible, or only unusual

Before writing an `order` or `when_then` rule, ask whether a breach is impossible or merely rare.

| Kind | Example | Write as |
|---|---|---|
| Impossible | closed before opened; shipped before ordered; end before start | `order`, `major` |
| Impossible by definition | status `open` with a closing day; a refund larger than the payment | `when_then`, `major` |
| Unusual but real | paid before invoiced (prepayment); logged before it happened (planned work); delivered the day it was ordered | `minor` with the exception named in `why`, or no rule |
| A matter of timing | recent records with no outcome yet | no rule; it is not an error |

Other points:

- A date after `as_of` is a `range` breach. So is a date before the organisation, system or study existed: set
  `min` from what the person knows, not from the data.
- Pairs that must come together (a status and its date; a start and an end) are two `when_then` rules, one each
  way. Keep "both blank" (still open) apart from "one blank" (broken).
- The `order` note says how many rows were not checked because a value was blank or not valid. If that share is
  large, the rule has told you little: say so.
- Limits come from a stated source: the dictionary, the system's own limits, the person. A limit read off the
  data (the 99th centile) flags the unusual, not the wrong: mark it `minor` and say where it came from.

## 6. Rules across tables

- Each key in `config/data-model.json` becomes a `unique` rule; each link an `in_table` rule, unless the
  dictionary's `allowed` already names that parent column.
- Totals that should agree (line amounts and the order total; a summary table and the records behind it) are
  not a rule kind here. Compute both sides, report the difference, and record it as a caveat in
  `logs/decisions.md`. First confirm the two sides count the same thing, on the same date basis, for the same
  place.
- A table of one row per combination (site by day) should be complete: check the row count with `rows`, and the
  key with `unique`.

## 7. Reading the results

- `checks.csv`, `result` = `pass`: say these apart, as what was tested and held. They are not findings.
- `fail`: `rows_failed` of `rows_checked`. The denominator is the rows the check could look at, not the table.
- `skipped`: carries its reason. List them; a reviewer may disagree.
- `gap`: fix the config.
- One row can fail several checks. `rows_with_open_findings` in `validation.json` counts each row once.
- More than `list_limit` failing rows for one check (1,000 by default): the first are listed in
  `logs/issues.csv` and one line gives the number left out. `checks.csv` always holds the full count.

## 8. Where findings go

| Finding | Skill |
|---|---|
| not a valid date, dates out of order | `clean-dates` |
| placeholder, not an allowed value, not a valid number, pattern | `clean-values` |
| place names, coordinates | `clean-locations` |
| value on more than one row | `find-duplicates` |
| no matching row in another table | `clean-values` if spelling; otherwise `data-model` and the data owner |
| column missing or not described | `schema-map` |
| out of range, impossible order with valid dates | the data owner. Nothing here guesses a corrected value |
