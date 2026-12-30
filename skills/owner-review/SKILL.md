---
name: owner-review
description: Turns everything a build has saved up for its owner - questions, choices made meanwhile, made-up values, faults to accept and work waiting to be tried - into one short sitting, most important first, with a suggestion for each, and records the answers. Use when questions for the owner have piled up, stories wait in test for a person, the owner is short of time or back after a break, or before a pilot or release. Not for a client meeting (use facilitated-workshop), one decision written up (use decision-record) or mending (use polish).
metadata:
  category: Delivery
  version: "0.1"
  origin: "New in this library"
---

# Owner review

Answers: **What does the owner really have to decide or try, in what order, and what happens if they do not?**

## When to use

A build went on without its owner and wrote down what it would have asked; stories wait for somebody to try them; or the owner has
half an hour.

Not for: a workshop (`facilitated-workshop`); one decision in full (`decision-record`); mending (`polish`).

## Needs

- Wherever questions are kept: the build log, handovers, stories marked as waiting, `TODO`, pages of example values.
- The backlog and the known issues.
- How long the owner has. Start from 30 minutes.

## Steps

1. **Gather everything**, with where each came from. Do not ask yet.
2. **Take out what needs no answer:** already answered in a later page, a decision or the owner's own messages; overtaken by a later story;
   something the code or a public source can answer; two ways of asking one thing. Say how many went, and why, in one line each.
3. **Sort what is left into four:**
   - **Decide:** only the owner can say. Money, promises to others, what the product is for, risk to people.
   - **Agree:** something was chosen meanwhile and works. They need only object.
   - **Ask somebody else:** a specialist, a supplier, a lawyer. Say who, and write the message for the owner to send.
   - **Try:** built, and waiting for a person's eyes.
4. **Order them** by what gets harder to change each day, then by how much work waits on them. Join questions that one answer settles.
5. **Write each so that it can be answered in one word.** What it is about, in their words and not the code's; what we suggest and why, in
   one sentence; what was done meanwhile; what changes if they say otherwise. No story numbers without what they mean.
6. **Fit the time.** Ten decisions at most in a sitting. *Agree* goes as one list, with one yes for all but those they name.
   The rest waits, and the page says what happens to it meanwhile.
7. **Make trying easy.** Have the product running, with made-up data in it. Give each try three lines: open this, do this, look for this.
   Put tries that share a screen together.
8. **Hold it.** One question at a time if they are here, or the page if they are not. Take short answers. Do not argue for the suggestion.
9. **Write the answers down at once,** in their words, with their name and the date: in the decisions, on the story, in the known issues
   (`Accepted: <who>`). Mark a story as checked only when they say that they tried it. Take each answered question off every list.
10. **Turn answers into work:** a story, a mend or nothing. Say which.

## Outputs

- One page, from `assets/Sitting.md`: decide, agree, ask, try.
- Answers recorded where the work will see them.
- A count: gathered, taken out, answered, still waiting.

## Rules

- Never answer for the owner. Silence is not a yes, and the *Agree* list needs one.
- Work that does not depend on an answer goes on.
- Do not hide a hard question in the *Agree* list: anything that could hurt somebody, costs money, or cannot be undone is a *Decide*.
- A value made up as an example stays marked as one until somebody with the right to says otherwise, by name.
- Send nothing to anybody else. The owner does.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- Over 10 decisions are left after step 2, or 1 has waited through two sittings.
- 1 or more choices made meanwhile can no longer be undone cheaply.
- Over 20 stories wait to be tried.
- 1 or more made-up values are in what is about to be used for real.

## Next

`decision-record` for a decision that others will question later; `polish` for what the tries found.
