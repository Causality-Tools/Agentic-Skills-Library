---
name: build-dashboard
description: Builds one self-contained dashboard file that opens offline - a summary first, charts with their intervals, filters that recompute from embedded aggregates, a data-quality section, a confidence rating for each figure, method, limits and sources, and a publication view - holding aggregates only and never a record. Use when asked for a dashboard or a situation-report page, an interactive page, a one-file view to share or a page people can filter. Not for a written report (use data-report) and not for clearing figures for release (use disclosure-check).
metadata:
  category: Report & publish
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A build-epi-dashboard, Team B teamb4-sitrep; and a demonstration dashboard built as a worked example"
---

# Build dashboard

Answers: **Can a reader explore these figures in one file, offline, and see how far to trust each one?**

## When to use

The measures are agreed and computed, and readers need to filter and compare them without a server.

Not for: a narrative write-up (use `data-report`); computing the measures (use `summarise-data` or
`time-series`); the intervals themselves (use `quantify-uncertainty`); deciding what may be published
(use `disclosure-check`).

## Needs

- Validated tables in `data/ready/`, or summary tables in `outputs/`, and the measure definitions.
- The reader, and what the figures could help them decide. Ask; do not invent.
- `config/build-dashboard.json` listing the `personal` column names of the source tables.
- Python with pandas. No other install: the page is plain HTML, CSS, JavaScript and SVG.
- The starter in `assets/`: `template.html`, `style.css`, `app.js`, and `data.json` as a worked example.
  Read [references/data-contract.md](references/data-contract.md) before step 2.

## Steps

1. **Look first.** State each measure as numerator ÷ denominator, the dimensions readers will filter by
   (at most 3 or 4), the period, and the data-to date. Count the smallest cell those dimensions give.
2. **Write a generator**, `outputs/build-dashboard/src/generate.py`, that reads the tables and writes
   `data.json` to the contract: additive cells only (counts, numerators, denominators per combination of
   dimensions), never a finished estimate per cell and never a record. Mark the periods still filling
   as `incomplete`. Put the interval formula in one function, copied to the letter from the contract.
3. **Give the page its test.** In `expect`, the generator writes its own figure, worked out from the
   records, for every measure over the whole dataset and for 2 or 3 filtered selections.
4. **Fill the fixed parts** in `data.json`: title, `synthetic` true or false, what the figures could
   help decide, method, limits, sources, the quality checks with their counts and denominators, and
   the confidence rule from `quantify-uncertainty`. If `method-check` tested the intervals, quote it.
5. **Copy the starter** into `outputs/build-dashboard/src/` and adapt it. Keep the order of sections. Add a
   chart only for a question the reader has. Every chart gets a caption saying what, for whom, which
   period and what the shading is; every estimate shows its interval, or the reason it has none.
6. **Publication view.** Take the table cleared by `disclosure-check` (`<table>.published.csv`) and
   its rules into `publication`, with `null` for a withheld figure. Without it, leave `publication` out.
7. **Check, then build.**
   `python scripts/build.py --in outputs/build-dashboard/src --out outputs/build-dashboard --config config/build-dashboard.json --check`
   then the same without `--check`. Add `--public` for the file that leaves the team: it holds only
   the publication block. A refusal names its cause; correct the generator or the page, never the check.
8. **Open the file** with the network off. Check: no warning banner; each filter changes the summary,
   the charts and the table together; light and dark both read; the keyboard reaches every control;
   wide tables scroll inside themselves; three figures agree with their source tables.
9. **Leak scan before it is shared.** When `protect-personal-data` is installed and the project has
   `config/protect-personal-data.json`, run that skill's leak scan over the built file and `src/`, by its own
   documented command: `python <its folder>/scripts/leak_scan.py --in <what is about to be shared> --source
   <the stage folder its plan was applied to> --config config/protect-personal-data.json --out logs`. It must
   end `LEAK SCAN CLEAN`. On a hit, stop and follow that skill's step for a failed scan. With no such skill or
   plan, say in the reply that no leak scan was run.
10. **Reply** with the path, the build's summary line, the scan's last line, the headline as the page gives
    it, what was not shown and why, and what a person must check. Say that publishing is their decision.
    Add one dated line to `logs/decisions.md`: what was built, from which tables.

## Outputs

| File | What it is |
|---|---|
| `outputs/build-dashboard/dashboard.html` | The analyst page: one file, no network, aggregates only |
| `outputs/build-dashboard/dashboard-public.html` | With `--public`: the publication view and nothing else |
| `outputs/build-dashboard/src/` | `generate.py`, `data.json`, `template.html`, `style.css`, `app.js` |

`data.json` holds `meta`, `dims`, `view`, `measures`, `cells`, `expect`, `confidence`, `quality` and
`publication`, as the contract sets out.

## Rules

- Aggregates only. No row per person, event or record, no `_row`, no names, no free text from the data.
- Nothing loads from outside the file: no fonts, map tiles, script libraries, images or analytics.
- One formula. The page recomputes from the cells with the generator's own function; it never holds
  a second, pre-computed answer that a filter could contradict.
- A figure below the minimum count is not drawn and says why. Estimates are filtered, never summed.
- "Synthetic data" is stated in the header and in the caption of every chart and table on invented data.
- Colour never carries meaning alone: ratings have a word, series have labels, every chart has its
  numbers in a table. A recent, still-filling period is shaded and never described as a fall.
- A section that does not follow the filters says so.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

`build.py` checks the rules with a name. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. `build-refused` cannot be accepted. For the other two, a person adds
the name to `"accept"` in `config/build-dashboard.json`. Never add it yourself.

- `build-refused`: the build names a problem. Ask when it still refuses after 2 corrections.
- `small-cells`: more than 20% of cells fall below the minimum count. Use fewer or coarser dimensions.
- `file-too-large`: the file would pass 5 MB. Also ask when the cells would number more than 20,000.
- The page shows its warning banner, or the leak scan of step 9 finds something.
- A requested view needs record-level detail, a map background or any other outside resource.
- The person wants the public file and `disclosure-check` has not cleared a table.

## Next

`disclosure-check` before anything is published; `result-review` before the page informs a decision;
`publish-to-wiki` to link it from the project's pages.
