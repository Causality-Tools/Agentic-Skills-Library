---
name: build-velocity
description: Makes building with Claude quicker and steadier without lowering the standard - measures where the hours go, sizes checks to the change, stops tests growing without need, takes out wasted work, trims Claude's own time, then tracks the pace against a goal every few stories and acts on slips. Use when stories take very different times, the computer is flat out for no clear reason, every change runs every test, a build falls behind, or to set or check a velocity goal. Not for building a story (use story-delivery) or finding why one pipeline run failed (use pipeline-failure).
metadata:
  category: Delivery
  version: "0.3"
  origin: "New in this library"
---

# Build velocity

Answers: **Where do the hours go when Claude builds, what should change, and is the pace holding to its goal?**

## When to use

Stories of one size take very different times; the computer is flat out and nobody can say what for; a small
change sets off every check; there is more new test than new product; the end keeps moving away; or
somebody wants to run several Claudes at once. Once it is set up, step 8 runs by itself after every full check.

Not for: building a story (`story-delivery`); one red or flaky pipeline (`pipeline-failure`).

## Needs

- The repository's history, and the commands that check it. Claude Code's saved sessions for it, if there are any.
- What could really hurt somebody if it broke: money, safety, privacy, lost data. The owner says. It keeps its full tests.
- The owner's yes only to delete a test or a check. The build goes on meanwhile, with the test still there.

## Steps

1. **Measure before changing or defending anything.** From the project's folder:

   ```
   git log --reverse --no-merges --numstat --format='@%ct %h %s' | python3 -I <skill>/scripts/measure.py --commits -
   python3 -I <skill>/scripts/measure.py --session ~/.claude/projects/<project>/<session>.jsonl
   ```

   It gives minutes for each story, lines of test for each line of product as time went on, and how the hours split between
   tools and Claude. Then change one line in one file and list what the usual check runs. Time each part of it: how long you
   wait, and how much processor time it takes.
2. **Show the owner the causes, longest first**, each with its hours and one change. Look at the slowest stories before the
   average: a steady pace comes from losing the worst ones. `references/levers.md` has the changes, and the sign for each.
3. **Size the checks to the change**, with the commands that the project already has:

   | Size | When | What runs |
   |---|---|---|
   | Quick | While writing | This story's own tests |
   | Small | Once, before each commit | What changed and what depends on it, and the fast rules. Aim for about a minute |
   | Full | Every five stories, and before a push | Every test and check |
   | Release | At each milestone | Everything from a clean copy, and a reader who did not write it |

   Whatever the owner named under *Needs* runs its full tests in the small check too, whenever a story goes near it.
4. **Give new tests a budget.** One test for each acceptance criterion, at the lowest level that can fail for it. Before
   adding one, look for a test that already fails for the same reason, and extend it. A bug adds one test. None for a
   case that cannot happen. Break code on purpose only on changed lines the owner named, about ten times a story.
5. **Take out the waste, then use the whole computer.** First, work done twice, or for something that did not change. Find
   what a slow test is waiting for before giving it longer. Then run parts side by side until the check gets no quicker.
   Busy processors are good when the work is needed. Hold back only if tests start to time out, or the owner asks.
   Print only what failed, and log the rest.
6. **Trim Claude's own half.** Try one effort level lower for routine stories. Keep a story to one sitting. Start a fresh
   session from a short written handover, rather than carry a long one on. Keep the project's rules short.
7. **Make the rules hold by themselves.** A rule in a page is usually followed, not always. So the check command itself
   runs the full check at the fifth story, and ends it with step 8. It never holds up the next story.
8. **Track it against a goal.** Copy `assets/Velocity.md` to the project's wiki or docs. The owner sets the goal and the limit,
   from step 1's figures. The build never waits for a row, a goal or an answer. After every full check, add `--record <page> --left <stories to build> --found <faults that only
   the full check found>` to the first command. It writes one row, with the hours left and how far they have slipped.
   - **On goal:** go on. After three in a row, suggest lowering it by a tenth in the next report.
   - **Improving:** go on, and change nothing else yet.
   - **Slipping:** look at the slowest story, change one thing, write why in the last column, and go straight on to the next story.
   - **Check too small:** the pace was bought with faults. Move what missed them into the small check, and go on.
9. **Change one thing at a time,** and give it five stories. Checks first, then Claude's settings, or nobody can tell which
   one helped. Undo what did not.
10. **Run several Claudes last**, once the times hold: two, in parts of the code that do not meet.

## Outputs

- `Velocity.md`: the goal, and a row for each full check - minutes for a story (middle, average, longest), test for each
  line of product, faults found late, hours left, slippage, where it stands, and what was changed.
- The changed check command, with its own tests. The four sizes, in the project's working rules, in under ten lines.

## Rules

- Never make the pace look better by weakening a test, skipping one that fails, cutting stories smaller, or leaving work
  out of the count. Pace is always read beside the faults found late.
- Only the owner sets or moves the goal. One slow row is a question, and two running are a fault in how we work.
- Never delete a test on Claude's word alone. List it for the owner, with the test that already covers it, and go on.
- A test that passes only sometimes is a bug. Mend it. Running it again is not mending it.
- Say which figures were measured, which are estimates, and which came from somebody else's project.
- Sessions hold private text: the script prints totals only, and nothing from a session is copied out.
- What is learned goes in the project's own notes. This skill changes only through its library.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- Slipping, however many times running: the cause and the change go in the row, and building goes on in the same turn.
- The full check finds two or more faults in five stories that the small one missed. The small check is too small.
- Fewer than 10 stories can be timed. Say so, and give no trend.
- A change would leave out a check that a law, a contract or a customer asks for: keep that check.
- The hours left have grown by over a fifth because stories were added. Say so in the next report.

## Next

`story-delivery`, to build with the new sizes. `references/evidence.md` says who found what, and how far to trust it.
