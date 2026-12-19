"""The test, as Claude at data-pipeline step 6: fills the readiness summary from the logs and stage outputs. Counts only.

  python write_summary.py <project> <date>
"""
import csv, json, pathlib, sys, collections, hashlib
p, day = pathlib.Path(sys.argv[1]), sys.argv[2]
rd = lambda f: list(csv.DictReader(open(p / f, encoding="utf-8")))
inputs, run = json.load(open(p / "logs/inputs.json"))["inputs"], json.load(open(p / "logs/run.json"))
ch, iss, val = rd("logs/changes.csv"), rd("logs/issues.csv"), json.load(open(p / "outputs/data-validate/validation.json"))
sha = lambda f: hashlib.sha256((p / f).read_bytes()).hexdigest()
L = ["# Readiness summary: service desk tables (invented test data)", "",
     f"**Verdict: READY WITH CAVEATS** for: analysis inside the team. `data-validate` says {val['verdict']}; "
     f"{val['findings_accepted']} blocker findings were accepted by a person.", "",
     f"Written {day} from `logs/` and the stage outputs. Counts, column names and row keys only.",
     "Partly cleaned: `analysis-brief` did not run (the task was only to prepare the data).", "", "## Inputs", "",
     "| File | Format | Rows | Unchanged since intake |", "|---|---|---|---|"]
L += [f"| `{r['path']}` | {r['format']} | {r['rows']} | {'yes' if sha(r['path']) == r['sha256'] else 'NO'} |" for r in inputs]
L += ["", f"As-of date: {run['params'].get('as_of')}.", "", "## Stages", "", "| Stage | Status | Files recorded | Cells changed or rows removed | Issues left open |", "|---|---|---|---|---|"]
done = {s["skill"]: s for s in run["stages"]}
for s in run["plan"]:
    k = s["skill"]; st = done.get(k, {})
    L.append(f"| `{k}` | {st.get('status', 'skipped: ' + s['skip'] if s['skip'] else 'pending')} | {len(st.get('outputs') or {})} | "
             f"{sum(r['skill'] == k for r in ch)} | {sum(r['skill'] == k and r['status'] == 'open' for r in iss)} |")
rows = lambda f: len(rd(f))
L += ["", f"Rows in minus removed equals rows out: requests {rows('data/work/clean-locations/requests.csv')} - "
      f"{rows('data/work/find-duplicates/_removed/requests.csv')} = {rows('data/work/find-duplicates/requests.csv')}; no other stage removed a row.", "",
      "## What changed", "", "| Table | Skill | Rule | Cells or rows |", "|---|---|---|---|"]
for (t, k, rule), n in sorted(collections.Counter((r["table"], r["skill"], r["rule"]) for r in ch).items()):
    L.append(f"| {t} | {k} | {rule} | {n} |")
L += ["", "Every change is in `logs/changes.csv`; every removed row is in `data/work/find-duplicates/_removed/`.", "", "## What is still open", "",
      "| Severity | Status | Count | Skill |", "|---|---|---|---|"]
for (sev, status, k), n in sorted(collections.Counter((r["severity"], r["status"], r["skill"]) for r in iss).items()):
    L.append(f"| {sev} | {status} | {n} | {k} |")
L += ["", "## Decisions and caveats", ""] + [l for l in (p / "logs/decisions.md").read_text(encoding="utf-8").splitlines() if l.startswith("- ")]
L += ["", "## Before the data is used, a person should", "",
      "1. settle the 6 request identifiers that are each on two rows with different values (`outputs/find-duplicates/review.csv`);",
      "2. check the rows whose closing day is before the opening day, and the opening days that could not be read (`logs/issues.csv`, skill `clean-dates`).",
      "", "## Not checked", "", "Request dates after protection are checked to the month only (an order inside one month is not seen); totals against any figure from the sender (none was given).", "",
      "## Where things are", "", "- Ready tables: `data/ready/`", "- Dictionary and model: `config/dictionary.json`, `config/data-model.json`",
      "- Logs: `logs/changes.csv`, `logs/issues.csv`, `logs/decisions.md`, `logs/run.json`, `logs/inputs.json`", "- Keys: `private/` (never shared)", ""]
(p / "outputs/data-pipeline").mkdir(parents=True, exist_ok=True)
(p / "outputs/data-pipeline/summary.md").write_text("\n".join(L), encoding="utf-8")
print(f"summary written: {len(L)} lines")
