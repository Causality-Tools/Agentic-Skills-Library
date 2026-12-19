# Splitting stories and writing criteria a test can hold

Read this before numbering the requirements. It gives the kinds and statuses of `requirements.csv`, how to
tell a story is too big and split it by outcome, how to write a criterion a test could pass or fail, what to do
with an open question and a standing rule, and how to find duplicates, gaps and stories with no requirement.

## Kinds and statuses in requirements.csv

`kind` is one of:

- `function`: something a user can do or see.
- `constraint`: a limit the solution must keep (a platform, a date, a rule, a figure such as a loan length).
- `quality`: how well it must work (speed, privacy, access, screen size, availability).
- `assumed`: a need nobody wrote down but a story relies on (that something is recorded, that a detail is
  collected). Its source is the story that relies on it. It is shown apart in the proposal and becomes a
  requirement only on the owner's yes, recorded with them as its source; otherwise the story changes.

`status` takes one value. Where more than one fits, the first in this list wins:

1. `duplicate`: says the same as another requirement; `notes` names it, and the other carries the stories.
2. `out-of-scope`: the owner said so; `notes` holds their words and the day.
3. `gap`: no story covers it.
4. `question`: covered, or coverable, but an open question still bears on it; `stories` still lists the stories.
5. `covered`: every part is in a story's criteria and nothing is open.

After the owner answers, update each row: an answered question becomes `covered` (or `gap` if the answer adds
work), a gap the owner rules out becomes `out-of-scope`, and an agreed `assumed` row stays, with the owner as
its source.

## Open questions

Give each open question an id, `Q-01` on, in `proposal.md`, with the requirement it comes from and who could
answer. A criterion that depends on it cites it ("waits on Q-03") and states no answer: not "after the due
date" while what "late" means is open. Once the owner answers, the criterion is written from the answer, and
the answer is recorded in `decisions.md`.

## When the backlog's form lacks a part

The backlog's own form wins over `assets/story.md`. Parts it has no place for (out of scope, depends on, from,
questions) are kept in `proposal.md` under each story, and the proposal says so. Adding a field to the
backlog's form is the owner's choice.

A story the owner agrees with no open question takes the backlog's agreed state; one with an open question
stays proposed (or the backlog's word for it), with the question beside it, until the question is answered.

## Standing rules

A quality or constraint that bears on many stories (privacy of a detail, a smallest screen width, an
accessibility level) is never dropped. If the backlog keeps standing rules (a definition of done, a rules
page), it goes there and each story's `from` cites it. If it has no such place, it is written as a criterion in
every story it bears on, and the proposal lists those stories.

## Signs a story is too big

- Its sentence has "and" or "or" joining two things a user does ("book, change and get reminders").
- It has more than 6 acceptance criteria, or criteria about different users.
- It names more than one channel, platform or kind of data that could each ship alone.
- The team cannot size it, or sizes it over the agreed limit.
- It hides a rule set ("handle all the cancellation rules").

## Split by outcome

Each part must still give some user something they can use or see. Ways to cut, in rough order of usefulness:

| Cut by | Example |
|---|---|
| Steps of the workflow | book a room / change a booking / cancel a booking |
| Business rules | cancel at any time / cancel only up to a set time before the start |
| Kinds of data or channel | reminder by email / reminder by text message |
| Simple case first, then variants | one building / several buildings |
| Happy path, then errors | book / a booking that clashes is refused with a reason |
| Read before write | see the bookings / change the bookings |
| A spike, then the story | find out whether the calendar service allows X / then build it |

**Never by layer.** "Build the database tables", "build the API" and "build the screen" are tasks inside a
story. None of them gives a user anything, none can be accepted alone, and the last one carries all the risk.
When a rough list is cut by layer, re-cut it by outcome and keep the layers as tasks if the team wants them.

After a split, check each part: it has its own user and outcome, its own criteria, and it can be built and
accepted without the others (or its dependency is written down).

## Criteria a test could hold

A criterion is testable when two people would agree, after watching it, whether it passed.

- **Given, when, then**, or a plain sentence with one observable result.
- **Numbers where it matters**: a time, a count, a limit, a size. "Within 2 seconds for a calendar of 200 bookings",
  not "fast". The number comes from the source or the owner, never from Claude.
- **Exact states**: what is shown, sent, saved or refused, and to whom.
- **One result per criterion.** Two results are two criteria.

Words that make a criterion untestable unless a number or example pins them down:

easy, simple, intuitive, user-friendly, fast, quick, responsive, efficient, robust, reliable, secure,
scalable, flexible, modern, clean, appropriate, adequate, as needed, where possible, etc., and so on,
seamless, best, optimal, minimal, support for (with no stated behaviour), handle (with no stated result).

When the source has no number, keep the requirement, mark it `question`, and ask the owner for the measure
("what would 'fast' be for you: a page in under how many seconds, for how many bookings?"). Never supply one.

## Duplicates, gaps and stories with no requirement

Keep a coverage table in the proposal: one row per requirement, the stories that cover it, and its status.

- **Gap**: a requirement with no story. Propose a story, or ask whether it is out of scope.
- **Duplicate**: two requirements or stories with the same user and outcome in different words. Compare
  outcomes, not wording. Merge into one story citing both requirement ids, and say so.
- **Already in the backlog**: compare with open and built stories. A built one is not proposed again; a
  change to it is a new story that says what changes.
- **No requirement**: a story nothing in the needs asks for (a nice idea, a habit, a technical wish). Show it
  apart. The owner drops it, or names the need, which is then recorded with the owner as its source.
- **Conflict**: two requirements that cannot both hold. Show both with their sources. The owner decides,
  and `decision-record` records it if the project keeps a decision log.

## Size

Use the backlog's own unit (points, days, t-shirt sizes). Without one, say days of one person's work. A size is
an estimate for the team to change. Over the agreed limit means split again; after 2 splits still over, ask.

## Ordering

Order stories so each can be built on what came before: dependencies first, then the outcome the owner values
most, then the riskiest unknown early. Say the order's reason in one line; the owner decides it.
