# Readiness summary: <dataset>

**Verdict: READY / READY WITH CAVEATS / NOT READY** for: <the questions in the brief, or "analysis">.

Written <date> from `logs/` and the stage outputs. Counts, column names and row keys only.
<If any stage was skipped, say here, first: "Partly cleaned: <stages> did not run.">

## Inputs

| File | Format | Rows | Unchanged since intake |
|---|---|---|---|
| `data/raw/<file>` | | | yes / NO |

As-of date: <date, or "not known: date checks were weaker">.

## Stages

| Stage | Status | Approved by | Rows in | Removed | Rows out | Cells changed | Issues left open |
|---|---|---|---|---|---|---|---|
| `data-intake` | | | | | | | |

Rows in minus removed equals rows out at every stage: yes / NO, at <stage>.

## What changed

| Table | Rule | Cells changed | Share of rows | Skill |
|---|---|---|---|---|

Every change is in `logs/changes.csv`; every removed row is in <side file>.

## What is still open

| Severity | Count | What | Where |
|---|---|---|---|
| blocker | | | |
| major | | | |
| minor | | | |

Findings from the profile whose stage was skipped: <count, by skill>.

## Decisions and caveats

<The lines of `logs/decisions.md` for this run, with who decided.>

## Before the data is used, a person should

1. <the most important thing to check, with the `_row` keys or file to look at>
2.

## Not checked

<What no stage looked at, and why.>

## Where things are

- Ready tables: `data/ready/`
- Dictionary and model: <paths>
- Logs: `logs/changes.csv`, `logs/issues.csv`, `logs/decisions.md`, `logs/run.json`, `logs/inputs.json`
- Keys and lookups, if any: `private/` (never shared)
