---
name: protect-personal-data
description: Makes a table about people safer to analyse or hand on - classifies every column as a direct identifier, indirect identifier, sensitive, free text or safe, then drops, pseudonymises with a keyed hash, generalises or keeps each one, keeps the key in private/, and scans every output file for values that should be gone and for email and phone shapes. Use when asked to anonymise, pseudonymise, de-identify, redact or mask data, or before row-level data about people leaves the team. Not for small counts in published tables (use disclosure-check) or for invented data (use synthetic-data).
metadata:
  category: Protect privacy
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A data-anonymisation, Team B pii-redaction"
---

# Protect personal data

Answers: **what in this table could identify a person, what was done about each column, and is anything left?**

## When to use

- Row-level data about people (staff, customers, callers, respondents) will be analysed widely, shared or exported.
- Any output is about to leave the team: run the leak scan on it, whoever made it.
- Not for assessing a whole system's privacy risks before it is built (`privacy-impact`), or interview notes and
  transcripts (`user-interviews`).
- Not for totals and counts that could reveal one person (`disclosure-check`). Not a legal opinion: who may see what
  is decided by a person who knows the law and the agreement the data came under.

## Needs

- The cleaned tables with `_row`: the last cleaning stage's folder (normally `data/work/find-duplicates/`) or one
  CSV. Clean first: one person spelled two ways gets two codes, and only ISO dates can be generalised.
- Any column classed other than `safe` here must be listed under `personal` in the config of each cleaning skill
  that touched it, and that skill run again. Its log lines then hold `[changed]`; until then the leak scan fails on `logs/`.
- Who will receive the result and for what. That decides how much is dropped and generalised.
- Python with pandas. [scripts/pseudonymise.py](scripts/pseudonymise.py) applies the plan;
  [scripts/leak_scan.py](scripts/leak_scan.py) checks the result.
- A person confirms the classification of every column. A wrongly classed column is how personal data leaks.

## Steps

1. **Classify every column of every table**, `<col>__clean` and `<col>__flag` included, from its name, its description and a look at its values (look, never quote). Read
   [references/classify-columns.md](references/classify-columns.md) for the cues and the hard cases.

   | Class | What it is | Actions allowed |
   |---|---|---|
   | `direct` | identifies a person alone: name, email, phone, address, account or staff number | `drop`, `pseudonymise` |
   | `indirect` | identifies in combination: dates, age, place, job, team | `drop`, `generalise`, `pseudonymise`, `keep` |
   | `sensitive` | harms if linked to a person: health, pay, grievance, score | `drop`, `generalise`, `keep` |
   | `free_text` | notes and comments, which hide names and numbers | `drop`, `scan` |
   | `safe` | nothing about a person | `keep`, `drop` |

2. **Choose an action per column** and draft `config/protect-personal-data.json` from
   [assets/protect-personal-data.json](assets/protect-personal-data.json). Drop what the purpose does not need.
   Pseudonymise what must still link rows or tables. Generalise indirect identifiers: dates to month, ages to
   bands, places to regions. Drop free text unless it is needed; `scan` keeps it but removes any cell holding a
   known identifier, an email or a phone number.
3. **Ask, in one message:** show the table of column, class, action and reason, with counts and no values. Ask about
   every column you were unsure of. The person corrects it and sets `"confirmed": true` with their name in
   `confirmed_by`. A yes given in words is recorded, never inferred: `data-project-layout`'s
   `scripts/record_confirmation.py --config config/protect-personal-data.json --by "<name>" --words "<their exact
   words>"` sets the flag and writes `confirmed_by`, `confirmed_on` and `confirmed_words` beside it.
4. **Check.** `python scripts/pseudonymise.py --in <stage folder> --out data/work/protect-personal-data --config
   config/protect-personal-data.json --check`. It writes nothing. Read the count per column, the values that could
   not be generalised, and the number of rows in groups smaller than `k` on the indirect identifiers left.
5. **Apply.** The same command without `--check`. On first use it makes the key in `private/pseudonym.key`, adds
   `private/` to `.gitignore`, and never prints it. Tell the person where the key is and that it must be backed
   up and never shared. Read [references/keys-and-leak-scan.md](references/keys-and-leak-scan.md) before
   handling the key or reading a failed scan.
6. **Leak scan, every time, on everything that will be used or shared:** `python scripts/leak_scan.py --in
   data/work/protect-personal-data outputs logs --source <the stage folder given at step 4> --config
   config/protect-personal-data.json --out logs`. It must end `LEAK SCAN CLEAN`.
7. **A failed scan:** fix the file that leaks and scan again. Never edit the scan's inputs or lower its settings
   to pass. A file it cannot read (an image, a PDF) fails the scan until a person has opened it and listed it
   under `leak_scan.checked_by_eye`.
8. **Report** counts and column names only: columns per action, rows in small groups, the scan result, where the
   key is. Record the classification and who confirmed it in `logs/decisions.md`.

## Outputs

- `data/work/protect-personal-data/<table>.csv`: `_row`, then the columns left. A pseudonym is `<domain>-<16 hex characters>`,
  the same for the same value in every table and run. A removed free-text cell reads `[removed]`.
- `logs/leak-scan.csv`: `file, where, check, hits, rows`. One line per file scanned and one per place something
  was found, with row keys, never the values. A `same_name_as_dropped` line is a note, not a hit: a header shares
  a dropped column's name and holds none of its values.
- `logs/changes.csv`: one row per changed cell with `old` and `new` as `[changed]`; a dropped column is one row
  with `_row` `*`. `logs/issues.csv`: small groups, and columns where over 5% could not be generalised.
- `private/pseudonym.key`: never committed, never published, never printed.

## Rules

- Never print, quote or log a personal value, a pseudonym next to its original, or the key.
- Never use a plain hash: names and numbers can be guessed and hashed again. Only the keyed hash.
- Every column is classified. An unlisted column stops the script; a `direct` column cannot be kept.
- A value that cannot be generalised becomes blank. It is never passed through.
- The result is pseudonymised, not anonymous. With the key, or with enough indirect identifiers, a person can be
  found again. Say so wherever the table goes.
- `_row` links back to the raw table. Drop it before a table leaves the team.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- A column cannot be classified, or a `safe` column turns out to hold names, numbers or notes.
- More than 5% of rows sit in groups smaller than `k` (default 5) on the indirect identifiers left: generalise
  further or drop a column, and ask which.
- More than 5% of a column's values could not be generalised.
- The leak scan finds 1 or more hits, or 1 or more files it could not read, after one round of fixes.
- The key file is missing but pseudonymised tables exist: a new key would break every link to them.

## Next

`data-validate` on the protected tables. Later, `disclosure-check` for any table of counts made from the
result, and `export-dataset` to hand the tables over.
