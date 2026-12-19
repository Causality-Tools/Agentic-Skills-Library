# The run record: approvals, promotion and what is out of date

Read this before recording an approval, before promoting tables to `data/ready/`, and when `--check` says a
stage is out of date. The record is `logs/run.json`, written only by `scripts/run_state.py`.

## Recording an approval

A gate is a person's decision. The helper records an approval; it never makes one. There are two routes, and
both write the same four fields on the stage and one line in `logs/decisions.md`.

| Route | Command | Who runs it |
|---|---|---|
| In words | `run_state.py --out . --approve <skill> --by "<name>" --words "<their exact words>" [--on YYYY-MM-DD]` | Claude, straight after the person replied |
| At a terminal | `run_state.py --out . --approve <skill> --by "<name>"`, then the stage name typed back | the person, in their own terminal |

The route in words, step by step:

1. Show what the gate covers: the files, the counts, the open questions (`stages.md` lists them gate by gate).
2. Ask one plain question: "Do you approve `<skill>`, so that the next stage can run?"
3. Read the reply. It is an approval only if it says yes to this gate, without a condition. "Looks fine but
   fix the dates first", "ok I guess?", a thumbs-up to a different message, and no reply at all are not
   approvals: do what was asked, or ask again.
4. Record it with the reply quoted word for word in `--words` and the person's own name in `--by`. If you do
   not know their name, ask. `--on` is the day they said it, when that is not today.
5. Say that it was recorded, and where.

Never write the words for the person, tidy them, translate them or shorten them to "approved". Never reuse an
approval given for another stage or an earlier version of this one. The helper refuses an empty name or empty
words (exit 2) and approves nothing; it cannot tell whether the words are an approval, so that judgement is
yours and it must be strict.

| Field | Holds |
|---|---|
| `approved_by` | the person's name, as given |
| `approved_on` | the day they approved, `YYYY-MM-DD` |
| `approved_words` | what they said, word for word; empty for the terminal route |
| `approved_how` | `said in words, recorded for them` or `typed at their own terminal` |

An approval holds only while the files the stage recorded stay byte for byte as they were. Recording the stage
again with the same files keeps it; with different files the stage is `awaiting approval` again.

## Promotion to data/ready/

`run_state.py --out . --promote <folder>` copies every table of the folder to `data/ready/` and writes each
copy's SHA-256 under `ready` in the record. It refuses (exit 2, nothing copied) unless all of these hold:

- `data-validate` is recorded `done`, or `approved` where the plan makes it a gate;
- the `validation.json` it recorded is unchanged and its verdict is `ready`;
- the folder holds exactly the tables `data-validate` judged, each byte for byte the one it fingerprinted.

After that, `--check` compares `data/ready/` with the record on every run. A promoted table that changed or is
gone is a blocker: promote again from the judged folder, or validate again. A file in `data/ready/` that was
never promoted is printed as a note; ask where it came from.

## What makes a stage out of date

Each record keeps two counts of the run's own clock, which moves on by one each time a record is written:
`seq`, when the stage was last recorded, and `changed`, when the files it recorded last differed from the time
before. A stage is out of date when an earlier stage's `changed` is later than its own `seq`.

- Recording an earlier stage again with the same files (the same bytes) changes nothing for the stages after
  it, whatever the note says. They stay current and gates stay approved.
- Recording it with different files makes every later recorded stage out of date. `--check` lists them and
  exits 1. Run each again, in order, and record it; a stage whose own files come out the same keeps its
  approval, and the ones after it still need running.
- A stage that records only reports (`data-profile`, `data-model`, `data-validate`) counts like any other: if
  its reports changed, what was decided from them may have changed too.
- Records written before stages were numbered are numbered from the time they were recorded.

`--check` exits 1 on any of: an input changed or gone, a recorded output changed or gone, a promoted table
changed or gone, a failed stage, a stage out of date.
