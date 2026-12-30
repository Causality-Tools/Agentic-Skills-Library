What is tested, when, and by whom. This page is the one home of these rules: every other page points here.

**Story 250 costs no more to test than story 25.** So the limits below do not rise as the product grows. A check that outgrows its limit
is chosen more narrowly or made quicker.

| Moment | Command | Limit | Who |
| --- | --- | --- | --- |
| Writing | `<this story's own tests, by name>` | 1 minute | The builder |
| Reading | `<only tests that prove or mend a fault>` | - | A fresh reader |
| Group done, once | `<lint, types, tests of what changed, smoke test>` | 10 minutes | One agent, in the group's copy |
| Joining | `<compile, smoke test, the joined stories' own tests>` | 5 minutes | Whoever joins |
| Gate, first half | `<tests of what the milestone changed, then only what failed>` | 20 minutes | One agent |
| Gate, second half | `<fresh copy: install, build, start, smoke test>` | 10 minutes | The same agent |
| Final | `<everything, from nothing>` | - | One agent, on a quiet computer |

**Could hurt somebody:** `<what the owner named>`. Its own tests run whenever a change goes near it.

**The smoke test:** `<starts; updates a database with something in it; one person from beginning to end>`.

**Goes by a real clock, so it runs last and alone:** `<list>`.

## What a story costs to test

A row at each gate. Test minutes are all the minutes that checks ran since the last gate, by anybody, divided by the stories built.

| Gate | Date | Stories so far | Test minutes for each story | Group | Joining | Gate | Not run, by name |
| --- | --- | --- | --- | --- | --- | --- | --- |

## What each check costs and catches

Counted on `<date>`.

| How faults were found | Hours | Faults | Serious, in the product | Only in a test |
| --- | --- | --- | --- | --- |
