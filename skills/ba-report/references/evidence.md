# Where each section's evidence comes from

Read before step 2. The report says what the analysis shows; it never adds a requirement, an objective or a
judgement of its own. Each section cites the facts file of the skill that owns the evidence.

| Section | Facts | From |
|---|---|---|
| Objectives and benefits | `OBJ-`, `BEN-`, `BR-` | `business-context`: `analysis/context/facts.csv`; `business-case`: `analysis/business-case/facts.csv` (`BEN-`) and `review-facts.csv` (`BR-`, measured so far) |
| Requirements, Changes, Gaps | `REQ-` | `requirements-list`: `analysis/requirements/facts.csv` and `changes.csv` |
| Stakeholder engagement | `STK-`, audience `client` only | `stakeholder-analysis`: `analysis/stakeholders/facts.csv` |
| Models | `MOD-` | `business-modelling`: `analysis/models/<name>/facts.csv`, `gaps.csv` and its pictures |
| Decisions needed | `ASK-`, `DEC-`, `REQ-`, `S-` | the running log; a balance or gap that needs the sponsor, with the `REQ-` fact for the balance once unagreed changes are undone |
| Assumptions and dependencies | `S-` rows | `governance/risks.csv` rows of kind assumption or dependency (`risk-register`) |
| This timebox (in the Summary) | `TBX-` | `timebox-review`: `project/timeboxes/<name>/facts.csv` |

A facts file dated before the report's last day is out of date: run its skill's script again first. This
skill never edits another skill's files.

## What a sponsor needs from it

- **Are we building the right thing?** Every objective has requirements; every Must traces to an objective;
  the share of effort on Musts leaves room for the date to hold (about 60% or less).
- **For the right reasons?** Objectives have measures, baselines and owners; benefits have someone who will
  confirm them.
- **With the right people?** Each stakeholder group has a named owner on our side, contact at the planned rate,
  and responsibilities set (one accountable person per area).
- **What must I decide?** Options with a recommendation and a date, never an open question.

## Engagement in a client copy

The stakeholder map holds judgements about named people (stance, influence, interest). None of them reaches a
client document, at any level of detail: no stance column, no grid, no "critic" or "blocker" in words. The
client copy shows groups, our owners, contacts, last contact and the next step, from `STK-` facts whose
audience is `client`. The fact check refuses the rest.

## Kinds of report

| Kind | Subtitle | Emphasis |
|---|---|---|
| Monthly | "Monthly report" | Changes since the last report; objectives' movement; engagement against plan |
| End of feasibility | "End of feasibility" | The need, objectives with measures, the first stakeholder groups and owners, the outline case, the top-level requirements |
| End of foundations | "End of foundations" | The requirements baseline with priorities and effort shares, the models, the engagement plan, the business case |
| End of an increment | "End of increment <n>" | Planned against delivered by priority, accepted by whom, early signs of benefit |

A benefits review after delivery uses `business-case`'s own template.

## Words

Business terms the sponsor uses, not the team's: their names for systems, groups and programmes
(`style.json` "prefer"). Requirement ids only where the reader can look them up.
