"""Loop for method-check, filled in from the skill's assets/run_trials.py for this project.

make() runs the project's synthetic generator once per run with its own seed and reads the planted answer from
that run's truth.json. method() is estimate-effect's script, called as it is called on the real data.

  python scripts/run_trials.py --out outputs/method-check --method <path to effect.py> [--runs 100]

Writes <out>/trials.csv with columns run, slice, condition, estimate, lower, upper, truth. The same arguments
give the same file. It is invented data: none of its numbers is a finding.
"""
import argparse, json, pathlib, shutil, subprocess, sys

import numpy as np, pandas as pd

WORK = pathlib.Path("data/work/method-check")
PLAN = "config/method-check.plan.json"
DESIGNS = ["before_after", "interrupted_series", "diff_in_diff"]
CONDITIONS = ["as designed", "20% missing at random", "comparison thinned 15% after the change"]
CHANGE, CHANGED = "2026-05-05", "North"


def make(seed, condition):
    """One invented table and its true answers. The truth comes from the generator's settings, never from the table."""
    folder = WORK / "made"
    subprocess.run([sys.executable, "scripts/make_synthetic.py", "--out", str(folder), "--seed", str(seed)], check=True, capture_output=True)
    planted = json.loads((folder / "truth.json").read_text(encoding="utf-8"))["planted"]["step"]["factor"]
    t = pd.read_csv(folder / "synthetic_events.csv", dtype=str, keep_default_na=False)
    worse = np.random.default_rng([seed, 1]).random(len(t))    # the same rows are made worse in every rerun
    if condition == "20% missing at random": t = t[worse > 0.2]
    if condition == "comparison thinned 15% after the change": t = t[(t["group"] == CHANGED) | (t["opened"] < CHANGE) | (worse > 0.15)]
    return t, {d: planted for d in DESIGNS}


def method(table, script):
    """The method under test, run as for real. Returns {slice: (estimate, lower, upper)}."""
    folder = WORK / "method"; folder.mkdir(parents=True, exist_ok=True)
    table.to_csv(folder / "events.csv", index=False)
    subprocess.run([sys.executable, script, "--in", str(folder / "events.csv"), "--config", PLAN, "--out", str(folder / "out")], capture_output=True)
    res = pd.read_csv(folder / "out" / "effect.csv")
    shutil.rmtree(folder)
    return {r.design: (r.ratio, r.lower, r.upper) for r in res.itertuples()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); ap.add_argument("--method", required=True); ap.add_argument("--runs", type=int, default=100)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    rows = []; failed = 0
    for run in range(a.runs):
        for cond in CONDITIONS:
            table, truth = make(run, cond)
            try:
                res = method(table, a.method)
            except Exception:                                   # a run without an answer is kept, not dropped
                res = {}
            for s, tv in truth.items():
                est, lo, hi = res.get(s, (None, None, None)); failed += est is None
                rows.append(dict(run=run, slice=s, condition=cond, estimate=est, lower=lo, upper=hi, truth=tv))
    shutil.rmtree(WORK, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).round(6).to_csv(out / "trials.csv", index=False)
    print(f"runs {a.runs}, conditions {len(CONDITIONS)}, slices {len(DESIGNS)}, rows {len(rows)}, without an answer {failed}")


if __name__ == "__main__":
    main()
