# Chain tests

`tests/check_skills.py` checks each skill against the conventions. These tests check what it cannot: that the data
skills still work **one after another**, each reading what the one before wrote. They run every bundled script by
its documented command on the invented fixture, and compare what was found with what was planted.

## Run

```sh
bash tests/chain/run_prep.sh <work>/prep                                        # the preparation chain
bash tests/chain/run_analysis.sh <work>/joined --from <work>/prep/project       # the analysis chain on its output
bash tests/chain/run_analysis.sh <work>/plain                                   # the analysis chain on plain intake output
python3 tests/chain/compare.py <work>/prep <work>/prep-again                    # do two runs agree?
```

Each work folder must be new or empty, and outside the library. A run leaves there its project (`project/`), a
stand-in wiki (`wiki/`, analysis only), the copy of `skills/` it ran, `exits.tsv` (every command with the exit
code wanted and the one it gave) and `verdict.txt`. Nothing is written in the library. Run them after changing any
script, any output's columns or file names, or CONVENTIONS.

Needs what the skills need (Python 3.10+ with pandas, numpy, scipy, openpyxl, pyarrow) and `node` for the dashboard
page. Set `PYTHON` to use another interpreter. No network, nothing installed.

| Run | Skills, in order | Time |
| --- | --- | --- |
| `run_prep.sh` | data-project-layout, data-intake, data-profile, schema-map, data-model, clean-dates, clean-values, clean-locations, find-duplicates, protect-personal-data with its leak scan, data-validate, the copy to `data/ready/`, export-dataset, all recorded by data-pipeline | about half a minute |
| `run_analysis.sh` | summarise-data, time-series, reporting-lag, durations, outcome-rates, spatial-summary, estimate-effect, forecast, quantify-uncertainty, method-check (with synthetic-data), result-review, disclosure-check, data-report, build-dashboard, publish-to-wiki | about 6 minutes, 4 of them the 100 invented datasets of method-check (`--runs 20` is quicker and scores less) |

With `--from`, the analysis carries on in a copy of the prepared project: it reads `data/ready/` under the renamed
columns and their `__clean` twins (`occurred_on__clean`, `logged_on__clean`, `finished_on__clean`, `team`,
`region__clean`, `headcount__clean`), its log lines follow the preparation's, and it ends with the preparation's
leak scan over everything the analysis wrote. This is the real end-to-end path. Without `--from`, the fixture
goes through data-intake only and the analysis reads the columns as they arrived.

## The verdict

Each run ends with a verdict and exits 0 only if every line of it holds:

- **Exit codes.** Every command gave the code wanted. That is 0, except where the step is a refusal or a blocker by
  design (an unconfirmed config is refused with 2; a repeated key is a blocker, 1). The scripts say which.
- **The log contract, after every stage.** `logs/changes.csv` and `logs/issues.csv` keep one header with the exact
  columns of CONVENTIONS, a full UTC `when` on every line, and no skill's lines fall, change or move, except that a
  skill may replace its own lines on a rerun and a person may change a status.
- **Nothing written where it does not belong.** No file appears or changes inside `skills/`, no bytecode is left,
  and `outputs/` holds only folders named after a skill.
- **Found against planted** (`tests/fixtures/truth.json`), read from the project's files, never from what a script
  printed. Preparation: 10 exact copies, 6 identifiers with conflicting rows, 7 requests closed before they were
  opened, 11 impossible dates, 18 placeholders, site S03 swapped and S05 out of range; the leak scan clean, and
  refusing (exit 2, `LEAK SCAN FAILED`) when given an empty folder; data-validate's verdict `ready`. Analysis: the
  failure shares of groups A and B within 0.02 of 0.12 and 0.20, the 95% interval of the effect ratio containing
  0.60, the change day of the confirmed plan. Each chain is judged only on the planted answers it can see.

Two runs write the same files: every seed is fixed, and so are the days written into decisions and reports
(`ASOF` and `TODAY` in `lib.sh`). `compare.py` shows it, masking only what must differ: clock times, and the
pseudonyms and hashes that follow from each project's own random key.

## The test plays the person

A script that changes data refuses to run until its config holds `"confirmed": true`, and Claude never sets that.
Here the test does: it copies the confirmed configs from `configs/`, or sets the flag with `hand/person.py`, and it
accepts the six repeated-key blockers with `hand/person_accepts.py`. That is right on invented data in a throwaway
project and nowhere else. `configs/` holds what a person would confirm. `hand/` holds what Claude writes for one
project where a skill bundles no script: the report builder, the dashboard's data, the review, the trial loop, the
wiki page. The analysis configs are written for the columns as they arrive; `hand/columns.py` renames them for
`--from`.

## What it does not prove

- **That a skill's steps are followed well.** Only bundled scripts run. `SKILL.md` wording, the questions Claude
  asks and its judgement are not tested, and skills without a script (analysis-brief, result-review, synthetic-data)
  are covered only by the hand-written stand-ins in `hand/`.
- **Anything on other data.** One invented fixture, one set of confirmed configs. A pass says the seams hold for
  these tables, not that a script is right in general.
- **That the answers are right beyond the planted ones.** Forecast accuracy, the fitted durations and the lag
  adjustment are run, not scored. The mean lag is shown and not judged: it was planted before lags were cut to
  whole days.
- **Gates.** An approval needs a person at a terminal. The test checks that an approval without one is refused,
  then re-plans without gates.
- **A real wiki or a browser.** The page goes to a plain folder; nothing is staged, committed or pushed. The
  dashboard's script runs under node against a stand-in document, not in a browser.
- **Independence.** A stand-in in `hand/` was written against today's output columns. If a column is renamed, the
  stand-in fails too: that is a seam found, but read the message before blaming the skill.

## Known seam fault

One, let through and shown in every `--from` verdict until it is mended in `skills/`: `leak_scan.py` counts the
name of any dropped column as a hit when it is a column header of any file. The preparation plan drops
`requests.category` (its `category__clean` is kept) and durations writes `duration_audit.csv` with a header also
called `category`, so the scan of the analysis outputs exits 1 with no value involved. Any other hit fails the
run. When it is mended, set `KNOWN = None` in `hand/verdict.py` and make that step `run 0` in `run_analysis.sh`.
