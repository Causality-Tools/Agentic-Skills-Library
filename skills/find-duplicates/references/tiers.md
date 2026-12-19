# The three tiers, the config, and what a person does with the list

Read this when drafting `config/find-duplicates.json` and when explaining `review.csv`.

## 1. The config

```json
{
  "confirmed": false,
  "missing": ["", "n/a", "na", "null", "none", "unknown", "-", "?"],
  "max_remove_pct": 5,
  "max_review_pct": 5,
  "tables": {
    "orders": {
      "key": ["order_id"],
      "ignore": ["loaded_at"],
      "entity": {"same": ["site_id", "ordered_on", "amount"], "near": ["contact_name"], "min_similarity": 0.9}
    }
  }
}
```

| Key | Meaning |
|---|---|
| `missing` | Tokens treated as blank when comparing in tiers 2 and 3 |
| `max_remove_pct` | If exact copies exceed this share of rows, nothing is removed and the script exits 1 |
| `max_review_pct` | If tier 3 would list more than this share of rows, tier 3 lists nothing and the script exits 1 |
| `key` | The columns that identify one record. Leave empty only if there is none: then nothing can be removed |
| `ignore` | Columns left out of every comparison |
| `entity.same` | Columns that must be equal, after tidying, for two rows to be compared in tier 3 |
| `entity.near` | Columns that must be near-equal: similarity at least `min_similarity` (0.9 is about one typo in ten characters) |

Columns whose names start with `_` (the row key and other bookkeeping) are never compared.

## 2. How each tier compares

**Tier 1, exact copy.** Compared as stored: every column except `_`-prefixed and ignored ones, raw and `__clean`
alike, character for character. Requires a filled key. The first row in file order is kept; later copies go to
`_removed/`. The kept row and its copies are listed in `review.csv` as `exact-copy`, so that the list holds
every row that shares a key; they are removals in `logs/changes.csv`, not issues.

- Identical rows with a blank key are listed as `identical-no-key` and stay. Two identical rows without a key
  may be two real things.
- A table with no key gets no removals at all.

**Tier 2, same key.** Among the rows that remain, rows sharing a key. Compared on tidied values: the
`<col>__clean` version where there is one, trimmed, single-spaced, case ignored, placeholders as blank.

| `kind` | Meaning | `differs_in` lists |
|---|---|---|
| `conflict` | At least one column has two different filled values | those columns |
| `complementary` | No column conflicts, but one row is blank where another is filled | the columns with gaps |
| `format-only` | Equal once tidied; the stored text differs | the columns whose stored text differs |

**Tier 3, likely the same entity.** Rows with different keys (or no key) whose `same` fields are all filled and
equal after tidying, and whose `near` fields are filled and near-equal. Rows already removed, and identical
keyless rows already listed, are left out. The reason notes when the keys themselves are nearly equal, which
suggests a mistyped key.

Tidying is for comparing only. It is never written to the data.

## 3. Choosing the entity fields

Tier 3 is only as good as its fields.

- Use at least three `same` fields, and include one that varies a lot (a date, an amount, a postcode). Site and
  category alone will pair hundreds of unrelated rows.
- Put names and other hand-typed text in `near`, not `same`.
- Do not use fields that are often blank: a row with a blank `same` field is not compared.
- Leave out fields that change between entries of one thing (status, updated time).
- If the same thing may properly occur twice (a customer ordering the same item twice in a day), the fields do
  not describe one entity. Add a field or drop tier 3.
- Run after `clean-values` and `clean-dates`, so the same date or category written two ways compares equal.
- Leave `entity` out to skip tier 3.

When tier 3 trips `max_review_pct`, do not raise the limit first. Add a field.

## 4. What a person does with each kind

| Kind | Question for the person | Usual outcome |
|---|---|---|
| `conflict` | Which row is right, or are these two things sharing a key? | Correct at source; or issue a new key; or keep both and accept the issue |
| `complementary` | Is this one record entered in two parts? | Combine at source; a later run sees an exact copy or one row |
| `format-only` | None | Clean the columns named, run again: they become exact copies |
| `likely-same` | Same thing under two keys, or two things alike? | Retire one key at source; or accept as distinct |
| `identical-no-key` | Can two identical rows both be real here? | Give the table a key; or accept |

Every outcome is a decision: one dated line in `logs/decisions.md`, with who decided. To accept a group as it
is, the person sets `status` to `accepted` on its lines in `logs/issues.csv`; the status survives later runs.
A group is named after its tier and its first row (`T2-orders:14`), so the name and an accepted status stay
the same when other groups are settled.

Nothing in this skill applies an outcome. If rows must be removed or changed after review, the change is made at
the source, or by a short script written for that decision, which logs each row to `logs/changes.csv` and
`_removed/` in the same way.

## 5. What the counts mean

- "Exact copies removed 10" is 10 rows, each a copy of a row that stays.
- "Tier 2 keys 6" is 6 keys, on 12 or more rows.
- A key can appear in both: a record copied exactly and also re-entered with a change.
- Until tier 2 is settled, the table has more rows than things. Counts of rows overstate; counts of distinct keys
  do not, but sums over rows do.

## 6. Limits of the method

- Duplicates that disagree on a `same` field are not found. Cleaning first reduces this.
- Two different things can match on every field. The fewer fields, the likelier.
- Similarity is a spelling measure: it knows nothing of nicknames, initials, reordered names or transliteration.
- Each block of rows sharing the `same` fields is compared pair by pair; a block over 200 rows is skipped and
  reported, because the fields are too weak to mean anything.
- Order decides which copy is kept. That is safe only because the copies are identical.
