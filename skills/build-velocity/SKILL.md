---
name: build-velocity
description: Makes building with Claude quicker and steadier without lowering the standard - measures where the hours go, sizes checks to the change, stops tests growing without need, takes out wasted work, trims Claude's own time, then tracks the pace against a goal every few stories and acts on slips. Use when stories take very different times, the computer is flat out for no clear reason, every change runs every test, a build falls behind, or to set or check a velocity goal. Not for building a story (use story-delivery) or planning which tests run when (use test-strategy).
metadata:
  category: Delivery
  version: "0.8"
  origin: "New in this library"
---

# Build velocity

Answers: **Where do the hours go when Claude builds, what should change, and is the pace holding to its goal?**

## When to use

Stories of one size take very different times; the computer is flat out and nobody can say what for; a small
change sets off every check; there is more new test than new product; the end keeps moving away; or
somebody wants to know whether several Claudes at once would help. Once it is set up, step 8 runs by itself after every full check.

Not for: building a story (`story-delivery`); one red or flaky pipeline (`pipeline-failure`); planning what is tested when
(`test-strategy`); running several agents (`parallel-build`).

## Needs

- The repository's history, and the commands that check it. Claude Code's saved sessions for it, if there are any.
- What could really hurt somebody if it broke: money, safety, privacy, lost data. The owner says. It keeps its full tests.
- The owner's yes only to delete a test or a check.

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
3. **Size the checks to the change.** Where the project has a testing page, or `test-strategy` is installed, that says what runs
   when: do not write a second plan. With neither, start from this, and let the owner set how often the full one runs:

   | Size | When | What runs |
   |---|---|---|
   | Quick | While writing | This story's own tests |
   | Small | Once, for each story or each group of them | What changed and what calls it directly, and the fast rules. Never a whole package |
   | Full | When the owner says, such as at a milestone | What changed since the last one, and a smoke test. After a failure, only what failed and what the mends touch |
   | Release | At the end, or before it is given to anybody | Everything from a clean copy, and a reader who did not write it |

   Each size has a limit in minutes that does not rise as the product grows: story 250 costs no more to check than story 25.
   Whatever the owner named under *Needs* runs its full tests whenever a story goes near it.
4. **Give new tests a budget.** One test for each acceptance criterion, at the lowest level that can fail for it. Before
   adding one, look for a test that already fails for the same reason, and extend it. A bug adds one test. None for a
   case that cannot happen. Break code on purpose only on changed lines the owner named, about ten times a story.
5. **Take out the waste, then use the whole computer.** First, work done twice, or for something that did not change. Find
   what a slow test is waiting for before giving it longer. Then run parts side by side until the check gets no quicker.
   Busy processors are good when the work is needed. Hold back only if tests start to time out, or the owner asks.
   Print only what failed, and log the rest.
6. **Trim Claude's own half.** Try one effort level lower for routine stories. Keep a story to one sitting. Start a fresh
   session from a short written handover, rather than carry a long one on. Keep the project's rules short.
7. **Make the rules hold by themselves.** A rule in a page is usually followed, not always. So the check command itself knows which
   size it is and its limit, logs its minutes, and ends a full one with step 8. It never refuses to go on for want of a full one.
8. **Track it against a goal.** Copy `assets/Velocity.md` to the project's wiki or docs. The owner sets the goal and the limit,
   from step 1's figures. After every full check, add `--record <page> --left <stories to build> --found <product faults that
   only the full check found>` to the first command. It writes one row, with the hours left and how far they have slipped.
   Tests that were wrong are not product faults: say how many in the last column. `--gates <log>` keeps a gate's minutes out of
   the next story. **When several groups build at once,** use the script's second git command, `--together` and `--backlog
   <wiki>`, after every few joins. It gives the minutes for each story joined; without the backlog, bug mends may be counted.
   - **On goal:** go on. After three in a row, suggest lowering it by a tenth in the next report.
   - **Improving:** go on, and change nothing else yet.
   - **Slipping:** look at the slowest story, change one thing, and write why in the last column.
   - **Check too small:** the pace was bought with faults. Move what missed them into the small check.
9. **Change one thing at a time,** and give it five stories. Checks first, then Claude's settings, or nobody can tell which
   one helped. Undo what did not.
10. **Find the narrowest place before adding Claudes.** Compare how fast stories are built, read, joined and passed at a gate. More
    builders help only when building is the slowest. If finished work waits to be joined, mend that first (`parallel-build`).

## Outputs

- `Velocity.md`: the goal, and a row for each full check - minutes for a story (middle, average, longest), test for each
  line of product, faults found late, hours left, slippage, where it stands, and what was changed.
- The changed check command, with its own tests. The four sizes, in the project's working rules, in under ten lines.

## Rules

- Never make the pace look better by weakening a test, skipping one that fails, cutting stories smaller, or leaving work
  out of the count. Pace is always read beside the faults found late.
- Only the owner sets or moves the goal. One slow row is a question, and two running are a fault in how we work.
- Never delete a test on Claude's word alone. List it for the owner, with the test that already covers it.
- A test that passes only sometimes is a bug. Mend it. Running it again is not mending it.
- Say which figures were measured, which are estimates, and which came from somebody else's project.
- Sessions hold private text: the script prints totals only, and nothing from a session is copied out.
- What is learned goes in the project's own notes. This skill changes only through its library.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- Slipping twice running, with the cause and the change.
- The full check finds two or more faults in five stories that the small one missed. The small check is too small.
- Fewer than 10 stories can be timed. Say so, and give no trend.
- A change would leave out a check that a law, a contract or a customer asks for: keep that check.
- Test minutes for each story rose by over a fifth since the last full check: the cost is climbing with the product.
- The hours left have grown by over a fifth because stories were added. Say so in the next report.

## Next

`story-delivery`, to build with the new sizes. `references/evidence.md` says who found what, and how far to trust it.
