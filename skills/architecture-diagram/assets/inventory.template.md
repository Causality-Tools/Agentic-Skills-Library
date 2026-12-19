# Inventory for <name of the diagram>

The list the picture is drawn from. Every row has proof a person can open. Nothing is drawn until the last
section is filled in by a person.

## Scope

| | |
|---|---|
| System | <the system, in a few words> |
| Level | <1 surroundings / 2 main parts / 3 inside the part named ...> |
| Readers | <who will read the picture, and what they need from it> |
| Read at | <commit, or date and branch, of each repository read> |
| Not read | <generated code, vendored packages, private configuration ...> |
| Planned things shown | <yes, dashed / no> |

## Boxes

`status` is `exists` or `planned`. `proof` is a path and line (or a named setting in a file), or a page
and heading, relative to the repository. Code or configuration for `exists`; a doc, backlog or decision
is enough only for `planned`.

| id | label | what it does | status | proof |
|---|---|---|---|---|
| <web> | <Web app> | <shows the pages and forms> | exists | <`web/package.json:3`, `web/src/main.ts:1`> |
| <search> | <Search index> | <finds free rooms by date> | planned | <`docs/decisions.md#search`> |

## Arrows

From the one that starts the exchange to the one that answers. Proof is at the starting end.

| from | to | what passes | status | proof |
|---|---|---|---|---|
| <web> | <api> | <asks for bookings> | exists | <`web/src/api-client.ts:12`> |

## Left out

Expected, asked for or named in a doc, but not proved.

| item | why it is left out | where looked |
|---|---|---|
| <a cache between the API and the database> | <named in one doc, no code or setting found> | <`api/`, `deploy/`> |

## Questions for the person

1. <a doubt, as a question with a recommendation>

## Confirmed

Filled in only from what a person said.

| who | when | their words |
|---|---|---|
| | | |

## After drawing

| | in the inventory | in the picture |
|---|---|---|
| Boxes | | |
| Arrows | | |
| Planned (dashed) | | |
