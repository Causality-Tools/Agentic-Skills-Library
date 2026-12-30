---
name: product-walkthrough
description: Tries a running product the way each kind of person would, on its real screens, and writes down everything that is wrong, untrue, confusing or missing, with a picture and how to see it again. Finds what tests and code readers miss, and mends nothing. Use when an epic or a whole build is finished, before a demonstration, a pilot or a release, when tests pass and nobody has used the product yet, or to ask what it is really like to use. Not for reading a code change (use pull-request-review), choosing tests (use test-strategy) or mending what is found (use polish).
metadata:
  category: Delivery
  version: "0.1"
  origin: "New in this library"
---

# Product walkthrough

Answers: **What happens when each kind of person really uses this, and where does it let them down?**

## When to use

Every test passes and nobody has used it; an epic has just been built; or somebody outside will soon see it.

Not for: a code change (`pull-request-review`); which tests run when (`test-strategy`); mending (`polish`).

## Needs

- The product running, in a copy with made-up people and data. Never the live one.
- A way to press, type and take pictures: a browser that Claude can drive, an emulator, or a command line.
- Who uses it, and what each comes to do: the stories' "As a..." lines say.
- The list of known issues (`known-issues`), so that nothing is reported twice.
- A limit in minutes. Start from 30 for each kind of person.

## Steps

1. **Choose the walks.** One for each kind of person the epic serves, three to five at most, each with one thing to get done from the
   very beginning to the very end. Choose people who differ: somebody new, somebody in a hurry, somebody who cannot see
   or hear or use a mouse, somebody who gets it wrong. Different walkers find different faults.
2. **Give each walk to a fresh agent** that did not build it, with `assets/Walk.md`, who the person is and what they want. Not the
   code, the test list or how it is meant to work: they would look for what they expect.
3. **Walk it once, straight through,** as that person, with what is on the screen and nothing else. Write each step down: what they
   pressed, what they expected, what came.
4. **Write down every surprise when it happens,** before going round it. Agents finish the task in spite of a fault, and then
   forget it, or blame themselves. "I had to try twice", "I guessed" and "I went another way" are each a surprise.
5. **Walk it again, making things go wrong.** Take from this list what fits the product, worst first:
   - **Nothing, one, and very many:** the first day, an empty list, a very long name, the thousandth row.
   - **Interrupted:** the connection drops, the page is closed half way, Back is pressed, the button is pressed twice, two people
     change the same thing.
   - **Mistaken:** a wrong value, a missing one, the wrong person chosen. Can they see it, and undo it?
   - **Not allowed:** somebody without the right to see it opens its address.
   - **Seen differently:** keyboard only, a screen reader, the largest text, a small screen, another language, right to left.
   - **Something else is down:** a service it needs is slow, or gives nothing. Does the screen say so, or look as if all is well?
6. **Read every sentence as a promise.** "Saved", "Sent", "No problems found", "Nobody else can see this": prove each one,
   by looking where it should have gone. Silence that looks like good news is the worst fault there is.
7. **Try each surprise again from the start.** Twice the same is a fault. Once only is written down as "once". If the walker had
   pressed the wrong thing, ask why it was easy to: that may be the fault.
8. **Write them in the list of known issues,** in the words of whoever met them, with how bad, the story, the steps to see it and
   the picture. Then say, for each walk: did they finish, how many steps, and where they nearly gave up.
9. **Give a person the same walk,** as five lines to follow on their own screen. An agent's walk does not stand for theirs.

## Outputs

- One sheet for each walk, from `assets/Walk.md`, kept where the project keeps its evidence.
- New rows in the list of known issues.
- A list of what was not walked, by name: kinds of person, screens, devices, languages.
- A short try-out list for a person.

## Rules

- Mend nothing on the way. A mend half way changes what the rest of the walk shows.
- Never read the code to explain a surprise away. Whoever uses it cannot.
- Report what was seen, not what must have happened. No picture, no output: say so.
- Only made-up people and data, in pictures too. Send nothing to real people, and pay nothing.
- "No faults found" is never the whole answer. Say what was tried.
- An agent cannot say that something is pleasant, clear to a frightened person or right for a profession. A person must.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- 1 or more walks could not be finished at all.
- 1 or more sentences on a screen are untrue, or somebody saw what they had no right to.
- A walk found 0 surprises. Give it to another walker before believing it.
- Over 3 surprises have one cause: mend the cause.
- 1 or more kinds of person, or devices, were left out.

## Next

`polish` to mend what was found; `owner-review` for what only the owner can say. `references/evidence.md` has what is known about
how much a walk finds.
