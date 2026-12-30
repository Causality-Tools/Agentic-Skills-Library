---
name: known-issues
description: Keeps one list of a product's known faults while it is built fast and mended later - each with how bad it is, what somebody met, where, its story and its state - and counts what is open for each epic, so that people can see what is ready to polish and what must not wait. Use when building goes on past faults, a bug log has grown long or messy, faults are found by readers, tests or walks, or to ask what is known to be wrong, how bad it is, or which to mend first. Not for mending them (use polish), customers' tickets (use support-triage) or a live failure (use incident-review).
metadata:
  category: Delivery
  version: "0.1"
  origin: "New in this library"
---

# Known issues

Answers: **What do we know is wrong, how bad is each, where is it, and what can wait?**

## When to use

A build goes on while faults wait for later; several people or agents find faults and write them in different places; or
somebody has to choose what to mend first.

Not for: mending (`polish`); finding faults by trying the product (`product-walkthrough`); tickets from customers
(`support-triage`); something that has gone wrong for real people (`incident-review`).

## Needs

- Where the project already keeps faults, if anywhere: a wiki page, a file or a tracker. Its form and its words for how bad win.
- The backlog, to join each fault to its story and epic (`wiki-backlog`).
- What must never wait, from the owner: what could hurt somebody, lose their work, show their details to others, or cost money.

## Steps

1. **Find every list there is.** Fault pages, notes in handovers, builders' and readers' reports, skipped tests, and remarks such as
   `TODO` in the code. Choose one home. Without one, copy `assets/Known-Issues.md` to the wiki or docs.
2. **Write a fault down when it is found,** by whoever finds it, before anybody mends it. One row each:
   - **How bad:** *Harm* (could hurt, lose or expose something), *Wrong* (does or says something untrue, or stops somebody finishing),
     *Rough* (ugly, slow or awkward, and they finish), *Test* (only a test or a tool is wrong). In doubt, the worse one.
   - **What somebody met,** in their words: what they did, saw and expected. Never only what is wrong in the code.
   - **Where,** and its **story**, by number. A fault that belongs to no story has the epic's name.
   - **State:** `Open`, `Mended <commit>`, `Accepted: <who>`, `Not a fault: <why>` or `Same as <number>`.
3. **Mend *Harm* now. Let the rest wait.** That is the default. The project's own rule wins.
4. **Count.** With the list as a Markdown table, and `wiki-backlog` beside this skill for the epics:

   ```
   python3 -I <skill>/scripts/issues.py --in <page> --backlog <wiki>
   ```

   It says how many are open of each kind, and for each epic how much is built, what is open, and whether every story is built, so
   that it can be polished. It also lists rows it cannot place. It changes nothing.
5. **Tidy the list before each polish,** and not more often: join rows with one cause under the oldest number, close what a later
   story has already put right once somebody has tried it, and correct how bad each is. A list of over 200 is shared out by epic.
6. **Look for the pattern.** Three rows with one kind of cause need one mend at the root, and a rule that stops the fourth.

## Outputs

- One page of known issues, with a row for each, never deleted.
- The counts, on screen: by how bad, and by epic.

## Rules

- A number is never used again. A row is closed, and stays.
- Only a person accepts a fault, by name. Claude suggests it, and says who would meet it and how often.
- A *Harm* or *Wrong* is mended only when a test, or a second look that is written down, would show it coming back.
- How bad it is, is about whoever meets it, never about how hard it is to mend.
- No real person's details, and no secret, in a row or a picture.
- A weakness that somebody could attack is not described on a public page. Say that it is there, and tell its owner.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- 1 or more *Harm* is open.
- An epic has more open faults than stories: building on it may cost more than mending it now.
- Over 1 in 10 rows has no story, or does not say how bad it is.
- The same fault came back after it was mended.
- Faults are found faster than they are closed for three epics running.

## Next

`product-walkthrough` to find what nobody has met yet; `polish` to mend what is here.
