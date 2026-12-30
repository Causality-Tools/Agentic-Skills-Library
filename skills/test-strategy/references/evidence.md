# The figures behind the plan

Read this when somebody asks why, or before moving a check. Most of it is **one project**: a large product (about 200,000 lines,
and 108,000 of tests) built by one main Claude with up to a dozen builders at once, on one computer, over five days in December
2026. It shows where to look. Count your own before trusting it.

## What found the faults

583 faults were logged with how each was found. "Serious" is one that could hurt somebody, or that said something untrue. The
sorting was by the words in the log, so take each figure as near, not exact.

| How it was found | Faults | Serious, in the product |
|---|---|---|
| Somebody who did not write it, reading | 252 | 195 |
| The story's own tests, or while building it | 133 | 82 |
| Joining finished work | 51 | 30 |
| Looking at it or trying it | 40 | 28 |
| Small, wide, full and gate checks together | 84 | 12 |
| Anything else | 23 | 13 |

- About two in three of the 84 were faults in a test, not the product.
- Of the 12, a smoke test would have shown two, and perhaps a third: a container that would not start, an update that failed on a
  database with something in it, and a page that waited for ever. Several were noticed only because a test failed once, on a busy
  computer, and somebody read why.
- **What this does not show.** A list of faults leaves out every mistake that a test caught within a minute, and every one that was
  not made because a test was there. It is a reason to run wide checks less often, never to have fewer safety tests.

## What the hours went on

- About 70% of agents' time was running or waiting for tests and builds, for builders and readers alike.
- Repeats of a wide check within one story took about 16% of builders' time. Readers repeated the same list, and it found two faults.
- One agent joined all the work, one story at a time. It took about 19 minutes a story, 12 to 15 of them compiling and testing what
  the builder had tested. A finished story waited nearly three hours. That was the narrowest place in the whole build.
- One gate was begun from the start four times in an afternoon, 30 to 42 minutes a time. The parts that failed were a few tests each
  time. Many had failed only because of the busy computer.
- **The cost of a story climbed with the product.** The check for one story ran every test in the main language, and after five stories
  it refused to go on until everything had run. The checks in each gate took 7 minutes at first, then 9, 17, 18 and 24. The last two
  gates took 42 and 59 minutes in all. One story's join ran all 554 tests of the largest part. Rules on a page had not changed this,
  because it was written in the check command.
- Tests of the checking tools grew to be the longest part that did not go by a clock: 10 minutes at each gate.

## What others say

| Source | What it says | How far to trust it |
|---|---|---|
| [Google, continuous testing](https://research.google/pubs/taming-google-scale-continuous-testing/), 2017 | Few tests ever fail, and those that do are generally closer to the code they test | Large study of one company |
| [Computational resources and flaky tests](https://arxiv.org/abs/2310.12132), 2023 | 46.5% of the unreliable tests studied depended on what the computer had to spare | 52 open projects |
| [Cursor, self-driving codebases](https://cursor.com/blog/self-driving-codebases), 2026 | Asking for every commit to be perfect "caused major serialization and slowdowns" | Their own account. They accepted a steady rate of small errors |

## Not known

Nobody has timed this plan against the one it replaced on the same work. The two halves of a gate, and joining with only a smoke
test and the joined stories' own tests, and a gate that runs only what its milestone changed, are reasoned from the figures above and have not been proved. The limits in minutes are
judgement. Watch the faults that reach a gate, and move a check back if they rise.

**The price of a flat cost:** a fault in a part that nobody changed may wait for the final test, and then there is more to look through
to find its cause. On this project one join broke seven tests of the story being joined, with one cause. That is why joining runs them.
