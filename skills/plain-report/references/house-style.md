# House style for reports to a client

Read before cutting or rewording a draft. The reader is busy and may doubt the team. Every line either gives
them a fact they can check or asks them for something specific. Nothing else stays.

## What earns a doubtful reader's trust

| Instead of | Write |
|---|---|
| "The team has made excellent progress" | "8 of 10 Musts done; the 2 left are due 9 Jan" |
| "We have worked hard on engagement" | "14 meetings with 3 stakeholder groups since 1 Dec; each group has a named owner" |
| "We are confident the date holds" | "Go-live 3 Mar holds: the last dependency was signed 16 Dec" |
| "Unfortunately there has been a delay" | "Supplier sign-off moved from 12 to 19 Dec. Effect: none on go-live. Next: call on 20 Dec" |
| "As previously discussed, we need your input" | "Decision needed by 9 Jan: A or B. We recommend B: suppliers signed a month sooner" |
| "We hope this helps" | (nothing: stop when the content stops) |

- **Show the work, never praise it.** Who did what, by when, how many, with what result. A reader who doubts
  the team is moved by a list of dated outcomes, never by adjectives. The phrase check refuses praise words.
- **Answer every ask, by its date.** Each request the client made sits in the log until it is closed, and
  every update shows where each one stands. A reader who once felt unheard sees every request answered.
- **Bad news first, with the next step.** State it plainly in the first line of its section: what happened,
  the effect, what happens next, by when, who. A reader forgives a problem; they do not forgive finding it
  themselves.
- **Credit the client's people by name, for something specific.** The Thanks table: "Dee Client: arranged
  access to the test system in 2 days". Never flattery, never a general thank-you.
- **Never argue in writing.** A disagreement becomes a decision: the options, what each costs, a
  recommendation, the date it is needed by. The reader chooses.
- **Never correct the reader.** No "as mentioned", "to clarify", "as per", "reminder". Give the fact and the
  date it was agreed, if the date matters.

## The six questions before building

1. Does the first line tell the reader the one thing they must know?
2. Is every claim about our work a fact with a number, a date or a name, and a source?
3. Is every ask the client made shown, with where it stands?
4. Is any bad news stated first in its section, with the next step, a date and an owner?
5. Is anyone on the client's side thanked for something specific they did?
6. Would any sentence read as a reproach, a boast or a sales pitch to the most doubtful person who receives it?

## Shape

- **The same headings, in the same order, every time.** A reader learns where to look. The template is the
  shape; an optional heading with nothing under it is left out, a required one says "None".
- **Headline first.** The Summary's first sentence carries the status and its reason.
- **Tables for anything with two or more things to say about each item.** Prose only to join them up.
- **One picture where position or flow is the point**: a timeline with today marked, an influence and
  interest grid, a process. Each picture has a caption, which is also its alt text.
- **Bold only for a label that starts a line** ("**Overall: Green (was Amber).**").
- **No greeting, sign-off or signature in the document.** The covering email: three lines at most.

## Sentences and words

- At most 20 words. Subject first, active verb: "Ben Sample signed the second supplier", not "The second
  supplier was signed".
- Numbers as digits ("2 of 5"). Dates as "19 Dec", the same way throughout; the year only when it is not this
  year. Never "December 19", "19/12" or 2026-12-19 in a client copy.
- A person's full name the first time, as in `people.csv`. An abbreviation spelled out the first time.
- Never he or she for a person unless they recorded it in `people.csv` (`pronouns`, such as she/her): use the
  name, or they and their. A guessed pronoun can be wrong, and the style check refuses it. A title such as
  "His Majesty's" is not a pronoun and passes.
- The client's words for their own things: their name for a system, a team, a programme (`style.json`
  "prefer").
- One spelling throughout: British unless the project's `style.json` says American.
- Marks: a full stop, a comma or a colon. No dash as a pause, no exclamation mark, no ellipsis, no emoji or
  tick: write "Done", "Yes".

## Status words

| Word | Means |
|---|---|
| Green | On track for the agreed date and scope |
| Amber | At risk; the team can recover it, or a decision named in this report will |
| Red | The agreed date or scope will be missed unless something outside the team changes |

Every status has a "Was" beside it and a "Why" with its fact. A status that moved two steps, or any Red, is
worded with the project manager before the report is built.

## The kinds of phrase the check refuses

`scripts/phrases.tsv` holds the list, with what to write instead. A project adds its own in `style.json`.

| Kind | Why it goes | Examples |
|---|---|---|
| ai | Habits of machine-written text; a reader who spots one discounts the rest | delve, seamless, robust, leverage, it's worth noting, not only... but also, this ensures |
| filler | Says nothing | I hope this finds you well, please find attached, in order to, going forward |
| reproach | Reads as a telling-off | as per my last, to clarify, gentle reminder, unfortunately, as you know |
| praise | Praise of ourselves; the fact must carry it | excellent, great progress, hard work, dedicated, delighted to report |
| hedge | Weakens a fact, or hides that there is none | we believe, hopefully, potentially, it seems |
| intensifier | Adds nothing a number does not | very, really, extremely, just, quite |
| jargon | A vaguer word for a plain one | reach out, touch base, bandwidth, learnings, cadence |

## The covering email

```
<Name>,
Attached: <the report>, <date range>. <The one thing that needs you, and by when, or: Nothing needs you this week.>
<The project manager's name>
```
