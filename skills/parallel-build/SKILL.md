---
name: parallel-build
description: Runs a build with several Claude agents at once - groups stories that belong together, gives each group its own copy of the code, a builder and a fresh reader, tests each group once before it is joined, and keeps the main session for planning. Use when one Claude is too slow for the backlog, finished work waits to be joined, agents undo or repeat each other's work, or the main session keeps filling up. Not for building one story (use story-delivery), choosing what is tested when (use test-strategy) or measuring the pace (use build-velocity).
metadata:
  category: Delivery
  version: "0.6"
  origin: "New in this library"
---

# Parallel build

Answers: **How do several agents build one product at once, without waiting for each other or doing work twice?**

## When to use

A long backlog of agreed stories and a computer with room to spare; finished work queues to be joined; or the main session
spends its time testing and merging, and is summed up again and again.

Not for: one story (`story-delivery`); which tests run when (`test-strategy`); pace and goals (`build-velocity`). With fewer than
about six stories ready, one Claude is simpler.

## Needs

- An agreed backlog with acceptance criteria, and an order. The project's working rules, which win over this skill.
- A testing page (`test-strategy`). Without one, use its table of moments as it stands.
- Room on the disk for each copy's build. Measure one, and leave a tenth of the disk free.
- The person's yes to running several agents: it uses more of their allowance, faster.

## The parts people and agents play

| Part | How many | Does | Never |
|---|---|---|---|
| **Main session** | 1 | Plans groups, starts agents, decides, reports | Builds, tests or merges by hand |
| **Builder** | 1 for each group | Builds its stories one after another, each with its own tests | Runs a wide check |
| **Reader** | 1 for each group, fresh | Finds faults in the change, proves and mends them, then finishes the group | Takes the builder's word |
| **Joiner** | 1 at a time, fresh each time | Brings finished groups into one branch | Repeats the group's tests |

## Steps

1. **Make the groups.** Two to four stories that touch the same part of the code go together. Two groups at work must not change
   the same files. Give out anything numbered in turn, such as database steps, before they begin.
2. **Write one brief**, from `assets/Brief.md`: where things are, the rules that matter most, the testing page, what a report
   says. Under 150 lines. Keep it in the project, not a temporary folder. Lessons go in it at once, and old ones come out.
3. **Mark its stories as started** on the joined branch, then **give each group its own copy**, taken from there, with a tag where it
   began. Save that branch where the backlog's figures are read from (`wiki-backlog`, step 12).
4. **Build.** Each story is one commit. The builder compiles and runs that story's own tests, and nothing wider. **Save each commit
   at once,** as a branch of the group's own in the project's clone: a group may be hours from joining, and a restart can clear its copy.
5. **Read.** Somebody fresh reads the acceptance criteria and the change, not the builder's report first. They look for what could
   hurt somebody, prove each fault with a failing test, and mend it.
6. **Finish the group in its own copy, once.** The reader brings in the newest joined work, settles what clashes, and runs the
   *Group done* check: what the group changed, within its limit, never a whole package. This is what keeps joining short: it happens side by side, not in a queue.
7. **Join.** If nothing was joined since step 6, it goes in as it is. If something was, compile, run the smoke test and the joined
   stories' own tests, and test what both changed. Save the branch after every group, in the
   project's own clones, so that it lasts and anybody can see what is built.
8. **Keep joining ahead of building.** Count the groups finished and not yet joined. With two or more waiting, start no new
   builder: join. With none waiting, start another, while the disk and memory have room.
9. **Start the next group at once.** Never wait idle for a gate or a long test. Heavy work holds back only while tests that go by
   a real clock are running.
10. **Hold a gate** at each milestone, or for two together when each is small, given to one agent. It tests what the
    milestone changed. Everything runs once, in final testing. When the last story of an epic is joined, its `polish` is a group
    like any other, beside the building.
11. **Keep the main session small.** Reports of under 30 lines, and long output in files. After each join, write the handover again
    from nothing, in a page: what is joined, what is under way and where, what is next, what waits for a person, and the rules that
    hold today. A note put on top of an old one leaves the old rules to be followed.

`assets/streams.js` does steps 4 to 6 as a Claude Code workflow. Fill in its first lines, and pass it the groups.

## Outputs

- One joined branch, with one commit for each story and one for what each reader mended.
- The brief, the workflow script and the handover, in the project.
- The pace, from `build-velocity` with `--together`, after every few joins.
- After each group: stories joined, faults the reader found, how long it waited to be joined.

## Rules

- Nobody changes another group's copy, or the main branch, except the joiner.
- An agent stops only programs it started, and removes only files it made.
- Scripts, rules and the plan of what comes next are kept in the project. A temporary folder can vanish at a restart.
- Do not write a helper script for something the project's commands do. Mend the command.
- Joining the hundredth group takes no longer than joining the first.
- Extra agents build more. They do not check the same thing more.
- Never push, unless the project's rules say when. Never by force.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- 2 or more finished groups are waiting, or one has waited over an hour.
- Joining a group took over 5 minutes of tests, or longer than the last three did.
- 1 or more commits are only in a group's copy, or the handover is older than the last join.
- The backlog shows nothing in progress while groups are at work.
- Two groups changed the same file in more than 3 places.
- Under a tenth of the disk is free.
- An agent has run for over 2 hours with no commit.
- Stories joined in a day did not rise after another builder was added. Take it away again.

## Next

`test-strategy` for what each moment runs; `build-velocity` at each gate; `wiki-backlog` or `backlog` to mark what is done.
