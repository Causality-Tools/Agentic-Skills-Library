What is tested, when, and by whom. This page is the one home of these rules: every other page points here.

| Moment | Command | Longest it should take | Who |
| --- | --- | --- | --- |
| Writing | `<this story's own tests, by name>` | 1 minute | The builder |
| Reading | `<only tests that prove or mend a fault>` | - | A fresh reader |
| Group done, once | `<lint, types, tests of what changed, smoke test>` | 15 minutes | One agent, in the group's copy |
| Joining | `<compile, smoke test>` | 5 minutes | Whoever joins |
| Gate, first half | `<every check, then only what failed>` | 45 minutes | One agent |
| Gate, second half | `<fresh copy: install, build, start, smoke test>` | 10 minutes | The same agent |
| Final | `<everything, from nothing>` | - | One agent, on a quiet computer |

**Could hurt somebody:** `<what the owner named>`. Its own tests run whenever a change goes near it.

**The smoke test:** `<starts; updates a database with something in it; one person from beginning to end>`.

**Goes by a real clock, so it runs last and alone:** `<list>`.

## What each check costs and catches

Counted on `<date>`.

| How faults were found | Hours | Faults | Serious, in the product | Only in a test |
| --- | --- | --- | --- | --- |
