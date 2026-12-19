# Designing a generator

Read this before changing the template's structure, adding reference data, or deciding how large a planted effect
must be.

## The five parts, and why each is there

| Part | In the template | Why |
|---|---|---|
| Seed | `SEED` | the same data on every machine and every run, so a test that failed can be run again and a figure in a demo does not change overnight |
| Invented settings | `SETTINGS` | one place where a reader sees everything that was made up. A number buried in the code is a claim nobody reviewed |
| Reference data | `REFERENCE` | the only real data allowed in, each with publisher, licence and date. Empty is the normal case |
| Planted answers | `step`, `failed_share`, `mess` in the settings; `planted` in `truth.json` | data with a known answer can test a method. Data without one can only decorate a demo |
| Label | `label`, the README, `synthetic: true` | invented data that loses its label gets quoted as fact |

## Invented is not fitted

The line that matters: **did anyone look at real records to choose this number?**

| Allowed | Not allowed |
|---|---|
| "about 1 request per 50 staff a day", from the brief or common knowledge | the mean of the real `requests` table |
| round numbers a person typed | a histogram, a correlation or a model estimated from real rows |
| the real table's column names and types, if the person agrees | real rows with names swapped, shuffled columns, or added noise |
| public statistics, cited in the settings | a "synthetic twin" trained on the data |

Why so strict: fitted data carries its source with it. Rare combinations, outliers and small groups come through,
and a model trained on records can give some of them back. Showing that this has not happened is specialist
work with its own measures. This skill makes data that is safe by construction: nothing real went in.

If the code lists in real data are themselves sensitive (the name of a small team, a rare category), invent those
too.

## Reference data

Good uses: boundaries and place names, a calendar of working days, a public list of categories, a currency table.
They make a demo recognisable without making any record real.

- Record, in `REFERENCE` and so in `truth.json` and the README: the file, what it is, the publisher, the licence
  and the date retrieved. Add the attribution line the licence asks for wherever the data is shown.
- Keep the files in their own folder. Do not edit them.
- Use the shape, not the signal. If a public file lists where real events happened, it may supply places for
  invented things to be, with repeats removed so that real volumes do not steer the invented ones. It must not
  supply how many invented events happen where.
- A licence that bans redistribution, commercial use or changes may rule the use out. Ask.

## Randomness that repeats

- One named stream per part: `stream("people")`, `stream("events")`, `stream("mess")`. Adding a column to one part
  then leaves the others unchanged, and old tests keep passing.
- Do not let run order, the time, the machine or the folder leak in. Typical causes of two runs differing: looping
  over a set, reading files in directory order, the current date, a random call outside the named streams, floats
  printed at full precision on different platforms. Sort, fix the start date in the settings, round on writing.
- The template uses the standard library's generator, whose output for a given seed is stable across versions.
  Other libraries may change theirs between releases: `truth.json` records the Python version for that reason. If
  you use another library, record its version too.
- Keep the generator fast enough to run in a test: seconds. Lower the sizes in the settings, not the realism.

## Planting answers

| To test | Plant | Record |
|---|---|---|
| change detection, before and after | a step in a rate from a known day, in one group only, so the other groups are the comparison | day, group, factor |
| comparing groups | a different rate or share in one group | the share per group |
| lag and late arrival | a delay between "happened" and "recorded", with the latest records not yet arrived | the delay's distribution |
| duration analysis | a known distribution of time to finish, with unfinished items at the end | median and spread |
| cleaning skills | exact duplicates, conflicting copies, impossible dates, placeholders, misspellings, swapped coordinates | the count, and the identifiers of the rows |
| disclosure checks | categories with very few rows | which, and how many |

Three habits:

1. **Set and realised.** A setting of 20% gives 27% in a small sample. `truth.json` holds both: the setting says
   what was meant, the realised value is what a perfect method should find in this file.
2. **Big enough to find.** Before relying on a planted effect, look for it with the crudest method (a count before
   and after, a share per group) under three different seeds. If the crude method misses it, a test built on it
   will fail by chance. Make the effect or the data larger.
3. **Keep the truth away from what is tested.** The method, the model or the person being tested must not be able
   to read `truth.json` or the settings block. Put the data in one folder and the truth in another.

Messy data needs a clean twin: build the clean table first, derive aggregates and truth from it, then add faults
to a copy. The template does this in `add_mess`. Where this library is installed whole, its own test fixture
generator (`tests/make_fixture.py`) is a second worked example of the same pattern.

## Invented people

- Names: short lists of first names and surnames combined at random. Any combination can match a real person by
  chance, which is one more reason the label must travel with the data.
- Identifiers start with the label (`synthetic-P0042`), so a single row pasted into a chat still says what it is.
- Emails use `example.com`, `example.org` or a `.example` or `.test` name, which are reserved and cannot belong to
  anyone. Phone numbers use ranges set aside for fiction, such as 555-0100 to 555-0199 in North America. Other
  countries publish their own reserved ranges.
- No real addresses. Invent street names, or use area names from a reference file with invented house numbers.
- Do not make invented people fall into real small groups, such as a named real team of three.

## What leaves the generator

- **For tests:** record-level tables, kept with the project. They are fixtures.
- **For anything shown** (a dashboard, a slide, a page): aggregates only. A row-level table of invented people
  looks like a leak to anyone who meets it without context, and gets treated as one. Write the summary tables the
  display needs and nothing finer.
- **The label on a display** has four places: a banner or badge that stays visible, the title or caption of every
  chart and table, tooltips, and the footer with the reference data's attribution. One statement of what is real
  and what is invented: "Synthetic records on public boundaries. Every person, team and event is invented."
- A published synthetic table of counts does not need `disclosure-check`: nobody is in it. Showing how suppression
  would look is still a good use of a demo.
