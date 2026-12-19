# Grain, keys, shapes and join traps

Read this when choosing a shape, and when a line in `model-check.csv` fails.

## 1. Grain

The grain is what one row stands for. Everything else follows from it: the key, what may be summed, what a join
will do.

| Sentence | Key | Trap |
|---|---|---|
| One row per order. | `order_id` | The export repeats an order when it is amended. |
| One row per product on an order. | `order_id` + `line_no` | Order-level amounts repeated on every line, then summed. |
| One row per site per day. | `site_id` + `day` | Days with nothing happening are absent, not zero. |
| One row per person per status change. | `person_id` + `changed_at` | Counted as people. |
| One row per reading. | `sensor_id` + `read_at` | Two identical readings may both be real. |

Tests of a grain sentence:

- It has no "or", "usually", "mostly".
- The key it implies is unique and never blank.
- Every other column is a fact about that one thing. A column that is a fact about something bigger (the
  customer's region on an order line) is a sign the table is flattened; note it.

Tables with mixed grain (detail rows and a total row; two record types distinguished by a `type` column) must be
split before use. Ask.

## 2. Keys

- **Primary key.** The fewest columns that identify one row. Unique, never blank, stable over time.
- **Natural or surrogate.** A natural key means something (`order_id` from the source system). A surrogate is
  made up (`_row`, a running number). Keep the natural key; add a surrogate only when no natural key holds.
  `_row` identifies a source row, not a thing: after duplicates are resolved it is not a key of the entity.
- **Foreign key.** Columns in a child that hold a parent's key. Every non-blank value should exist in the parent.
- **Do not key on names**, labels or free text. Spelling varies, two things share a name, names change.
- **Identifiers are text.** Leading zeros matter; `007` and `7` are different until someone says otherwise.

## 3. Cardinality

The model states what is intended; the script reports what the data shows.

| Found | Meaning | When intended was many-to-one |
|---|---|---|
| many-to-one | Several child rows per parent, one parent per child | pass |
| one-to-one | No parent has more than one child row | pass, and worth saying: is the data a sample? |
| many-to-many / one-to-many | The parent "key" repeats | blocker: the join multiplies rows |

A genuine many-to-many link (orders and promotions, people and teams) needs a **bridge table**: one row per
pair, with a many-to-one link to each side. Declare the bridge and its two links; never a direct link.

## 4. Normalised or star

**Normalised**: each fact is stored once. Entities in their own tables, linked by keys, nothing repeated.

- Use when the data is maintained, corrected or added to; when several analyses will draw on it; when the same
  attribute would otherwise be copied onto thousands of rows and drift.
- Costs: more joins to answer a question; a reader must know the links.
- Roles: `entity`, `event`, `reference`, `bridge`.

**Star**: one fact table at a stated grain, holding measures and keys; around it dimension tables, one row per
key, holding the descriptive columns to filter and group by.

- Use for reporting, dashboards and repeated summaries; when people will slice the same measures by date, place,
  product, team.
- Costs: descriptive values are copied into dimensions, so a correction must be re-derived from the normalised
  source; history in a dimension needs a decision (overwrite, or keep versions with valid-from and valid-to).
- Roles: `fact`, `dimension`, plus a `date` dimension if periods matter.
- Rules of a sound star: one grain per fact table; every measure is additive at that grain or marked as not
  (ratios, balances, distinct counts); dimensions link to the fact, not to each other; every fact row finds
  exactly one row in each dimension, with an explicit "unknown" row in place of blanks.

**One flat table** is fine for a single analysis of a single table. Say so and keep the model to one table and
its grain.

How to decide: who changes the data (normalised), who reads it (star), and how many questions it must serve.
When both apply, keep the normalised tables as the source of truth and derive the star from them with a script.

## 5. Join traps

- **Fan-out.** Joining a child to a parent whose key repeats multiplies child rows. The `cardinality` line gives
  the row count the join produces; it must equal the child's row count.
- **Double counting.** An amount stored at a coarser grain than the table (an order total on each order line)
  sums to several times its value. Move it to the table at its own grain.
- **Chasm.** Two fact tables joined through a shared dimension multiply each other. Summarise each to the shared
  grain first, then join.
- **Lost rows.** An inner join drops orphans and blank links without a word. Use a left join from the fact, then
  count the misses.
- **Blank is not zero.** A missing parent or a missing period is unknown, not none.
- **Same name, different thing.** `status` on an order and `status` on a delivery are two columns.

## 6. Reading a failed test

| Test | Usual causes, in order | Goes to |
|---|---|---|
| grain stated | Nobody has said what a row is | the person |
| key not blank | Rows keyed late; totals or notes rows in the data | the person; `data-intake` for junk rows |
| key unique | Repeated records; an amended record kept twice; the grain is finer than stated | `find-duplicates`; or correct the grain |
| parent key unique | The "parent" is not at the grain assumed (one row per site per year, not per site) | correct the model |
| no orphans but for case or spacing | Formatting | `clean-values`, `clean-locations` |
| no orphans | Misspelt reference; parent list out of date; child refers to something retired | `clean-values`; ask for the missing parent rows |
| link not blank | Optional in practice | mark `optional`, or ask |
| cardinality | The model is wrong, or the parent has duplicates | the person |
| parents in use | Noted only: a parent nobody refers to is normal | nothing |

## 7. Reshaping safely

When asked to build a star from normalised or flat tables:

1. Write the grain of the fact first. Keep `_row` on it.
2. Build each dimension as the distinct combinations of its columns; give it a key; check one row per key.
3. Replace the descriptive columns in the fact with the dimension keys.
4. Prove it: fact row count equals source row count; every fact key finds one dimension row; joining the star
   back together gives the source columns, row for row.
5. Write the new tables to `data/work/data-model/`, describe them in `config/data-model.json`, and run the check
   on them.
