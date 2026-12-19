# The clean-values config, option by option

Read this when drafting `config/clean-values.json`.

## 1. Top level

```json
{
  "confirmed": false,
  "missing": ["", "n/a", "na", "null", "none", "unknown", "-", "?"],
  "personal": ["contact_name", "contact_email"],
  "stop": {"unresolved_pct": 5, "to_blank_pct": 20, "filled_pct": 5},
  "tables": {"orders": {"columns": {}, "fill": []}}
}
```

| Key | Meaning |
|---|---|
| `confirmed` | A person sets it to `true`. Without it only `--check` runs. |
| `missing` | Tokens that stand for "no value" in every column named here. Compared trimmed, ignoring case. |
| `personal` | Columns whose values must not appear in logs or reports. Columns marked personal in `config/dictionary.json` (same folder as this config) are added. |
| `stop` | The limits, in percent, above which the script prints `LIMIT` and exits 1. |
| `tables.<t>.columns` | The columns to clean and how. Columns not named are left alone. |
| `tables.<t>.fill` | Rules for filling blanks from the same entity. |

## 2. What happens to every named column

In this order, whatever its kind:

1. Leading and trailing whitespace is removed; runs of spaces, tabs and non-breaking spaces become one space.
   Line breaks inside a value are kept. Rule `whitespace`.
2. A value that is one of the `missing` tokens (global, plus the column's own `missing`) becomes blank.
   Rule `placeholder`.
3. The kind's own rules, below.

## 3. Kinds

### `text`

```json
"contact_email": {"kind": "text", "case": "lower"}
```

`case` is optional: `upper`, `lower` or `title`. Use it only where case carries no meaning (email addresses,
codes). Do not title-case names: it damages names such as "de la Cruz" or "McKay".

### `category`

```json
"status": {"kind": "category", "allowed": ["open", "shipped", "cancelled"],
           "map": {"sent": "shipped", "canceled": "cancelled", "cncl": "cancelled", "tbc": ""}}
```

- A value equal to an allowed value apart from case, spacing or a trailing full stop becomes that allowed value.
  Rule `case`.
- A value found in `map` (keys compared the same way) becomes the mapped value. Rule `mapped`. Mapping to `""`
  makes it blank.
- Anything else is left and flagged "not in the confirmed list", with the closest allowed value offered as a
  suggestion when one is close. The suggestion is for the person; it is never applied.
- With no `allowed` list, only whitespace, placeholders and `map` apply, and nothing is flagged.

Before proposing a `map` entry, check it would not merge different things: `closed` and `cancelled`, `none` and
`unknown`, `other` and blank. Abbreviations (`hw`, `p1`) need the person's word.

### `number` and `integer`

```json
"amount": {"kind": "number", "units": {"£": 1, "GBP": 1}, "decimal": "auto"},
"weight": {"kind": "number", "units": {"kg": 1, "g": 0.001}},
"items":  {"kind": "integer", "missing": ["-1"]}
```

`units` lists the tokens allowed before or after the number, each with the factor that turns the value into the
column's unit. Factor `1` strips the token (rule `unit-removed`); any other factor converts (rule
`unit-converted`). A token not listed leaves the value flagged. Currencies are never converted: list only the
column's own currency, with factor `1`.

How separators are read:

| Written | `decimal: "auto"` (default) | `decimal: "."` | `decimal: ","` |
|---|---|---|---|
| `1234.5` | 1234.5 | 1234.5 | flagged |
| `12,5` | 12.5 (`decimal-comma`) | flagged | 12.5 |
| `1,234.50` | 1234.50 (`thousands-separator`) | 1234.50 | 1234.50 |
| `1.234,50` | 1234.50 (`thousands-separator`) | 1234.50 | 1234.50 |
| `1,234` | **flagged: two readings** | 1234 | 1.234 |
| `1.234.567` | 1234567 | 1234567 | 1234567 |
| `1.234` | 1.234 | 1.234 | 1234 |

- Set `decimal` only when the person knows how the source writes numbers.
- `integer` accepts `3.0` as `3` (rule `number-format`) and flags `3.5`.
- Words (`four`), brackets for negatives (`(5.00)`), ranges (`10-20`), percentages without a `%` entry in `units`
  and scientific notation are flagged, not read.
- Range limits are not applied here. A readable number outside its range is a finding for `data-validate`; a
  code that means "missing" (`99`, `-1`) goes in the column's `missing`, once a person confirms that is what it
  means.

### `id`

```json
"order_id": {"kind": "id", "case": "upper", "strip_spaces": true, "pattern": "ORD-\\d{6}"}
```

- A trailing `.0` on an all-digit identifier is removed (a spreadsheet artefact). Rule `id-format`.
- `case`: `upper` or `lower`. `strip_spaces`: remove spaces inside the identifier.
- `pattern`: the confirmed format. A tidied identifier that does not match is flagged, never repaired.
- Leading zeros are always kept.
- If two different raw spellings become the same identifier, the script raises one `minor` issue with the count.
  They may be one thing written two ways, or two things. Ask, then run `find-duplicates`.

## 4. Fill from the same entity

```json
"fill": [{"columns": ["contact_email"], "same": ["customer_id"], "min_sources": 1}]
```

For each row where a `columns` value is blank and every `same` value is filled:

| Other rows with the same `same` values | Result |
|---|---|
| hold one agreeing value (ignoring case), on at least `min_sources` rows | filled; `<col>__filled` = `true`; rule `fill-same-entity` |
| disagree | left blank; `minor` issue |
| hold no value | left blank; counted in the printed summary only |

- Choose `same` so that it names one entity: an identifier, or an identifier plus a second stable column.
- Fill only attributes that cannot differ between rows of one entity. Not statuses, amounts, dates or outcomes.
- Order matters: put a rule that fills a key part before a rule that uses it.
- Set `min_sources` to `2` when a single source row is not trusted.
- Exact copies of a row add no evidence: a copy is blank where its twin is blank.
- Analyses that must not use copied values exclude rows where `<col>__filled` is `true`.

## 5. Reading value-summary.csv

One line per distinct change or flag, with the number of rows. This is what the person confirms.

- `status` = `change`: `old` becomes `new` under `rule`.
- `status` = `flag`: `old` has no clear answer; `rule` says why; `suggestion` may offer one.
- Categories and placeholders are shown as written. Numbers, identifiers and text are shown as patterns, every
  digit as `9` and, outside numbers, every letter as `a` or `A`: `£999.99` to `999.99`, `aa-9999` to `AA-9999`.
- Personal columns show `[changed]`.

## 6. Rule names in logs/changes.csv

`placeholder`, `whitespace`, `case`, `mapped`, `unit-removed`, `unit-converted`, `decimal-comma`,
`thousands-separator`, `number-format`, `id-format`, `fill-same-entity`. When two apply to one cell they are
joined with `+` (`whitespace+mapped`).

## 7. What this skill leaves alone, and why

| Left alone | Because | Goes to |
|---|---|---|
| Dates and times | Day-month order needs evidence across the column | `clean-dates` |
| Place names, coordinates | Need a reference list or boundary file | `clean-locations` |
| Out-of-range numbers | Unusual is not wrong; nothing here knows the right value | `data-validate`, the data owner |
| Blanks with no agreeing source | A guess looks like data | reported as missing |
| Free text | Meaning cannot be tidied by rule | `protect-personal-data` if it names people |
