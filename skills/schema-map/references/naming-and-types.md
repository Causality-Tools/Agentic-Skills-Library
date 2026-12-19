# Naming, types and what to ask

Read this when drafting `config/dictionary.json` and `config/schema-map.json`.

## 1. The dictionary, field by field

```json
{"name": "amount", "type": "number", "unit": "GBP", "allowed": [], "required": false, "personal": false,
 "description": "Order value before tax."}
```

| Field | Rule |
|---|---|
| `name` | Lowercase snake_case: `^[a-z][a-z0-9]*(_[a-z0-9]+)*$`. Unique in its table. |
| `type` | One of the eight types below. |
| `unit` | The unit of a number (`GBP`, `kg`, `minutes`, `count`), or empty. One unit per column. |
| `allowed` | For a `category`: the list of values, or `"<table>.<column>"` when the values are another table's. Otherwise `[]`. |
| `required` | `true` when a blank makes the row unusable. A person decides. |
| `personal` | `true` when the column can identify or describe a person: names, contacts, addresses, identifiers of people, free text. A person decides; when unsure, `true`. A source column confirmed personal at the profile (`config/data-profile.json`, or the file named under `profile` in the mapping) must be `true` here under its new name, or the script reports a blocker: the cleaning skills, `export-dataset` and others read the mark from this file. |
| `description` | One plain sentence a newcomer could act on. Say whose date, whose place, which amount. |

The script refuses a dictionary whose columns lack a valid name, a type, or true-or-false answers for `required`
and `personal`. It reports a missing description and a category without allowed values as `major`.

## 2. The eight types

| Type | Holds | Written as |
|---|---|---|
| `id` | An identifier. Never used in arithmetic. Leading zeros matter. | text |
| `text` | Free text or names. | text |
| `category` | One of a known, short list of values. | the list's spelling |
| `integer` | Whole numbers. | `-12`, `0`, `7` |
| `number` | Numbers with decimals. | `12.5`, decimal point, no separators, no unit |
| `date` | A calendar day. | `YYYY-MM-DD` |
| `datetime` | A moment. | `YYYY-MM-DDTHH:MM:SS`, with `Z` or an offset if the zone is known |
| `boolean` | Yes or no. | `true`, `false` |

Choosing:

- A code made of digits (a postcode, an account number, a phone number) is an `id`, not an `integer`.
- A column with a few repeated values is a `category` only if someone can state the full list. Otherwise `text`.
- Yes/no stored as `Y`, `1` or `yes` is a `boolean` target; `clean-values` maps the spellings.
- If a number mixes units (kg and g, two currencies), the target has one unit. Conversion is a cleaning rule.

## 3. Naming

- Split words on spaces, dots, hyphens, slashes and capital letters: `OrderDate`, `Order-Date`, `order date` all
  become `order_date`.
- A name must start with a letter: `2026_total` becomes `total_2026`, after asking.
- Pick one pattern per kind of column and keep it across tables: all dates end `_on` or `_date`, all moments
  `_at`, all identifiers `_id`, all yes/no start `is_` or `has_`.
- The same thing has the same name in every table; different things never share a name.
- Do not put the unit in the name if `unit` carries it, unless two columns differ only by unit.
- Keep names a person would say aloud. Expand abbreviations once their meaning is confirmed.

## 4. Always ask, never guess

Stop and put these to the person. The script cannot detect them; you can.

1. **Abbreviations with more than one reading.** `fname` (first name, file name, facility name), `dname`
   (department, district, display name), `dt` (date, datetime, data type), `no` (number, or the opposite of
   yes), `amt`, `qty`, `val`, `cat`, `grp`, `src`, `dest`, `ref`, `x1`.
2. **Generic names.** `id`, `date`, `name`, `type`, `status`, `value`, `count`, `from`, `to`, `result`, or a
   column named after its own table. Ask whether to keep the short name or say what it is (`order_id`,
   `shipped_on`).
3. **One name, two meanings.** `site` meaning where the order was placed in one table and where it was delivered
   in another. Offer distinct names.
4. **Two styles for one thing.** `created_date` here, `date_created` there; `customer`, `client` and `account`
   for one entity. Ask whether to harmonise.
5. **Two sources for one target**, or two source columns whose names become the same after tidying (`Site` and
   `site `).
6. **Tables that are not data.** Notes, read-me, totals and dictionary sheets: map, keep as reference, or leave out.
7. **Units and scale.** Is `amount` in pounds or pence, `weight` in kg or g, `rate` a share or a percentage?
8. **Required.** Which blanks make a row unusable?
9. **Personal.** Any column that might hold names, contacts, addresses, identifiers of people, or free text.
10. **Counts.** For `n`, `num`, `cnt`: what is being counted?

How to ask: one message; grouped by table, then a section for choices that span tables; for each item the source
column, its description if there is one, why it is unclear, numbered options, one marked recommended. Never
quote values from a column that may be personal.

## 5. Reference lists the data implies

While drafting, note where the data leans on a list it does not carry, and say so in the same message:

| Seen in the data | Suggest |
|---|---|
| A category with spelling variants | An agreed value list in `allowed`; the variants go to `clean-values` |
| Codes with no labels (`S01`, `7`, `X`) | A lookup table of code and label, added as a reference table |
| Place names or coordinates | A reference list or boundary file, for `clean-locations` |
| Counts that will become rates | The denominator table (population, headcount, capacity) |
| Two tables joined on a name | A stable identifier; names make fragile joins (raise in `data-model`) |

Say for each whether it is already among the files or would have to be supplied.

## 6. The mapping file

```json
"orders": {"source": "orders_export",
           "columns": {"order_id": "Order No", "ordered_on": "dt"},
           "keep": ["batch"],
           "drop": {"Unnamed 9": "Empty column left by the export."}}
```

- `columns` reads target: source. Source names are written exactly as in the file, spaces included.
- `keep` carries a source column through under its own name, outside the dictionary.
- `drop` leaves a column out, and must say why.
- A source column in none of the three is `undecided`, and blocks the apply.
- A dictionary column with no source is `absent`: a blocker if required, otherwise left out and listed.

## 7. When the source changes

A confirmed mapping is a record of a decision. When a new delivery has different headers, run the check against
the old mapping first: added columns appear as `undecided`, removed ones as "mapped source column is not in the
source table". Show that difference, ask, then edit the mapping and have it confirmed again. Keep one dictionary;
keep one mapping per source layout (`config/schema-map.json`, `config/schema-map-2025.json`, chosen with
`--config`).
