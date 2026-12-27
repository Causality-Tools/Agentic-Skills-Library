---
name: skill-review
description: Grades one agent skill or a whole skills library - whether each would fire on the right request and stay quiet on the wrong one, safety, steps, outputs, hand-offs between skills, and size - with evidence and concrete fixes, and tests a skill by running the same task with and without it on invented data and comparing the results. Use when asked to review, audit, grade, critique, compare or test skills, or to check a library before release. Not for writing or rewriting a skill (use skill-author) or reviewing an analysis result (use result-review).
metadata:
  category: Authoring skills
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A skill-quality-review, ai-hackathon-testing, e2e-workflow-review; Team B ai-hackathon-testing"
---

# Skill review

Answers: **Is this skill good enough to rely on, and what exactly should change?**

## When to use

A skill is new or changed, a library is about to be shared, or two skills seem to do the same job.
Two modes: **grade** reads the skill; **test** runs a task with and without it. A full review does both.

Not for: writing the fixes (use `skill-author`); judging a result a skill produced (use `result-review`).

## Needs

- The skills folder, or one skill in it. Read access only.
- For a test: invented data (the project's fixture, or `synthetic-data`), a task worded as a request,
  and pass criteria written before any run. A way to start a fresh agent for each run.
- Python, for `scripts/check_skill.py`. The rubric: [references/rubric.md](references/rubric.md).
- From the person: the rules to grade against, if not the house rules; any words the library must not
  contain (`forbid` in `config/skill-review.json`).

## Steps

### Grade

1. **Run the mechanical check**, which reads only:
   `python scripts/check_skill.py --in <skills folder> --out outputs/skill-review [--config config/skill-review.json]`
   A FAIL is a broken rule. A note is a question for you to answer in the review.
2. **List the library**: every skill, its one-line job, its category, its scripts and references.
3. **Read each skill in full**, with every script and reference. Run nothing from a skill you were
   not asked to test. Grade the six dimensions of the rubric as Strong, Adequate or Weak:
   trigger, safety, steps, outputs, hand-offs, size. Every Weak, and every Strong, quotes the file
   and the text that shows it.
4. **Test each trigger on paper.** Write three requests the skill should catch and one that belongs
   to its nearest neighbour. Reading descriptions only, say which skill each request picks.
5. **Review the library as a system**, when there is more than one skill:
   - overlaps: pairs whose descriptions compete for one request; say which keeps the job;
   - hand-offs: for each skill named under "Next" or "Not for", check that it exists and that what
     one writes (file, columns, folder) is what the other needs. Mark each verified, assumed or broken;
   - orphans: outputs no skill reads. Each is a deliverable for people, an audit trail, or a dead end;
   - gaps: a stage with no skill, an input nothing produces.
6. **Give each skill a verdict**: keep, quick fixes, or rework, with its two or three fixes of most
   value. Each fix names the file and the change.

### Test, with and without

7. **Fix the test before running it**: the task as a user would ask it (never naming the skill), the
   data, and three to five pass criteria that can be checked from the outputs. Plant known faults
   in the data so there is a right answer.
8. **Make two run folders** that cannot see each other, `runs/<skill>/baseline/` and
   `runs/<skill>/v01/`, each holding a copy of the same data. Copy the skill into the second only,
   as a snapshot. Number later runs `v02`, `v03`; never reuse a folder.
9. **Run each in a fresh agent** with the same request. The baseline agent must not be able to read
   the skill. The skill agent follows the snapshot as written, with no help from you, and is asked
   to end by listing every step it had to guess, with the step number. Change nothing in either
   folder afterwards.
10. **Compare** against the criteria fixed in step 7, judged from the files and not from either
    reply: what each run got right, missed or damaged, and what it asked the person. A baseline that
    passes everything is a finding: say what the skill added beyond it (a record, a confirmation, the
    same result twice), or that the task was too easy. The guessed steps are the fixes.
11. **Report.** Write the review, then reply with the verdicts, the three fixes of most value, and
    what the test did and did not show.

## Outputs

In `outputs/skill-review/`:

| File | Contents |
|---|---|
| `skill_check.csv` | `skill,level,problem` from the script |
| `review_<date>.md` | The inventory, a skill by dimension grade table, notes and fixes for each skill, overlaps, hand-offs, orphans, gaps, the test comparison, a ranked fix list |
| `scores_<date>.csv` | `skill,dimension,grade,evidence,fix` |
| `handoffs_<date>.csv` | `from_skill,to_skill,artefact,verdict,evidence` for a library review |

`runs/<skill>/baseline/` and `runs/<skill>/vNN/` hold each run's outputs and the skill as tested.

## Rules

- Change no skill. A review proposes; `skill-author` and a person dispose.
- No grade without evidence from the file. No test criterion written after seeing a run.
- Test on invented data only. Never give a run real data, and never let a run touch the project.
- The baseline must not see the skill; the skill run must not be coached. Say so if either slipped.
- One with-and-without pair is an illustration, not a measurement. Say how many runs there were.
- A static grade says a skill reads well, not that it works. Say which skills were tested and which
  were only read.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The folder holds no `SKILL.md`, or more than 40 skills: agree a sample first.
- The check fails for more than half the skills on one rule: the rule set is probably the wrong one.
- 2 or more skills would fire on the test request: ask which to test rather than choosing.
- Only real data is available for a test.
- A skill's script would install software, use the network or write outside its run folder.

## Next

`skill-author` to make the fixes, then this skill again on the changed skill, as `v02`.
