# Classifying columns and choosing what to do with them

Read this at step 1, and whenever a column does not fit a class cleanly.

## Cues

Use three sources, in this order: what the data dictionary or the supplier says the column is; the column name;
the values. Look at values to judge, and report only shares and counts.

| Class | Words in the name | What the values look like |
|---|---|---|
| `direct` | name, surname, first, last, email, mail, phone, mobile, tel, address, street, postcode, account, passport, licence, national or staff or customer number | two to four capitalised words; an `@`; 8 to 15 digits with spaces or dashes; a house number and street |
| `indirect` | date, born, age, sex, gender, job, role, grade, team, site, town, region, nationality, language | dates; small whole numbers; a short list of categories; place names |
| `sensitive` | health, illness, disability, absence, pay, salary, debt, grievance, complaint, score, rating, belief, union, offence | anything that would embarrass or harm the person if it were linked to them |
| `free_text` | note, comment, remark, description, reason, details, other, specify | sentences; long and nearly all different |
| `safe` | amount, quantity, category of a thing, status of a thing | describes an item, an event or a process, not a person |

A column whose name says one thing and whose values say another is classed by its values. Check every column
classed `safe` for an `@`, for long digit runs and for mostly-unique text: an "other details" column is free text
whatever it is called.

## Hard cases

- **The table's own identifier** (`order_id`, `ticket_id`). `safe` if it is a meaningless counter known only inside
  the team. `direct` if people outside can look a person up with it, or if it encodes something (initials, a date
  of birth, a site). When in doubt pseudonymise it: links between tables survive.
- **Staff, agents, authors.** The people who handled a record are people too. An `assigned_to` column is `direct`.
- **Dates of birth.** `direct` when exact. Generalise to year, or to an age band.
- **Exact dates of events.** `indirect`. With a place and a category, a day often points to one person.
- **Where a person lives or is.** Coordinates or a full postcode of a home are `direct`. Coordinates of a depot or a
  shop are `safe`. Generalise a personal place to a region, or a postcode to its first part.
- **Small places and rare values.** A village of 40 people, the only employee at a grade, a rare job title: each
  can make an `indirect` column identifying on its own. Merge rare values into "other" before keeping the column.
- **A free-text column that is needed.** `scan` removes a whole cell when it holds a value from any `direct`
  column of the table, an email shape or a phone shape. It cannot see a name that is in no column (a relative,
  a neighbour) or a description that identifies without naming ("the night manager at the east site"). If the
  text matters, a person reads a sample of 50 kept cells before it goes anywhere.
- **Flag and helper columns** made by earlier skills (`<col>__flag`): `safe`. The raw column beside a cleaned one:
  usually `drop`, keeping `<col>__clean`.
- **`_row`.** Kept by the script without being listed. It lets anyone with the raw table find the row again, so
  remove it when the table leaves the team (`export-dataset` can do that).

## Choosing the action

Start from what the purpose needs, not from what is there.

| Question | If yes |
|---|---|
| Does the analysis need this column at all? | if not, `drop` |
| Must rows about the same person still link, here or across tables? | `pseudonymise`, with the same `domain` in every table |
| Is the detail finer than the analysis uses? | `generalise` |
| Is it free text? | `drop`; `scan` only with a stated need |

Give the same `domain` (for example `person`) to every column that holds the same kind of thing in any table: the
requester's name in one table and the customer's name in another then get the same code for the same person. Give
different kinds different domains, so a site called `Morgan` and a person called `Morgan` do not share a code.

## Ways to generalise

| `how` | Does | Needs |
|---|---|---|
| `month`, `year` | `2026-03-05` to `2026-03` or `2026` | ISO dates: use the `__clean` column from `clean-dates` |
| `bands` | a number to a band: `edges` `[18, 30, 45]` gives `under 18`, `18 to under 30`, `30 to under 45`, `45+` | plain numbers: no units or currency signs |
| `lookup` | a value to its group through a reference table (`file`, `from`, `to`): a site to its region | exact matches: standardise names first |
| `prefix` | the first `length` characters: the outward part of a postcode | a fixed-format code |

`as` renames the result (`"as": "region"`), so nobody mistakes a region for a site. A value that does not fit
(a date that is not ISO, text in a number column, a place missing from the lookup) becomes blank and is counted.

Keep the interval when the analysis needs it and the dates must go: work out "days from opened to closed" as a
new column before generalising both dates to months.

## Small groups

After the plan is applied, the script counts the rows that share each combination of the `indirect` columns left
(a version of the test known as k-anonymity). A group of 1 is a person someone who knows them can recognise. The
default `k` is 5.

- For use inside the team, small groups are a caveat to record.
- Before the table goes further, generalise more (months to quarters, towns to regions) or drop a column until no
  more than a handful of rows are in small groups, then decide with the person whether to remove those rows. Count
  and report any removed rows; put them in a side file, not the bin.
- Passing the test is not the end. If everyone in a group shares the same `sensitive` value, the group reveals it
  for all of them. Look at the `sensitive` columns within the smallest groups.

## What this does not make

Pseudonymised data is still personal data wherever data-protection law says so: whoever holds the key, or enough
outside knowledge, can find the person. Calling a table "anonymous" is a claim about every way it could be linked
to other data, and a person responsible for the data makes it, not this skill.
