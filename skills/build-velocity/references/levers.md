# What to change, and when

Read this at step 2, once there are figures. Take the change whose sign shows in the longest part of the hours. Each
letter in brackets is a source in `evidence.md`. A change with no letter is ordinary practice, with no figures behind it.

## Tests and checks

| The sign | The change | What it risks |
|---|---|---|
| One line changed, and most of the checks ran | Small check: what changed and what depends on it [A, B] | A fault elsewhere is seen only at the next full check |
| Each story takes longer to check than the last | A limit in minutes that does not rise. Choose tests by area, not by package. Look in the check command for "run everything" | A fault in a part nobody changed waits for the release check |
| More test than product, and rising | A budget for new tests (step 4) [C, D] | A gap, if the criteria were poor. Mend the criteria |
| Many tests fail for one fault | Keep the lowest one that names the fault. List the rest for the owner | Two tests can look alike and differ. Break the code once to see |
| Hours go on breaking code on purpose | Only changed lines, only what could hurt somebody, one break a line [E] | A weak test elsewhere is found later |
| A reviewer's every remark becomes a test | Take what affects correctness or an acceptance criterion [F] | None, if what was left out is listed |
| Every commit must be perfect everywhere | Let the small check guard commits, and the full one guard pushes [G] | Several stories to look through for one fault |

Test through what a user or another part would call, not a private function, so that a tidy-up breaks nothing. Where there
are hundreds of combinations, one test with a table, or one with random values and a printed seed, replaces dozens.

## The computer

| The sign | The change |
|---|---|
| The computer is flat out, and nobody can say what for | Compare processor time with waiting time, part by part. Take out what is done twice, or for nothing that changed |
| Processors are half idle while a check runs | More side by side: parts first, then the tests inside a part. Then split the one long part that all the others wait for |
| Tests time out only when many parts run together | Each part says how many processors it needs, and together they ask for all of them and no more. Try a few totals, and keep the quickest with no time-outs [H] |
| A test needs a longer limit every month | Find what it waits for: a fixed sleep, two waits in turn, a container started twice |
| A check is slow the first time only | Build once, before the parts that share it. Never time the first run |
| The tests are quick, and the check is slow | Time each step. It is often linking, starting, or one part at a time |
| Every new program is slow to start, or a build slows down week by week | Count the files in the build folder. One project had over a million old ones. Clear it when no build is running, and have the check command say when it has grown |
| Many small Rust test programs | One test program for each crate, with modules [I]. Run the programs side by side |
| Many test files in Node, Python or Java | A few at a time in one process. Share a started browser or database |

A quiet computer is not the aim, and neither is a busy one. The aim is the shortest wait for an answer that can be
trusted. On one project the database check also ran tests that needed no database. Without them it took 44 seconds
in place of 82, and under a fifth of the processor time.

## Claude's own time

Often half of the hours, and no change to the tests touches it.

| The sign | The change | What it risks |
|---|---|---|
| Most of what Claude writes is test code | The budget for new tests. It saves the writing as well as the running [C] | As above |
| Effort is set above the model's default | One level lower for routine stories. Leave it high for hard or dangerous ones [J] | Less double-checking. Watch what the full check finds |
| Sessions are summed up and carried on many times | One story, or one small group, for each session, from a handover of a page [K] | A thin handover. The backlog and the wiki should hold the rest |
| Long output from tests and tools | A few lines for a pass. For a failure, its name, its place and its reason [K] | None, if the whole log is kept in a file |
| Many small steps, one after another | Ask for things that do not depend on each other in one go | None |
| Claude reads the same pages for every story | The story names the pages it needs. Working rules under about a hundred lines [L] | A missing link. Mend the story |
| Stories take over 40 minutes | Split them. Each can be tried by itself, in one sitting [M] | Stories too small to try |
| Claude reads and polls while a check runs | Let the check say when it has finished. Prepare the next story, without changing its files | None |

## Several Claudes at once

Only when one Claude's times are steady.

- Each has its own working copy and its own part of the code. Two with one shared file will undo each other's work [K, G].
- Two small checks at the same moment share the processors. Time them together: if one after the other is quicker, let
  them take turns.
- Each brings in the others' work just before it joins its own, and runs the small check once, on the result.
- One plan, held in one place. Locks slowed others down, and so did one Claude who tested and joined everybody's work [G]. So each
  group is tested in its own copy, side by side, and joining only compiles, tries the main path and runs the joined stories' own tests.
- Start with two. Add one only if stories joined in an hour went up: `--together` counts them. Minutes between commits cannot say.
