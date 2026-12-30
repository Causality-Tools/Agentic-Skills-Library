---
name: test-strategy
description: Decides which tests run, when and by whom, so that a build with Claude is trusted without testing the same thing over and over - counts what each check costs and catches, then gives each check one place and a limit in minutes that stays the same as the product grows. Use when testing takes longer than building, each story takes longer to test than the last, a gate keeps failing, tests fail only on a busy computer, agents repeat checks, or to plan testing for a new build. Not for pace and goals (use build-velocity) or running several agents (use parallel-build).
metadata:
  category: Delivery
  version: "0.2"
  origin: "New in this library"
---

# Test strategy

Answers: **Which tests run, when, and who runs them, so that each fault is caught once, and story 250 costs no more to test than story 25?**

## When to use

Agents spend most of their hours running tests; a gate fails, something small is mended, and all of it runs again; tests fail
only when the computer is busy; a builder, a reviewer and whoever joins the work each run the same list; or a build is
starting and nobody has said what runs when.

Not for: pace, goals and forecasts (`build-velocity`); sharing work between agents (`parallel-build`); one red pipeline
(`pipeline-failure`); building the story (`story-delivery`).

## Needs

- The project's commands for tests and checks, and how long each takes.
- Its list of faults, with how each was found. Without one, start it now: four columns in step 1.
- What could really hurt somebody if it broke. The owner says.
- The owner's yes to the plan and its limits, and to any test that would be deleted.

## Steps

1. **Count what each check costs and catches.** For every way that faults were found (the story's own tests, somebody reading,
   trying it, joining, wide runs, gates), write: hours spent, faults found, how many were serious faults in the product, and how
   many were only faults in a test. Read the serious ones that only a wide run found: they say what the cheap checks lack.
2. **Put each check in one place**, where it finds most for its time. Start from this, and move what step 1 says to move:

   | Moment | What runs | Who |
   |---|---|---|
   | **Writing** | It compiles, and this story's own tests, by name | The builder |
   | **Reading** | Somebody who did not write it reads the change. Only tests that prove or mend a fault run | A fresh reader |
   | **Group done** | Once: the newest joined work is brought in, then lint, types, the tests of what changed, and the smoke test | One agent, in that group's own copy |
   | **Joining** | It compiles, the smoke test, and the joined stories' own tests. More only where two groups changed the same thing | Whoever joins |
   | **Gate** | The tests of what this milestone changed, and the smoke test, as step 5 says | One agent, at a milestone |
   | **Final** | Everything, from nothing, on a quiet computer | One agent, at the end |

3. **Keep the cost of a story flat.** If each story adds tests and each later one runs them all, the cost of a story climbs for ever.
   - **Give each moment a limit in minutes**, set by the owner. Start from 1 for writing, 10 for a group, 5 for joining and 20 for a
     gate. The limit does not rise with the product. When a check outgrows it, choose more narrowly, make the slow tests quicker, or
     list for the owner the tests that repeat each other.
   - **Choose tests by what changed, not by package.** If one changed line picks a whole package's tests, the choice is too coarse:
     name tests by area, and run the areas changed and those that call them directly. The smoke test is all that looks at the rest until the final test.
   - **Look inside the check command.** It may run every test for one story, or refuse to go on until a full run. Change that first:
     no page can overrule it.
4. **Make a smoke test of a few minutes**: the product starts, an update runs on a database with something in it, and one person
   goes from beginning to end through the real parts. It catches what single tests cannot, long before a gate.
5. **Run a gate in two halves.**
   - **First, until it is green, in the working copy.** Run every check chosen to its end, so that one run shows all that is wrong.
     Mend all of it. Then run only what failed and what the mends touch. Never begin again from the start for one failure.
   - **Then once, from a fresh copy**, only what a fresh copy can show: it installs, builds, starts, and passes the smoke test.
     All the tests run again from nothing at the final test, or where a law, a contract or the owner asks.
6. **Put whatever goes by a real clock in a part of its own**: speed, emulators, time limits. It runs last, with nothing beside
   it. All other tests wait for the thing itself, never for a number of seconds.
7. **When a test fails, sort it before mending it.** Read it first: a busy computer also shows real faults.
   - **The product is wrong:** mend it, with one test.
   - **The test is out of date:** the story that changed the behaviour mends it. Search for tests that name what you changed.
   - **It passes alone, unchanged:** log it, go on with the gate's other parts, and mend it in the same batch.
     It counts as a fault until it is mended.
8. **Test the tests' tools only when the tools change**, and at the final test.
9. **Write the plan down in one place**, from `assets/Testing.md`, and have every other page point at it. Search the rules, the
   handover, the agents' briefs, the check command, its help and Claude's memory for the old rule, and take it out of each.
   Rules left behind come back.
10. **Look again at each gate.** Have the check command log each run's moment and minutes. Add them up, divide by the stories built
    since the last gate, and write the test minutes for each story beside the last ones. Then the rows of step 1 that moved, and one change.

## Outputs

- `Testing.md` in the project's wiki or docs: the table of moments with the project's own commands, what counts as serious, the
  smoke test, the list of what goes by a clock, the test minutes for each story at each gate, and the counts from step 1 with their date.
- The check command changed to match, with its own tests.

## Rules

- A check has one place and one owner. The same check on the same code is never run twice to be sure.
- What the owner named as able to hurt somebody has its own tests at every moment that touches it.
- Reading is not the first thing to cut. Cut what readers repeat, not what they read.
- One test for each acceptance criterion, at the lowest level that can fail for it, and one for each fault.
- Never weaken, skip or delete a test to pass a gate. List it for the owner.
- A gate that opened says what it did not run, by name. Those wait for the final test, and nobody calls them passed.
- Say what was measured, and what is a judgement. Tests that passed quietly are missing from a list of faults.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- A gate has failed twice, with what each run found and whether it was the product, a test or the computer.
- 2 or more serious product faults got past the group's run. Say which moment should have caught them.
- Test minutes for each story rose by over a fifth since the last gate, or a check went over its limit. Name the slowest part.
- The smoke test takes over 5 minutes, or one part of a gate takes over a third of its time.
- Over 1 in 5 agents ran the same wide check more than once.
- 1 or more checks that a law, a contract or a customer asks for would move or go.

## Next

`parallel-build` to share the work out; `build-velocity` to see whether the pace changed. `references/evidence.md` has the
figures behind this plan, and how far to trust them.
