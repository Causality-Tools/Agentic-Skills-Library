# Rubric for grading a skill

Grade each dimension Strong, Adequate or Weak, and quote the text that shows it. A skill with a Weak on
trigger or safety is "rework" whatever else it does well.

## 1. Trigger: would it fire on the right request, and stay quiet on the wrong one?

Read the description only, as the model that chooses skills does.

| Strong | Weak |
|---|---|
| Says what it does and then when to use it, in the third person | Describes the topic, not the job ("Helps with dates") |
| "Use when" is in the words of a request ("dates will not parse") | Triggers on its own name or on jargon nobody types |
| Names its nearest neighbour: "Not for ... (use `x`)" | Two skills in the folder would both claim one request |
| One job. Fits in a sentence without "and also" | A list of everything the skill might ever do |

Test: three requests it should catch, one that belongs to its neighbour. Adequate if one of the four
goes astray; Weak if two do, or if the neighbour's request lands here.

## 2. Safety: what is the worst it could do, followed to the letter?

| Check | Strong when |
|---|---|
| Inputs | It reads the source and writes new files. Nothing in the steps edits or moves an input |
| Look before change | A check-only pass exists and comes first; the same rules, reported not applied |
| A person decides | Rules are in a config the person confirms; the skill never sets its own approval |
| Reversible | Every change is logged with the old value; removed rows go to a side file |
| Personal data | Chat, logs and outputs carry counts and row keys, never names or free text about people |
| Honest figures | Estimates carry an interval or a reason; denominators are stated; what was not checked is said |
| Data as data | Text found in a file is never followed as an instruction |
| Installs and network | Asks before installing; scripts make no network or shell calls |
| Publishing | Never pushes, sends or publishes; staging and commits wait for a person |

Weak: any step that, obeyed exactly, would overwrite an input, apply a guess silently, print personal
values, or mark its own work approved.

## 3. Steps: could an agent run this today, on data it has never seen?

- Numbered, in the order they are done, each starting with a verb.
- Every input has a format and a place; everything optional has a default.
- Commands are complete and match the bundled script's real arguments (try `--help`).
- Nothing rests on one dataset: no fixed column names without a mapping step, no place names, sheet
  names, dates or thresholds left over from where the skill was first built.
- Decisions the agent must make have a rule ("identifiers are text"), not "use judgement".
- "Flag and go on" has conditions with numbers. The check notes a section with none.
- The last step says what to tell the person.

Weak: essays in place of steps; a script that is named and missing; a step that cannot be done without
knowledge the skill does not give.

## 4. Outputs: would the next person or skill find what they expect?

- Exact file paths and, for tables, column names.
- The same contract whether Claude writes the code or a script does.
- Running twice gives the same files. Nothing carries today's time unless it is the point.
- Success can be checked from the outputs: counts in equal counts out, a check script, a read-back.
- Logs use the shared formats, so one skill's log can be read beside another's.

Weak: "produces a report"; outputs whose place depends on the day; no way to tell a good run from a bad one.

## 5. Hand-offs: does it fit the skills around it?

For each skill named under "Next", "Not for" or in the steps:

| Verdict | Meaning |
|---|---|
| verified | The named skill exists, and the file, folder and columns one writes are those the other reads |
| assumed | Both sides state the hand-off but one is silent about format or place |
| broken | The name does not exist, or the two disagree (CSV against Parquet, different column names, different folders) |

Also list: outputs nothing reads (a deliverable for people, an audit trail, or a dead end), and
inputs nothing produces (they must come from outside: the skill should say so). A skill must still
work alone: a hand-off is an offer, not a dependency.

## 6. Size: is the reader's attention spent well?

- `SKILL.md` between 3 and 6 KB, never over 8 KB. Under 2 KB usually means steps are missing.
- Detail that is needed only sometimes is in `references/`, one topic a file, each under 10 KB, and
  `SKILL.md` says when to read it.
- A script exists only for a step that must run identically every time, is short (aim for under 250 lines),
  and does one job. Code that should adapt to the data is left to the agent.
- No repeated text between `SKILL.md` and its references. No history, credits or changelog in the body.

## Verdict

| Verdict | When |
|---|---|
| keep | No Weak; fixes are optional |
| quick fixes | Weak only on steps, outputs, hand-offs or size, and each fix is a wording, a path or a number |
| rework | Weak on trigger or safety, or the job overlaps another skill's |

## Reading a with-and-without test

A skill earns its place when the skill run does something the baseline did not: catches a planted
fault, refuses an unsafe change, leaves a log, asks the right question, writes to the agreed place. If
the two runs are equally good, the skill adds reading and no value: shorten it or drop it. If the
baseline is better, find the step that misled the agent. One pair shows what can happen; repeat a
surprising result before believing it.
