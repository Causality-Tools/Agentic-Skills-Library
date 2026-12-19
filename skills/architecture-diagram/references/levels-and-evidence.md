# Levels, proof and drift

Read before the survey.

## The three levels

A picture answers one question for one kind of reader. Choosing a level is choosing which.

| Level | The question | A box is | An arrow is | Usual count |
|---|---|---|---|---|
| 1, surroundings | What is this system, who uses it, and what does it depend on? | The system (one box), a kind of person, another system | Who uses or calls whom, and for what | 4 to 8 boxes |
| 2, main parts | What are its parts, and how do they talk? | Something that runs or ships on its own: an application, a service, a background job, a store of data, a queue, a page that runs in a browser | A call, a message, a read or a write that crosses between parts | 5 to 12 boxes |
| 3, inside one part | How is this one part organised? | A module or a group of files with one job | One module using another | 5 to 12 boxes |

- At level 2, the things outside the system from level 1 stay as boxes at the edge, so the reader keeps
  their bearings. At level 3, the neighbouring parts from level 2 do the same.
- A library the code merely uses is not a box at level 1 or 2. It becomes one only when the readers must
  know it (a database driver does not; the database does).
- If one level needs more than 15 boxes, group them, or go up a level and draw one picture per part.
- Classes, functions and fields are below level 3. Code shows those better than a picture does.

## Where proof is found

Read what declares the system before what describes it. For each box or arrow, keep the strongest proof.

| To prove | Look in | Strength |
|---|---|---|
| A part exists | A build or package file with its own entry point; a start-up file; a deployment or container file; a manifest that registers it | Strong |
| A part exists | A folder with a name that suggests it | Weak: open the files |
| A store of data exists | A connection setting with code that uses it; a schema or migration folder; an infrastructure file that creates it | Strong |
| Another system is used | A client for it with an address or a setting; a declared dependency together with a call | Strong. A declared dependency with no call is weak |
| An arrow from A to B | In A: the call, the import, the message sent, the query. Or a routing or registration table naming both | Strong |
| An arrow from A to B | Only B's side found (a handler nobody is seen to call) | Weak: list it under "Left out" unless A's side is found |
| A kind of person uses it | The interface they use proves that someone does. Which kind of person comes from sign-in and roles in the code or settings, or from the person asking | Strong for "someone", weak for which kind |
| Something is planned | A decision, a backlog item or a roadmap page that says so, with no code yet | Enough for `planned` only |

- Proof is written as `path:line`, a file and the setting in it, or `page#heading`, relative to the
  repository. Never a whole folder.
- Tests are good proof that an exchange happens, and poor proof of what runs in production.
- Switched-off code (behind a setting that is off, or reached from nowhere) is not `exists`. Say what it
  is in "Left out", or show it as planned if a doc says it will come back.
- Generated and vendored files are not read as proof of the system's own parts.
- A README can be out of date. When it and the code disagree, that is a finding to report, and a question.

## Labels

- A box: its name as the code or the team says it, then one line on what it does. Not the technology
  alone: "Order service · takes and prices orders", not the name of a framework.
- An arrow: a verb and what moves, from the starter's side: "asks for prices", "saves orders", "sends
  receipts". Add the way it travels only when the readers need it.
- People are roles: "a customer", "an operator". Never a person's name.
- Nothing secret or specific to one installation: no address, account, key or machine name.

## How sure

In the reply, say for each box and arrow whether the proof was strong or weak, how much of the code was
read (which folders, which were skipped), and what could not be opened. A picture from a part-read system
says so in its title or its inventory.

## Drift verdicts

A drift check compares what a diagram claims with what the code proves today.

| Verdict | Means | Usual change proposed |
|---|---|---|
| `holds` | Drawn, and proved as drawn | None |
| `renamed` | The same thing under another name | Change the label |
| `changed` | Still there, but it does something else, or the arrow now runs another way | Change the label or the arrow |
| `gone` | Drawn, and no proof found | Remove it, after asking: it may live in code that was not read |
| `missing from the diagram` | Proved, at this level, and not drawn | Add it |
| `planned, now built` | Drawn dashed, and now proved | Make it solid |
| `cannot tell` | The proof would be in something not readable here | Ask |

- Check the diagram at its own level. Something missing that belongs to a lower level is not drift.
- Give counts by verdict first, then the table, then the proposed changes as a list a person can accept
  or refuse one by one.
- A diagram with no source file cannot be repaired, only redrawn: say so, and propose an inventory.
