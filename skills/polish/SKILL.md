---
name: polish
description: Turns something built fast, with known faults, into something fit to use, inside a time limit - at the end of an epic while other work goes on, or at the end of the whole build. Walks it, chooses what to mend against a bar agreed beforehand, mends in batches by place, has a fresh reader check each batch, tests once and says what stays known. Use when every story of an epic is built, a build is finished and needs perfecting, or known issues have piled up. Not for finding faults only (use product-walkthrough), the list itself (use known-issues) or new behaviour (use story-delivery).
metadata:
  category: Delivery
  version: "0.2"
  origin: "New in this library"
---

# Polish

Answers: **What must be mended before this is good enough, and how do we mend it without breaking the rest or going on for ever?**

## When to use

- **An epic:** all its stories are built. The next epics go on being built meanwhile.
- **The whole build:** every epic has been polished, and somebody outside is about to use it.

Not for: only finding faults (`product-walkthrough`); keeping the list (`known-issues`); a new wish, which is a story.

## Needs

- The list of known issues, with how bad each is and its story.
- **The bar**, agreed once with the owner, before anybody sees the list. Start from this:

  | | An epic | The whole build |
  |---|---|---|
  | *Harm* | None open | None open |
  | *Wrong* | None open on the way that most people take | None open, unless the owner accepts it by name |
  | *Rough* | The worst, while time is left | The worst ten of the whole product |
  | *Test* | Left | None that hides a fault |

- **A limit**, set by the owner. Start from an hour for an epic, and a day for the whole build.

## Steps for an epic

1. **Give it to one group, in its own copy** (`parallel-build`): one that mends, one fresh reader. Building goes on beside it.
2. **Walk it** (`product-walkthrough`), for a third of the time at most. Its faults join the list.
3. **Choose.** Tidy this epic's rows, set how bad each is, and draw the line at the bar. Write down what is above it, worst first,
   and stop choosing. What is found from now on goes in the list, and is mended now only if it is *Harm*.
4. **Mend in batches by place**, not one by one: all of a screen's or a module's faults together, in one commit that names them.
   Rows with one cause get one mend, at the cause. For each *Harm* or *Wrong*, first see it go wrong, then mend it, then leave one
   test that would show it coming back. A *Rough* needs a picture before and after, and no test.
5. **Have the fresh reader check each batch.** A mend is more likely to be wrong than new code: it is small, quick, and made by
   somebody who did not write the rest. They ask: is the fault gone, is it gone everywhere the same thing is done, and what else uses
   what changed? **Count, for each batch, the faults closed and the new ones found.** New ones join the list, below the line unless *Harm*.
6. **Test once, and join.** The *Group done* check of the testing page, for all the batches together. Not a gate, and not everything.
7. **Walk the mended places once more,** quickly. No second round: what this finds goes in the list.
8. **Say what stays known**, from `assets/Polish.md`: mended, left with why, and what a person should try. Then go on.

## Steps for the whole build

1. **Freeze.** No new stories. A wish found now is written down for after.
2. **Walk from end to end across the epics,** as each kind of person. Faults now live where one epic meets the next: the same thing with two
   names, a step nobody owns, two screens that disagree.
3. **Make it one product.** The same words, buttons, dates, empty screens and errors everywhere. Change them in one place each.
4. **Look for what is not real yet:** made-up values, examples, switched-off parts, skipped tests, `TODO`, stand-ins for services.
   Each is made real, taken out, or given to the owner (`owner-review`).
5. **Mend to the bar,** as steps 3 to 5 for an epic, in parallel by place. Draw the line once, across the whole list. Only new *Harm*
   joins what is above it. When that is empty the mending is over, however many are still open below.
6. **Run the final test:** everything, from nothing, on a quiet computer (`test-strategy`). Also install it, update it from an older copy with
   data in it, and restore a backup. Mend all it shows, then run only what failed and what the mends touch.
7. **Check what tests do not:** known weaknesses in the parts it uses, licences, secrets in the code or its history, speed with as much
   data as a real year, and that the help and wiki say what the product does.
8. **Late mends need a reason.** After the final test, mend only *Harm*, and what the owner names. Each mend can bring a new fault,
   and there is less time left to see it.
9. **Write one page to decide from**, from `assets/Ready.md`, and take it to the owner. They say whether it is ready.

## Outputs

- `Polish.md` for each epic, and `Ready.md` for the whole build, in the wiki or docs.
- The known issues, with a state for each row that was looked at.

## Rules

- The bar is set before the list is read, and changed only by the owner.
- Time up is a finish, not a failure: join what is mended and read, and list the rest.
- Do not rewrite, restyle or tidy what no row names.
- Spare time is no reason to mend below the bar. Use it to walk, or to start the final test sooner. The owner may say otherwise.
- Never lower how bad a fault is so that it passes the bar.
- Never call a story checked. A person tries it, and says so.

## Flag

Flag these. Whether work then pauses or carries on is for the person's own rules and the project's, never this skill. The same
holds wherever a step above says ask, wait or stop.

- 1 or more *Harm* is open when the time is up.
- Over 1 in 10 mends was itself wrong, by the reader's count. Make the batches smaller.
- Two batches running found as many faults as they closed. More mending will not empty the list: only the bar ends it.
- Over half the faults have one cause. That is a story, not a mend.
- The epic's polish found more *Wrong* than the last two did.
- Something in the final test, or in step 7, was not run.

## Next

`owner-review` for the owner's sitting; `release-notes` once it ships. `references/evidence.md` says why mends are read again.
