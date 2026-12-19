# Objectives, context and scope

Read before drafting the need, an objective, a context finding or a scope line.

## The need

A need is a problem someone has today, not a solution someone wants. "Requests take 12 days to get a first
answer" is a need; "we need a portal" is a solution, and its need is found by asking what goes wrong without it.
Every row cites its evidence: a count from data, a finding from interviews or desk research, a document, or a
named person's words with the date. A problem nobody can evidence is an open question, not a row.

## An objective

An objective says what will be different, by how much, by when, and who answers for it.

| Part | Holds | Weak | Strong |
|---|---|---|---|
| objective | an outcome for the business, not an output of the project | "Launch the online form" | "Answer requests sooner" |
| measure | what is counted, with its unit | "Better service" | "Days from request to first answer" |
| baseline | today's value, from a source | "About two weeks" | "12 (median, Oct to Dec, request log)" |
| target | the value wanted | "Much faster" | "5" |
| by | the date it is judged | "Next year" | "2027-06-30" |
| owner | one named person on the business side who will be asked | "The team" | "Ben Sample" |

- Three to six objectives. More than six usually mixes outcomes with tasks.
- A baseline that nobody has measured is written `Not measured`, and an action to measure it goes in the running
  log (`project/log/actions.csv`, an `ACT-` id) with an owner and a date; the objective's `source` names it.
  Never estimate a baseline to fill the gap.
- A target is a number. A share is a percentage of a stated whole ("% of requests answered within 5 days").
- The owner is a person on the business side who can act on the result, never someone in the delivery team
  alone.
- Status: `Not started` until a current value is recorded; then `On track`, `At risk` or `Off track` by the
  owner's judgement with the latest value, and `Met` only when the value has reached the target. The check
  refuses a status that the numbers contradict.
- Each reporting period: record `current`, `current_on` and its `source`, run the check with `--record`, and
  cite the new facts. Never overwrite the baseline.

## Context: the outside factors

Use the six headings (political, economic, social, technological, legal, environmental) as prompts, not boxes to
fill. Keep a finding only when it changes something for the project, and say what it changes:

| Factor | Finding | Effect on the project |
|---|---|---|
| Legal | Records must be kept for 6 years (retention policy, section 4) | The new form keeps every request for 6 years |
| Technological | The current tool's supplier ends support in March (supplier notice) | Doing nothing carries a date |

A heading with no finding that matters is left out. Every finding has a source.

## Strengths and risks

The same discipline for strengths, weaknesses, opportunities and threats: a finding with a source, and a "so
what" that says what the project does about it. "Strong team" is not a finding. "3 of the 4 service staff ran the
last system change (project record)" is, and its "so what" is "they lead the testing". A threat that the project
must manage also goes to the risk register (`risk-register`).

## Success factors

What must be true, beyond the project's own work, for the objectives to be met, each with a sign a person can
check: "Service staff use the new form for every request: 0 requests by email after week 4 (request log)".

## Scope

One row per process, system, group or place, `In` or `Out`, with the name of the person who agreed it. A scope
line is only ever recorded from a named person's words, with the date, in `analysis/decisions.md`. Something
nobody has ruled on is an open question, never a row.
