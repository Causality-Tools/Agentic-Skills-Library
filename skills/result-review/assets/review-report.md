# Review of <title of the result>

| | |
|---|---|
| Result reviewed | <file or page, with date and SHA-256 of each file> |
| Produced by | <team or role> |
| Reviewed by | <who drafted this review; say if drafted by Claude> |
| Review date | <YYYY-MM-DD> |
| Review round | <1, 2, ...> |
| Scope | <whole result, or which parts> |
| Brief | <the brief's file, or "no brief: the question the result itself states was used"> |
| Signer | <the person named to sign, or "no signer named"> |

## Verdict

**<ready | ready with caveats | not ready>**

<The verdict is the first that applies: `not ready` by the list in the skill's Rules; `ready with caveats` when
a major finding is open, a caveat is needed, part was not checked, or there is no brief or no signer; else `ready`.>

<Three or four sentences for the person deciding: what the result says, what it rests on, how uncertain it is,
and why the verdict is what it is.>

Caveats that must travel with the result (for `ready with caveats`), or what must change (for `not ready`):

1. <...>

## 1. Question and headline claims

Question the result is meant to answer, and the decision it serves: <...>

| # | Claim, word for word | Value (interval) | Unit | Who or what is counted | Period | Source table |
|---|---|---|---|---|---|---|
| 1 | | | | | | |

Does the result answer the question as asked? <yes / partly / no, and the gap>

## 2. Crude check

Agreement was defined before recomputing as: <...>

| # | Reported | Crude route, in words | Crude range | Bias of the crude route | Agrees |
|---|---|---|---|---|---|
| 1 | | | | | |

The numbers behind each crude figure, so that a reader can redo them by hand:

<small table or two lines of arithmetic per claim>

Where they disagree, the reason found: <... or "none found">

## 3. Trace

| Number as quoted | Where quoted | Table and column | Command, from `commands.json` | Input table | Matches |
|---|---|---|---|---|---|
| | | | | | |

Rows: <raw> received, <removed> removed with a reason on file, <analysed> analysed. Reconciles: <yes / no>.
Numbers quoted more than once agree: <yes / no, where>. Parts add up to totals: <yes / no, where>.

## 4. Denominator and period

- Base of each rate: <who is in, who is out, why>
- Latest periods complete when counted: <yes / no; how handled>
- Change of definition, form or source inside the period: <none found / what and when>

## 5. Assumptions

| Assumption | Source | Tested | Plausible other value | Changes the conclusion |
|---|---|---|---|---|
| | | | | |

## 6. Uncertainty

- Every estimate has an interval or a stated reason: <yes / no, which>
- Kind of interval and the unit resampled: <...>
- What the intervals leave out: <...>
- Method tested on data with a known answer: <yes, with result / no>
- Where the decision threshold sits against the interval: <...>

## 7. Usual failures

| Failure | Checked / found / not applicable | Evidence |
|---|---|---|
| Double counting | | |
| Wrong or shifting denominator | | |
| Survivor selection | | |
| Incomplete recent periods | | |
| Small numbers | | |
| Changed definition or measurement | | |
| Changed mix between groups | | |
| Extreme groups drifting back | | |
| Chosen after looking | | |
| Tested on the data it was fitted to | | |
| Average of averages | | |
| Units, dates and boundaries | | |
| Missing read as zero or as no | | |
| Cause claimed from a comparison | | |
| Beyond the data | | |
| Interval misread or missing | | |
| One value drives it | | |
| Chart misleads | | |
| Stale or hand-typed numbers | | |

## 8. Rerun

- Command rerun, from `commands.json`: <which table, into which folder>
- Same inputs, same output: <yes / no / could not run>
- Output moves when the input is changed on purpose: <what was changed, what moved>

## 9. Findings

| # | Severity | Where | Finding | Evidence | Asked of the author | Status |
|---|---|---|---|---|---|---|
| 1 | <blocker / major / minor> | | | | | open |

## 10. What would show this result wrong

<The observation, and when it will be available.>

## 11. Not checked

<What this review did not cover, and why.>

## Sign-off

This review is a draft until a person signs it.

| | Name | Date |
|---|---|---|
| Verdict accepted by | | |
| Author's reply received | | |
