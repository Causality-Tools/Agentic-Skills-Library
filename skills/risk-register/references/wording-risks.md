# Wording risks, issues, assumptions and dependencies

Read before writing or rewording a line of the register, and before writing the history.

## Cause, event, effect

A risk is one sentence in three parts:

> Because **<cause: a fact today>**, there is a chance that **<event: something uncertain that may happen>**,
> which would **<effect: a change to an objective - date, cost, quality, safety, reputation, a legal duty>**.

In the register the three parts go in `cause`, `event` and `effect`; `title` is a short name for the event.

| Part | Test | Fault to look for |
|---|---|---|
| cause | True now, and someone could check it today | An uncertain thing ("the supplier may leave") is an event, not a cause |
| event | Might happen, might not; one thing | Two events joined by "and" are two risks |
| effect | Says what objective suffers, and if possible how much | Words that explain why ("because", "due to", "lack of", "as the") belong in the cause |

An effect that reads as a reason is the most common fault: "effect: because only one engineer knows the
interface" is a cause. Move it, and ask what would actually suffer ("the release slips by up to a month").

Vague words to replace: "lack of resources" (which, how short, from when), "issues with", "problems", "may impact
the project" (which objective, how much), "monitor closely" as a mitigation (what action, by whom, by when).

## The other kinds

| Kind | It is | Words |
|---|---|---|
| issue | Something that has happened and needs action | `event` what happened; `effect` what it is doing to an objective; `cause` if known. Likelihood is the top of the scale |
| assumption | Something taken as true that has not been checked | `event` the assumption; `effect` what follows if it is false; likelihood is the chance it is false |
| dependency | Something the project needs from outside it | `event` what is needed, from whom, by when; `effect` what follows if it is late |

A risk that happens is closed (`became issue I-0nn`) and opened again as an issue: the history stays readable.

## Rating

Rate with the scale's words open, not from memory. Likelihood and impact are rated for what would happen with
the mitigations already done, not those planned. Say which objective the impact is rated on. If two people
rate it differently, record both in the history reason and let the register's owner choose.

A score that moves needs a reason a person could check: a mitigation done, a date passed, new information. "Re-
assessed" is not a reason.

## Response and mitigations

- `reduce`: actions that make the event less likely or the effect smaller.
- `avoid`: change the plan so the event cannot happen.
- `transfer`: move the effect to another party, by contract or insurance; the risk is still recorded.
- `accept`: no action; the reason and who accepted it go in the history, and, if it matters, in a decision.

Each action names a role, a due date and what done looks like. An action past its due date and still open is
overdue, and is listed in the review note with its owner.

## Closing

Close a risk when its event can no longer happen (the date passed, the cause went away), when it happened (it
becomes an issue), or when it was merged into another. Write which in `closed_reason`. Never delete a row: a
register that loses its closed risks cannot show what was learnt.

## The history

`risk-history.csv` is only ever added to: no line is edited, moved or removed. One line per field changed.

| Change | `field` | `old` / `new` |
|---|---|---|
| A new row | `score` | blank / the score; reason `raised` |
| Any column of the register | the column's name | the value before / after |
| A new action | `action` | blank / its id (`M-011`) |
| A column of an action | `M-0nn.<column>` (`M-002.due`) | before / after |
| A deleted row put back | `restored` | blank / `closed` |
| A reason for an earlier line that had none | `reason` | `line <n>`, its line number in the file with the header as line 1 / blank |

- `when` is the day the line is written. A change made earlier with no line gets its line now, with the
  reason the owner gives and today's date; `old` is what the history last showed, or blank.
- `by` is the role that gave the reason. A person's name is never copied in: write `[a name]` in its place.
- "Re-assessed", "updated" or "per review" is not a reason.

The script compares the register with the last line for `score`, `likelihood`, `impact`, `owner`, `status` and
`response`, and treats a line with no reason as answered once a later `reason` line points to it.
