# Modelling a process: notation, wording and measures

Read before writing the first step.

## The notation, and nothing more

| Kind | Drawn as | Used for |
|---|---|---|
| start | blue oval | What sets the work off: a request, a date, an arrival |
| task | white box | Something a role does |
| decision | yellow diamond | A choice; each way out is labelled (`S4:Yes;S6:No`) |
| end | blue oval | The outcome the work exists for |

A lane is a role or a team (Claimant, Team manager, Finance), never a person's name. Lanes run across the page,
steps flow down, so a process reads on a portrait A4 page. A red badge (P1, P2) marks a pain; the same number
is the pain's `Ref` in the document's table.

## Wording a step

- A verb and an object, 5 words or fewer: "Check and sign", "Key into ledger". Not "Claim is checked".
- One step is one thing one role does at one time. "Check, sign and send" is two or three steps if another
  role could do part of it.
- A decision is a question the work answers: "Form complete?".

## Finding out how the work really runs

Ask the people who do it, in a workshop or one by one, about the last time, not the usual time:

- What starts it? What happens first? Who does that? Then what?
- Where does it wait, and for how long? Where does it come back to you?
- What do you type, copy or check twice? What do you do that no procedure mentions?

Write each answer as a row with its source (the transcript line or note). Where two people describe a step
differently, keep both and ask.

## Pains

A pain is what the people say costs them: a wait, rework, a return, keying twice, missing information, a
hand-off that loses something. Write it in their words with its effect (time, errors, cost) only when they
gave one. Never infer a pain from the shape of the diagram.

## The measures

`check_models.py` counts, for the current and the target:

| Measure | Why a reader cares |
|---|---|
| Steps | Fewer steps, less to do and less to go wrong |
| Hand-offs (a step followed by one in another lane) | Each one is a wait and a chance to lose something |
| Choices | Each one is a rule someone must know |
| Pains | What the people doing the work named |

Quote the measures as facts ("8 steps to 5; hand-offs 4 to 3"), never as adjectives ("much simpler").

## The target

Each target step traces to what it meets: a requirement, an objective or a decision, in `source`. A target
step with nothing behind it is a design choice; list it as a question. Removing or changing a role affects
people's jobs: the project manager sees it first.

## Gaps

| Kind | A change to |
|---|---|
| process | the order or rules of the work |
| people | roles, skills, numbers of people |
| data | what is recorded, where, by whom |
| technology | a system or a tool |
| policy | a rule the organisation sets |

Each gap has an owner who will make the change, and a source.

## Context diagram

The system in the centre; around it every person, team or system it exchanges information with, and what flows
each way, in a few words (30 characters a line at most). It shows the edges of the work: what the project
changes and what it depends on others for.

## Splitting a large process

Beyond 4 lanes or 15 steps a picture no longer reads on A4. Split by stage (receive, assess, decide, pay), one
file per stage, each ending where the next starts, and say so in the document.
