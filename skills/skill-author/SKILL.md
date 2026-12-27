---
name: skill-author
description: Writes a new agent skill, or reshapes an existing one, to the house rules - interviews first about the task, what a good result looks like and how it would be asked for, settles the name and description before the body, fills the bundled SKILL.md template, bundles a script only where a step must run the same way every time, and tests the skill on invented data. Use when asked to create, draft, write, convert, generalise or tidy a skill, or to turn a repeated task into one. Not for grading or testing skills that exist (use skill-review).
metadata:
  category: Authoring skills
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A skill-template, Team B skill-template"
---

# Skill author

Answers: **How do we write this task down so that it is done well every time, by anyone?**

## When to use

Someone has a task they keep explaining, or a skill written for one dataset that should serve any.

Not for: reviewing, grading or comparing skills (use `skill-review`); a one-off instruction that will
never be reused, which belongs in the conversation.

## Needs

- The person who knows the task, for a short interview. Their real examples stay with them.
- The skills folder this one will join, to read its neighbours.
- The house rules: the project's `CONVENTIONS.md` if it has one, otherwise
  [references/house-rules.md](references/house-rules.md), which is the same contract in short.
- `assets/SKILL-template.md`. Invented test data: the project's fixture, or `synthetic-data`.

## Steps

1. **Interview first, in one message.** Six questions: (a) what is the task, and on what input?
   (b) what does a good result look like, and a bad one? (c) how would someone ask for it, in their
   own words (three ways)? (d) what must never happen? (e) what does a person have to decide or
   confirm? (f) what comes before and after? Write nothing until these are answered. Where a written
   brief stands in for the person, take the answers from it and carry what it leaves open to step 9.
2. **Look at the neighbours.** List the skills already in the folder with their descriptions. If one
   already does this job, improve that one. If one is close, write down the boundary in a sentence.
3. **Name it, then describe it, before any body.** Name: lowercase words joined by hyphens, saying
   what it does (`clean-dates`), not who made it or for which project. Description: third person;
   what it does; `Use when ...` in the words from the interview; `Not for ... (use <skill>)` for
   each close neighbour. Under 600 characters, one line, no colon followed by a space. Where there
   are more neighbours than fit, name the two or three closest here and the rest under "Not for".
4. **Test the description alone.** Write five requests that should fire it, and one that should not
   for each close neighbour, three at least. Read only the descriptions in the folder and say which
   skill each request would pick. Reword until every one lands. Show the person the name and
   description and get a yes before going on; with no person to ask, go on and mark both
   "not yet approved" in step 9.
5. **Fill the template**, section by section and in its order: `assets/SKILL-template.md` for a
   skill that works on data, `assets/SKILL-template-document.md` for one that writes pages, diagrams,
   answers or other documents. Write what
   to do, not what the skill "can" do. Steps look first and change second. Outputs name exact files
   and columns. Stop rules carry numbers. Take out every word, column name, place and example that
   belongs to one field or one dataset: keep the method and rename the idea.
6. **Decide what earns a place beside it.**
   - A script, only for a step that must run identically every time (a check, a build, a comparison):
     one job, `--in`, `--out`, `--config`, `--check`, exit 0, 1 or 2, counts in its last lines.
     Everything else Claude writes for the data in front of it, to the output contract.
   - A reference file, for material needed only sometimes: name in `SKILL.md` when to read it.
   - An asset, for a template a step copies and fills.
7. **Test it on invented data.** Run each script end to end, twice, and compare the results. Give it
   a case it must refuse and see that it does. Then follow the steps yourself, as written, on the
   fixture, and fix every place where you had to guess. The usual faults: a step that needs a file a
   later step makes, an output no step writes, a config key the skill never explains.
8. **Check it.** Run the checker from `skill-review` if it is installed
   (`python <skill-review>/scripts/check_skill.py --in <skills folder> <name>`), or the project's own.
   Trim `SKILL.md` to 3 to 6 KB by moving detail into a reference.
9. **Hand over.** Reply with the folder, the description, what was tested and how, what was left out
   of the source and why, what the brief left open, whether a person approved the name and description,
   and what you are unsure of. The person decides whether it joins the library.

## Outputs

`<skills folder>/<name>/SKILL.md`, and only where earned `scripts/`, `references/` and `assets/`.
When reshaping, the original skill is left where it was until the person removes it.

## Rules

- No real data in a skill: no rows, names, places, clients or findings, not even as an example.
- No person's name anywhere. The `origin` line names source skills, or says "New in this library".
- One job and one trigger per skill. Two skills that would fire on one request are merged, or each
  names the boundary.
- A skill that changes data has a check-only pass, a config a person confirms, and a log of changes.
- A skill never marks its own work approved, and never installs anything without asking.
- When reshaping, keep what was good: reuse sound text and code, and credit the source in `origin`.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The interview, or the brief standing in for it, leaves (a), (b) or (d) unanswered.
- The description cannot be made to land every test request after 3 rewrites: the job is probably
  two skills, or one that exists already.
- `SKILL.md` is still over 8 KB after moving detail out, or a script passes about 250 lines.
- The only test data available is real.
- The source skill has no licence, or one that does not allow reuse.

## Next

`skill-review` for an independent grade and a with-and-without test before others rely on it.
