---
name: synthetic-data
description: Makes invented data for demos, tests and method checks - a generator with a seed, one block holding every made-up setting, real public reference data only where its licence allows and is named, nothing copied from or fitted to real records, planted known answers recorded in a truth file, and the word synthetic wherever the data is shown. Use when asked for fake, dummy, mock, sample, demo or test data, a fixture, or data with a known answer to test a method on. Not for hiding identities in real data (use protect-personal-data) or for scoring a method against the truth (use method-check).
metadata:
  category: Protect privacy
  version: "0.2"
  origin: "New in this library"
---

# Synthetic data

Answers: **what data can we show, share and test on that is about no real person or event, and what are its true answers?**

## When to use

- A demo, a dashboard mock-up, a training exercise or a test needs data and the real data cannot be used.
- A method needs data whose right answer is known in advance (`method-check` then scores it).
- A skill or a pipeline needs a small messy fixture with a known number of faults.
- Not for "make the real file safe to share": that is `protect-personal-data`. Not for data shaped by fitting
  to real records: see Flag and go on.

## Needs

- What the data is for, and what it must be able to show or test: the tables, the columns, the answers to plant.
- Python 3.10+, standard library. The template is [assets/make_synthetic.py](assets/make_synthetic.py).
- From a person: the settings (sizes, rates, the planted effects), and approval of any real reference data.
- Read [references/generator-design.md](references/generator-design.md) before changing the template's structure,
  adding reference data, or choosing how big a planted effect must be.

## Steps

1. **Write down the purpose and the planted answers first.** For each thing the data must show, one line: what is
   planted, where, how large. Examples: "40% fewer events in one group from day 120", "one group fails twice as
   often", "8 exact duplicate rows", "6 impossible dates".
2. **Copy the template** into the project as `scripts/make_synthetic.py`. Rename its tables and columns to suit.
   Keep its five parts: the seed, the settings block, the reference list, the planted answers, the label.
3. **Fill the settings block.** Every invented number and name goes there and nowhere else. Choose values from
   the brief, from public knowledge or as plain round numbers. Never open the real data to choose them.
4. **Reference data, only if needed.** Real public data may give the shape of the world: area names, a calendar, a
   code list. For each file record what it is, the publisher, the licence and the date retrieved, and check the
   licence allows this use. Never use records about people, and never let real event data steer what the
   invented records do.
5. **Ask, in one message:** show the settings and planted answers as a table and ask the person to confirm or
   change them, and to approve each reference file.
6. **Generate.** `python scripts/make_synthetic.py --out data/work/synthetic-data`. For anything that will be shown outside
   a test, add `--aggregates-only`: only summary tables are written. `--seed <n>` gives another dataset from the
   same settings: `method-check` makes one per run this way, each into its own folder.
7. **Check the generator, every time it changes:**
   - run it twice into two folders: every checksum it prints must match;
   - find each planted answer by a crude count (duplicates, bad dates, the rate before and after the step) and
     compare with `truth.json`;
   - confirm the label is in every data file's name and every identifier, and that no name, email or phone could be real.
8. **Label wherever shown.** Every table title, chart caption, tooltip, page header and footer made from the data
   says "synthetic", and says what is real (the named reference data) and what is invented (everything else).
9. **Hand over** the generator, the output and `truth.json`. When the data tests a method, a model or a person,
   keep `truth.json` out of the folder they read.

## Outputs

- `scripts/make_synthetic.py`: the generator, kept with the project so the data can be rebuilt.
- `<out>/<label>_<table>.csv`: record-level tables, with planted faults, for tests.
- `<out>/<label>_<summary>.csv`: aggregate tables. With `--aggregates-only` these are the only data written.
- `<out>/truth.json`: `synthetic: true`, the seed, the Python version, every setting, the reference list, row
  counts, each planted answer as set and as it came out, and the identifiers of rows carrying planted faults.
- `<out>/README.md`: states that the data is synthetic, the seed, and the reference data used.

## Rules

- Never copy, sample, shuffle or perturb real records, and never fit a distribution to them. Real data may supply
  column names and types, with the person's agreement, and nothing else.
- Never use a real person's name, a real email domain or a dialable phone number. Use `example.com` and number
  ranges reserved for examples.
- Never use the current date or time, unseeded randomness, or anything that changes between runs.
- Never present synthetic output as a finding. A number from invented data says nothing about the world.
- Only aggregates leave the generator for display. Record-level synthetic rows stay with tests.
- Never mix synthetic rows into a real table, or write them into `data/raw/`.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

- The request is for data "like" a real dataset, with its distributions or correlations. Fitted data can leak the
  records it was fitted to, and needs its own privacy assessment. Offer invented settings instead.
- A reference file has no stated licence, a licence that forbids the use, or holds records about people.
- Two runs with the same seed differ in even 1 byte.
- A planted effect cannot be found by a crude count in 3 out of 3 seeds: it is too small for the size of the data.
- The data will be shown without a label, or in a place where it could be taken for real.

## Next

`method-check` to test a method against `truth.json`. `build-dashboard` or `data-report` to show it, labelled.
