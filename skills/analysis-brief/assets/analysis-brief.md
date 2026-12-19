# Analysis brief: <short title>

Drafted <YYYY-MM-DD> from `<path of the request file>`. Nothing here is agreed until the sign-off line is filled.

## 1. Request

| | |
|---|---|
| Asked by | <role or team> |
| Decision it serves | <what will be decided or done with the answer> |
| Needed by | <date> |
| Data covers | <first day> to <last day> (as of <date the data was taken>), or "not yet seen" |
| Dates that matter | <for example the day a change was made> |

## 2. Requirements

Exact words, with the lines of the request they are on. Types: input, process, output, constraint, target, context.

| Id | Type | Requirement, in one sentence | Lines | Exact words |
|---|---|---|---|---|
| R1 | output | | 12-13 | "…" |
| R2 | target | The result must reproduce <figure> | 20 | "…" |

## 3. Questions

Types: describe, compare, predict, prepare.

### Q1 (<type>): <the question in one sentence>

| Part | Answer |
|---|---|
| Who or what | <unit counted; filters; place> |
| Compared with | <group, period or target; or "nothing" and why> |
| Measure | <count, share, rate, ratio, duration, change> |
| Numerator | <what is counted on top> |
| Denominator | <out of what; for a duration or average, over which items, and how unfinished ones count; or "none: a plain count"> |
| Unit and scale | <for example % of orders, days, per 1,000 customers per month> |
| Period | <start> to <end>; horizon <end of projection, predict only> |
| Decision and precision | <what the answer changes; how close it must be to be useful> |
| Data needed | <table.column for each part; or "not yet checked"> |
| Serves | R1, R2 |

### Q2 (<type>): …

## 4. Assumptions register

Every figure or belief the work leans on that the data cannot supply. One row each.

| Id | Assumption | Value | Plausible range | Source | Kind | Used by | If it is wrong | Handling | Status |
|---|---|---|---|---|---|---|---|---|---|
| A1 | <for example: share of returns never recorded> | 5% | 2% to 10% | <title, year, where; or "not found"> | from a source | Q1 | <which answer moves, and which way> | tested over the range | open |
| A2 | | | | <who said it, when> | judgement | Q2 | | stated as a limit | open |

Kind: from a source, from the data, judgement. Handling: tested over the range, stated as a limit, to be measured.
A source marked "single source" has no second, independent confirmation.

## 5. Out of scope

| Requirement | Reason |
|---|---|
| R7 | <why no question serves it> |

## 6. Done looks like

- **Deliverables**: <files, their form, where they go>
- **For**: <who reads them>
- **By**: <date>
- **Must match**: <each target figure, and how close>
- **Will not be done**: <what the reader might expect and will not get>
- **Review**: <who reviews the result before it is used>

## 7. Open questions for the person

1. <question>: <the options, and what each would change>

## 8. Sign-off

Signed off by: ______________________  on: ____________

(A person fills this line. Until then the brief is a draft and no analysis starts.)

## 9. Changes after sign-off

| Date | Change | Agreed by |
|---|---|---|

## 10. The request as received

<Only when the request was typed, not a file: its words, unchanged, with line numbers.>

---

Checks before asking for sign-off (delete this list from the final brief):

- [ ] Every requirement is served by a question or listed out of scope with a reason.
- [ ] Every "exact words" cell is word for word what the cited lines say.
- [ ] Every question has a unit counted, a measure, and a numerator and denominator (or "a plain count").
- [ ] Every compare question names its comparison; every predict question has a horizon after the data ends.
- [ ] Every period lies inside what the data covers.
- [ ] Every table and column named exists; nothing is named from memory.
- [ ] No two questions are the same question.
- [ ] Every assumption has a value, a range, a source or "judgement", and a handling.
- [ ] Every cited source was opened; none is invented.
- [ ] No value from the data about a person appears anywhere in the brief.
