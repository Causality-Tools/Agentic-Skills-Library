---
name: data-validate
description: Checks tables against the data dictionary and agreed rules without changing anything - required values, types, allowed values, ranges, unique keys, date order, rules across columns and across tables - with a severity per finding, passing checks listed apart, and a ready or not-ready verdict with the rule that decided it. Use when asked to validate, quality-check or sign off data, before analysis or hand-over, or after cleaning. Not for a first look at unknown data (use data-profile), fixing what is found (use the clean skills) or checking that files open (use data-intake).
metadata:
  category: Validate
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B data-validation, dq-date-flags, semantic-check; Team A input-validation"
---

# Data validate

Answers: **do these tables meet the dictionary and the agreed rules, and are they ready to analyse?**

## When to use

- Before analysis, reporting or hand-over, as the gate.
- After cleaning, to prove the cleaning worked and nothing else broke.
- Before cleaning, to size the problem against rules already agreed.

Not for: exploring data nobody has described (`data-profile`); changing anything (the clean skills,
`find-duplicates`); file formats and fingerprints (`data-intake`); judging an analysis (`result-review`).

## Needs

- Tables as CSV in one folder: the latest stage under `data/work/` (after `protect-personal-data`, its folder;
  the reference says how to record what it dropped, and how to declare a date it made coarser under
  `coarsened` so that it is still checked to the month or year). A column with a `<col>__clean` version is
  checked on that.
- `config/dictionary.json` from `schema-map`. Without one, write it first.
- `config/data-model.json` if there is one: each key becomes a `unique` rule, each link an `in_table` rule
  (unless the dictionary's `allowed` already names that parent column).
- The date the data was extracted (`as_of`), and what the person knows about limits and order.
- Python with pandas.
- Run from the project folder. `scripts/` and `assets/` are in this skill's folder; every other path is in the project.
- A person who confirms the rules and decides what blocks readiness.

## Steps

1. **Draft `config/data-validate.json`** from `assets/validate.template.json`. The dictionary already gives, per
   column: present, required, placeholder, type, and allowed values. Add rules for the rest. Read
   [references/rules.md](references/rules.md) for each rule kind, the severity guide and how to write rules that
   span columns or tables.
2. **Cover everything.** Every column gets every check that applies to its type, or an entry under `skip` with
   a reason a reviewer would accept. A number or date needs a `range`; an identifier a `pattern`; a table a
   `unique` rule. "Not needed" is not a reason.
3. **Ask once.** In one message: the limits you propose and where each came from, each rule across columns and
   its known exceptions, the severity of each, `as_of`, and whether `major` findings should also block
   (`not_ready_on`). Wait for the answers.
4. **Dry run.** `python scripts/validate.py --in <stage folder> --out outputs/data-validate --check`
   This writes the reports but not the log. Close every gap. Look hard at any rule failing on more than half
   its rows: the rule is probably wrong, not the data.
5. **Confirm.** Show the rules and the dry-run counts. The person sets `"confirmed": true` with their name in
   `confirmed_by`. A yes given in words is recorded, never inferred: `data-project-layout`'s
   `scripts/record_confirmation.py --config config/data-validate.json --by "<name>" --words "<their exact words>"`
   sets the flag and writes `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
6. **Run** the same command without `--check`.
7. **Report** from `validation.json` and `checks.csv`, never from memory: the verdict and its reasons; open
   findings by severity and table; rows with any finding out of rows checked; the passing checks, apart; what
   could not be checked and why; which skill takes each kind of finding.
8. **After fixes upstream, run again.** A person may accept a finding by setting its `status` to `accepted` in
   `logs/issues.csv`, with a dated line in `logs/decisions.md`. Accepted findings stop blocking and stay
   listed. A finding marked `fixed` that is still found is reopened.

## Outputs

- `config/data-validate.json`: the rules, the skips with their reasons, `as_of`, `not_ready_on`.
- `outputs/data-validate/checks.csv`: one line per check that applies, passing ones included:
  `table, column, check, rule, expected, rows_checked, rows_failed, result, severity, note`. `result` is `pass`,
  `fail`, `skipped` (with the reason) or `gap`.
- `outputs/data-validate/validation.json`: `verdict` (`ready` or `not ready`), `reasons`, `decided_by` (the rule
  in words), check counts, open findings by severity, findings accepted, rows with open findings per table,
  each input's row count and SHA-256, and `inputs_unchanged`.
- `logs/issues.csv`: one line per failing row, by `_row`, with severity and the skill that fixes it. A repeated
  key is one line with its counts: `find-duplicates` owns the list of rows (its `--check`, with those columns
  as the key). Passing checks never go here and
  never count as findings.

## Rules

- Read-only. It never fixes, fills, drops or reorders, and it proves the inputs unchanged by their SHA-256.
- Never loosen a rule, add a skip or lower a severity to reach `ready`. Change a rule only when it is wrong, and
  say why in `logs/decisions.md`.
- The verdict is: rules confirmed, no gaps, and no open finding at a severity in `not_ready_on`. Nothing else.
- `ready` is not "clean". Open `major` and `minor` findings travel with the data as caveats; state them.
- The script gives the verdict; a person gives approval. Do not copy tables to `data/ready/` on your own.
- Findings name rows by `_row` and never carry values.
- A plausible exception is not an error. If a rule has known exceptions, give it a lower severity and say so in
  its `why`, or do not write it.
- Never set `"confirmed": true` on your own judgement: only the person's edit, or their yes recorded in their words. Never set `accepted` yourself.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- Any `gap`, or the rules are not confirmed.
- A rule fails on more than 50% of the rows it checked.
- More than 20% of a table's rows carry an open finding.
- A check could not run on more than 10% of rows because values were blank or not valid (the note says how many).
- `inputs_unchanged` is false.
- No `as_of` date is known and a date rule needs one.

## Next

`not ready`: the skill named beside each finding (`clean-dates`, `clean-values`, `clean-locations`,
`find-duplicates`, or `schema-map` and `data-model` when the dictionary or model is wrong), then validate again.
`ready`: the person approves and the tables are copied to `data/ready/` (by `data-pipeline`, or when the person
asks); then `summarise-data` and the other analysis skills, or `export-dataset`.
