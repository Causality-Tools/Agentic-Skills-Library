---
name: decision-record
description: Records one decision in the project's decision log, in the form the log already uses - the context, the decision in a sentence, the reason, what was considered and turned down, what it amends or replaces, how firmly it is held and what would reopen it, the date and who decided - proposing the wording on screen first and never rewriting an old decision. Use when asked to record, log, note or write down a decision, to write an ADR, or when someone says "we decided". Not for other wiki changes, or a decisions page for a wiki not yet made (use the workspace's wiki skill).
metadata:
  category: Docs & diagrams
  version: "0.2"
  origin: "New in this library"
---

# Decision record

Answers: **What exactly was decided, why, how firmly, and what would make us look at it again?**

## When to use

A choice has been made between options and someone wants it written down so that it is not argued again by
accident, or reversed without anyone noticing.

Not for: changing the pages that describe the product after the decision (use `software-workspace-wiki`, or the workspace wiki skill for its kind); building the first
decisions page of a new wiki from old notes (use the workspace wiki skill for its kind); a choice still being argued, which is a discussion
and not a decision; a note of who is doing what, which is backlog; keeping the project's risks and their ratings
(`risk-register`); a review of what went wrong in an incident (`incident-review`);
the decisions and actions of one meeting (`meeting-follow-up`).

## Needs

- The decision log: a decisions page in the wiki's local clone, or a folder of decision files in a repository.
- The decision, from the person or from a source they point to. Ask in one message for whatever is missing:
  the date it was taken, who decided, how firmly it is held and what would reopen it.
- `assets/decision-entry.md`: the form to use only when the log has no form of its own, and the list of parts
  to check any form against.

## Steps

1. **Read the log's form** from its opening lines and its last 3 entries: numbering, heading style, field names,
   date format, status words, whether new entries go last or first. That form is used, not the bundled one.
   If there is no log, say so and propose one: the page, its opening sentence and its line in the index.
2. **Check that it is one decision, and decided.** Two choices are two entries. If the people who can decide
   have not, record it as proposed only if the log has such a status. Otherwise stop.
3. **Search the log for the same subject.** Find every earlier entry this one touches. Say for each whether the
   new entry replaces it (the old one no longer holds), amends it (part changes, the rest stands) or builds on
   it. If the new decision contradicts an entry the person did not mention, show them before drafting.
4. **Draft the entry** in the log's form, with these parts, however the log names them:
   - **Title**: the decision itself as a short statement, not its topic.
   - **Context**: the situation and the forces at the time, as facts. No argument yet.
   - **Decision**: one sentence, active voice, present tense. Details follow as a short list.
   - **Reason**: why this option, given the context.
   - **Considered and turned down**: each option that was really weighed, with why not. Only options a source
     or the person named. If none, write "None recorded".
   - **Amends or replaces**: the earlier entries, by number, and which of the two.
   - **How firmly held**: firm, or a preference for now, or a trial. A preference for now says the other
     options were not refused and may be picked up later.
   - **Reopen when**: something a person could observe, such as a number passed, a date, or a dependency
     changing. Not "if things change".
   - **Date and who decided**: as given. A role may stand for a name where the log uses roles or the wiki is public.

   Where the log's form has no place for a part, put it in one sentence in the nearest field (firmness and the
   reopen condition usually sit with the status) and say so in the proposal. Adding a field to the form is the
   person's choice.
5. **Show the draft on screen**, with the place it will go, the number it will take, and the one line any
   replaced or amended entry will gain. Write nothing until the person agrees. Their agreement is to the
   wording. It is not Claude's to record as approval of the decision.
6. **Write it** as a new entry in the log's order with the next number. An entry that is replaced or amended
   gains one pointer, the way the log already marks it (often its status line). Where the log shows no way, add
   a line directly under its heading: `Replaced by <number>, <date>.` Its other words stay exactly as they were.
7. **List what now reads wrong.** Search the wiki and the instruction files for pages that state the old
   position as current. List them with line numbers for the workspace's wiki skill. Do not change them here.
8. **Check** the links and anchors in the new entry, that the log is still under its size limit (30 KB if the
   wiki names none), and that nothing private went into a public log. Commit only if the project's rules say
   Claude commits. Never push.

## Outputs

- One new entry in the decision log, and at most one pointer line on each entry it replaces or amends.
- When the log did not exist and the person agreed: the new decisions page and its line in the index.
- In the reply: the entry as written, the entries it touches, the pages that now read wrong, and any part the
  person left open.

## Rules

- Never edit an old decision so that it means something new. A change of mind is a new entry.
- Never invent a part. No reason, option, date or name the person or a source did not give. An empty part is
  written as "Not recorded", and listed in the reply.
- Never infer who decided or when from who is speaking or from today's date. Ask.
- A preference is never written as a refusal, and a trial is never written as settled.
- The record says what was decided, not who argued what. No account of the discussion and no blame.
- One entry per decision, in the log's own form. Never a second form beside the first.
- Nothing private in a public log: no client, person, host address, price or key.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- 2 or more decisions are tangled in one request: propose the split.
- The new decision contradicts 1 or more entries that it was not said to replace.
- Who decided, or the date, is not given.
- The reason is missing. A decision with no reason cannot be reopened sensibly.
- The log has 2 forms in use, or 1 number is used twice. A gap in the numbers is left alone.
- The log would pass its size limit with this entry: moving old entries is a new structure, to be agreed.

## Next

`software-workspace-wiki`, or the workspace wiki skill for its kind, to bring the listed pages in line with the decision; `story-delivery` if it changes the backlog.
