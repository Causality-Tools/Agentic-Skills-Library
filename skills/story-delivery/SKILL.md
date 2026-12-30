---
name: story-delivery
description: Takes an agreed backlog story from picked to built, checked, recorded and committed, then goes straight on to the next one until the agreed run of stories ends - proposing the run before building, a test for each acceptance criterion, quick checks as each story lands and the full checks once at the end. Use when picking up, building, verifying, committing or recording a backlog story, or proposing or planning the next run of agreed stories. Not for turning requirements into epics and stories (use backlog-shaping), and not for keeping documentation pages true (use software-workspace-wiki).
metadata:
  category: Delivery
  version: "0.6"
  origin: "Generalised from a project's own story skill (Causal Companion, companion-story)"
---

# Story delivery

Answers: **What is the next story, and how do I take it from agreed to built, checked, recorded and committed?**

## When to use

A project has a backlog of stories and an owner who agrees what is built. You are asked to build one or more of
them, to propose new ones, or to plan the next run of work.

Not for: reading or summarising the backlog (`backlog`, or `wiki-backlog` where it is in the wiki); reviewing someone else's change (`pull-request-review`); documentation outside a story
(`software-workspace-wiki`); turning requirements or a brief into epics and stories (`backlog-shaping`); release notes
(`release-notes`); a build that is slow, uneven or slipping (`build-velocity`); what is tested when (`test-strategy`);
several agents building at once (`parallel-build`).

## Needs

- The project's own working rules (`CLAUDE.md`, a how-we-work page). Where they differ from this skill, they win.
- The backlog: where stories live and how their state is written.
- **An agreed arc**: an ordered run of stories the owner has said yes to. Without one, start at step 1. If the owner has said to build it all, the arc is the whole backlog.
- The project's checks, in two tiers: the quick ones for a story (compile, type check, the tests it touches) and
  the gate for the end (the tests of what the arc changed, a smoke test, and anything slow that the arc went near).

## Steps

1. **Propose on screen first.** An epic, a story, an arc or a page structure is shown and written down only
   once the owner agrees. A story says: the outcome for its user, acceptance criteria a test could hold, what is
   out of scope, and what it depends on. Size it so each slice of work fits about 30 minutes.
2. **Pick** the next story of the agreed arc. Read only what it needs: the story, the page that specifies it,
   the code it touches.
3. **Build**, with a test for each acceptance criterion where a test can hold it. As the story lands, run the
   quick checks and only the tests it adds or changes. The full gate waits for the end of the arc.
4. **Record.** Set the story's state in the backlog: active, then built with its commits, what is left, and what
   it still owes at the end. In a wiki backlog that is the story's line of facts (`wiki-backlog`). Update the page that owns the subject (`software-workspace-wiki`).
5. **Commit** if the project's rules say Claude commits: per repository, one story per commit, a short message
   that starts with the story, named files only. Run the project's privacy checks first. Never push.
6. **Go on to the next story at once**, until the arc ends. No pause, report or check-in between stories. A
   question is asked in the running text with a recommendation, and work goes on from the recommendation. A story
   that cannot go on without the owner is flagged. A new finding goes to the backlog as a proposal; it is not
   built.
7. **At the arc's end, once**: run the gate over what the arc changed and fix what it finds; then anything slow
   or live (a look at the real app, a smoke test). Report what was built and its commits, what is owed, and the
   decisions waiting for the owner.

## Outputs

- One commit per story in each repository it touched, unpushed.
- Each story's state line in the backlog, and the changed pages.
- The arc's closing report: built, owed, waiting for the owner, and which commits are ready to push.

## Rules

- Never build a story the owner has not agreed, and never widen one quietly: the extra goes to the backlog.
- Never push, and never mark your own work accepted.
- The gate runs once, at the end. Every test there is runs only in final testing, before a release. Running it for every story spends the time the arc needs. In a long arc it also runs
  where the project's testing page says, such as at each milestone (`test-strategy`). After a failure, run what failed and what
  the mend touches, not all of it again.
- When building in parallel, work in a separate working tree or on files nobody else is touching.
- A job that runs past 30 minutes is ended and noted, never quietly started again.
- Done means the acceptance criteria hold and the checks pass. Say plainly what was not checked.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- An acceptance criterion cannot be tested, or two of them conflict.
- The story needs a choice that no recorded decision covers.
- The work reaches into files that belong to another story or another person's change.
- The full gate fails for a reason outside the arc.
- A check, build or run has taken more than 30 minutes.

## Next

`software-workspace-wiki` to record what changed; then the proposal for the next arc.
