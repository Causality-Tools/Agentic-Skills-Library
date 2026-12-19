# Writing a data report: the rules

Read this before writing the text. The check script enforces the first section; a person has to keep the rest.

## Numbers the check can trace

- **Cite every figure.** Put `[T1]` in the same paragraph, bullet or table lead-in as the number. A table
  takes the citation of the sentence just above it. A heading takes the citations of its section.
- **Shown as the table holds it, or rounder.** `0.1563` in the table may be written 15.6% or 16%, never
  15.63%. Thousands take a comma (`7,848`). Percentages take no decimals, or one below 10% and where the
  interval is narrower than a point.
- **Not traced:** whole numbers under 10 (write them as words where you can), dates, months, years, an
  interval level ("95% interval"), "per 1,000". Settings such as a 30-day window go in the config's
  `allow` list, and in the Methods section.
- **Worked out in the text.** Avoid it: add the figure to a table instead, as the "what changed" step
  does. If one remains (a ratio of two cited figures), list it under "Derived figures" with its rule
  and the tables it came from. A person checks each of these.
- **No table, no figure.** Say it in words, or leave it out and list it under "Not computed".

## The first screen

- The title names the subject, the scope and the period. Never a file name.
- Under it: data-to date, issue date, status, previous issue.
- Headline: three to five bullets, each opening with a bold sentence that carries the message. The
  last one says what is not yet known or how far to trust the rest. Write the headline last; every
  claim in it must also appear, with its figure, in a section below.
- A reader with one minute reads only this. It must be true on its own.

## Saying what the figures show

- **A count beside every rate**, with the denominator: "19.7% (607 of 3,086)". State what the
  denominator leaves out.
- **Every estimate with its interval**, its date and what kind of figure it is. A count of everything
  received has no interval: say that once, in Methods.
- **A difference is real only if the intervals say so.** If two intervals overlap, write "the data does
  not separate them", not "higher".
- **Recent periods are incomplete.** Records are still arriving, so the latest counts will rise. Mark
  those periods in every table and figure, and never describe them as a fall, a slowdown or a peak.
  Judge a trend from complete periods, or from a lag-adjusted series if one was made.
- **Compare like with like.** Never a part period against a full one; never two groups counted by
  different rules.
- **Blank is not an answer.** Show "unknown" as its own row. A blank end date is not "still open"
  unless the data dictionary says so.
- **Small groups.** Do not open with the area or group that has the highest rate if it rests on few
  records. Show its count, and say the rate is unstable.
- **One view per question.** Where a specialised analysis answers a question, show its result and
  leave out the cruder one. If two analyses count differently, give both once under Data quality and
  say why they differ. Change neither.
- **A figure travels with its limits.** Put the analysis's own stated caveat beside its figure, and
  the verdict of any review of it.

## Saying what it may mean

- Keep it in its own sentence or paragraph, after what the data shows. Use "may", "suggests", "is
  consistent with". Give the other explanations the data cannot rule out.
- Actions are suggestions for the people who decide ("Consider...", "Confirm..."), each tied to a
  figure in the report.

## Figures and tables

- A figure's title states the takeaway. Its caption gives what is shown, the period, the source table
  and what any shading means. Every image has alt text that says what a reader who cannot see it needs.
- Same measure, same colour, same axis wording everywhere. No second y-axis. Label lines directly when
  there are four or fewer.
- Tables: right-align numbers, a total row, at most about 15 rows in the body of the report. Longer
  tables are named in Sources and left as files.
- "Synthetic data" in the caption of every table and figure that shows invented data.
- A withheld figure is shown exactly as the published table shows it (`[c]`), with one line saying
  what the mark means. Never work a withheld figure out from a total, and never quote the total and the
  other parts in a way that lets the reader do it.
- A map is drawn by the build script from the boundary file and classes `spatial-summary` wrote, and
  saved as an image in `figures/`: a rate or a density for areas of unequal size, small counts hatched,
  no background loaded from the network. The table behind it is cited like any other.

## The back of the report

- **Data quality:** what was received, what was left out and why, completeness of the key columns,
  duplicates removed, incomplete periods, and every measure that could not be computed with the
  column or table that was missing. The reader must never find a measure silently absent.
- **Methods:** which records, which date, each measure as numerator ÷ denominator in words, the
  interval method, the scripts.
- **Limits:** what the data cannot show; what was assumed and what would change the headline; what
  could not be checked.
- **A person must check before this is used:** a list that fits this report. Always: the headline
  figures against a known total; each trend statement; that nothing identifies a person.

## Style

Short sentences, plain words, British spelling. No abbreviation the reader has not been given. Say "about"
only when the figure is rounded. Write the report the data supports, not the one last issue's layout
suggests: drop a section with nothing to say, and add one the findings need.

## Options of the check

`check_report.py --in <report> [--config <file>] [--out <folder>] [--check]`: with `--out` it writes
`report_check.csv`; `--check` is accepted and changes nothing, since the script only reads. Config keys, all
optional: `personal` (column names), `allow` (numbers that are settings), `sections` (the headings a report
must have, in order), `max_rows` (500: a cited table with more rows is taken as record-level), `accept`.
