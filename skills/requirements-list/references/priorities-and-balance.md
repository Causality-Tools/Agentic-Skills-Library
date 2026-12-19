# Priorities, balance and what each finding means

Read before proposing a mapping or a priority, and before explaining a finding.

## The levels

| Level | Is | Example |
|---|---|---|
| requirement | An outcome the business needs, traced to an objective | Customers can change their own bookings |
| epic | A body of work that delivers part of a requirement | Manage bookings |
| story | A piece a team finishes in a timebox, with acceptance criteria | Change the time of a booking |

Tools name these differently (feature, issue, work item, user story, product backlog item). The mapping says
which of the export's values is which. An item type the project does not use as any level is left out of the
mapping, and the check reports it.

## The four priorities, at every level

The date, the cost and the quality are fixed; the scope gives way. Priorities say what gives way first.

| Priority | Means | Test |
|---|---|---|
| Must | Without it the solution is unusable, unsafe or unlawful, or there is no point delivering on the date | "If this is not there on the date, do we still go live?" If yes, it is not a Must |
| Should | Important, and painful to leave out, but a workaround exists for a while | "Is there a way round it for now?" |
| Could | Wanted; leaving it out hurts less | The first to go when time runs short |
| Won't | Agreed out of scope this time. Kept in the list, so nobody asks again without a decision | |

A story may carry a lower priority than its requirement (a Should story under a Must requirement). A Must
story under a Could requirement is worth raising: either the story or the requirement is wrong.

## The balance

- **Musts at most about 60% of the effort** of what is planned, over the whole list and in each timebox. The
  rest is the room that absorbs a slip without missing a Must.
- **Coulds about 20%**: the contingency that gives way first.
- Shares count stories that have an effort and a priority other than Won't. A Must with no effort counts as
  nothing, which flatters the balance: the check reports it.

When Musts pass 60%, propose the Musts that could become Shoulds, with the reason from the test above, and let
the person who sets priority decide. Never move priorities to fix the number.

## What each finding means

| Rule | Means | Who acts |
|---|---|---|
| `level` | An item type the mapping does not place | The analyst, with the person who confirmed the mapping |
| `priority` | No priority, or one that is not Must, Should, Could or Won't | The person who sets priority |
| `parent` | The parent is not in the export (closed, moved or exported apart) | The backlog's owner |
| `acceptance` | A story with no acceptance criteria: it cannot be shown done | The backlog's owner, with a business representative |
| `effort` | A Must with no effort: the balance is understated | The team that sizes stories |
| `objective` | A requirement with no objective, or an objective with no requirement | The sponsor or business lead |
| `no-stories` | A requirement with no work behind it (Won't is exempt) | The backlog's owner (`backlog-shaping`) |
| `balance` | Musts over 60% of effort (blocker), or Coulds under 20% (note) | The person who sets priority |
| `code` | Built in the backlog, but no saved commit names it (note) | The team: a commit, or the item's state, is wrong |
| `unagreed` | A priority changed since the last baseline with no named agreement | The person who sets priority |
| `removed` | An item in the last baseline is gone (note) | The analyst records who agreed it |

A priority change counts as agreed when a line of `analysis/decisions.md`, or a row of
`project/log/decisions.csv` with a real name in `decided_by`, names the item (`#113` for a numbered id).

## Mapping, by tool

| Tool | Type | Priority | Effort | Timebox |
|---|---|---|---|---|
| Azure DevOps | Work Item Type | a custom field, or Priority 1 to 4 mapped | Story Points or Effort | Iteration Path |
| Jira | Issue Type | a custom field, or Priority mapped | Story point estimate | Sprint |
| GitHub Projects | a Type or Level field | a single-select field | a number field | Iteration |

A numeric priority (1 to 4) is mapped only on the person's word: never assume 1 means Must.

## Wording a change in the report

"Booking email moved from Could to Should (agreed by Cara Sample, 10 Dec)." The from, the to, the name and the
date. Never "re-prioritised following discussions".
