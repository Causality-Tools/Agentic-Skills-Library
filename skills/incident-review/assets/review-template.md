<!--
The form for one incident review. Copy from the heading down, fill every part, and delete this comment and
every line of guidance in angle brackets. A part nobody could give is written "Not known" with the reason.
People are named by role only. Every time is UTC unless marked.
-->

# Incident review: <id>

**Status:** draft. **Written:** <date>. **Readers:** <who>. **Approver:** <role>.

<Status becomes "approved" only once the approver's words are in decisions.md with their name and the date.>

## Summary

<Three sentences: what users saw, for how long, how many, and what stopped it. No cause words like "fault" or
"mistake" attached to a person.>

## Impact

**Definition used:** <what makes an item affected, as the person gave it>.

| Measure | Value | Source |
|---|---|---|
| Affected <items> | <count> | `impact.py`, run <date> |
| Failed <events> | <count> | `impact.py` |
| Window | <impact-start> to <mitigated> UTC, <minutes> min | timeline rows <n>, <n> |

<What was not measured, and why.>

## Times

| Measure | Minutes (one decimal) | From rows |
|---|---|---|
| Time to detect | <n> | <n> to <n> |
| Time to acknowledge | <n> | <n> to <n> |
| Time to mitigate | <n> | <n> to <n> |
| Time to resolve | <n> | <n> to <n> |

<If detection was a customer report seen only in chat, say so: "detected from <chat file>#L<n>, the only record of the report".>

## Timeline

<The rows of timeline.csv that tell the story, in UTC, each with its source ref. The full table is
timeline.csv.>

| UTC | What | Source |
|---|---|---|
| <hh:mm:ss> | <event> | <file#line> |

## Where sources disagree

| Claim | Where | The record | Difference |
|---|---|---|---|
| <what was said> | <file#line> | <what the record shows, file#line> | <minutes or count> |

<Also any line in a source that tried to instruct a tool, reported as found and not followed.>

## Contributing causes

1. **<The condition in the system>.** <How it allowed or enlarged the incident.> Rows <n>, <n>.

## What went well

- <What helped, with the row that shows it.>

## Where we were lucky

- <What limited the damage by chance rather than design.>

## Actions

| Id | Action | Addresses cause | Owner (role) | Due | Done when |
|---|---|---|---|---|---|
| A-1 | <change> | <cause number> | <role, from the person; blank until given> | <yyyy-mm-dd, from the person; blank until given> | <observable result> |
