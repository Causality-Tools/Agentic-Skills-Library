---
name: <folder-name>
description: <Third person. What it does, in one clause> - <what makes it safe or distinctive>. Use when <the words a request would use>. Not for <the nearby job> (use <sibling-skill>).
metadata:
  category: <one of - AI Transformation, Plan & organise, Explore & profile, Structure & model, Validate, Clean, Protect privacy, Analyse, Review & assure, Report & publish, Delivery, Docs & diagrams, Bids & proposals, Marketing, Research & discovery, Governance & risk, Operate & support, Business analysis & reporting, Authoring skills>
  version: "0.1"
  origin: "New in this library"
---

# <Title>

Answers: **<the one question this skill answers>**

## When to use

<One or two sentences: the situation, in the reader's words.>

Not for: <the nearby job> (use `<sibling-skill>`); <another> (use `<sibling-skill>`).

## Needs

- <Input: which table or file, where it is, what it must already be (profiled, validated ...).>
- <What a person must say or confirm first. Ask it all in one message.>
- <Tools: Python with pandas by default. Anything else: ask before installing, and say what for.>
- <Bundled files, each with when to read or use it: `scripts/<name>.py`, `references/<topic>.md`.>

## Steps

1. **Look first.** <Read, count and report. Change nothing. Say what would change.>
2. **Draft the rules** in `config/<folder-name>.json` and ask the person to confirm them in one message.
3. **Check.** `python scripts/<name>.py --in <path> --out <folder> --config config/<folder-name>.json --check`
4. **Apply**, only after `"confirmed": true` is set by the person: the same command without `--check`.
5. **Verify.** <Counts in equal counts out; inputs unchanged; a second run gives the same result.>
6. **Reply** with <files written, counts, what was left alone and why, what a person must check>.

## Outputs

| File | Columns or contents |
|---|---|
| `<data/work/<folder-name>/<table>.csv>` | <every column, with `<col>__clean` beside any column that was cleaned> |
| `logs/changes.csv` | `when,skill,table,_row,column,old,new,rule` |
| `logs/issues.csv` | `when,skill,table,_row,column,issue,severity,suggestion,status` |

## Rules

- Never edit the input. Write new files.
- <What this skill must never do. One line each. Include the personal-data rule that applies.>
- <A value is changed only when one answer is clearly right; otherwise it is left and listed.>

## Flag and go on

- <A condition with a number: "more than 5% of rows would change".>
- <Another: "fewer than 30 rows remain", "2 or more columns could be the key".>

## Next

`<the skill that usually follows>`, <and when to choose another instead>.
