"""Loop for method-check. Copy to the project's scripts/ folder, then replace SETTINGS, make() and method().

make() invents one data set and returns it with its true answers (or runs the project's synthetic-data
generator with --seed <run> and reads the planted answer from its truth.json). method() is the code that will run on the
real data, called exactly as it will be called there. Everything else stays as it is.

  python scripts/run_trials.py --out outputs/method-check [--runs 300]

Writes <out>/trials.csv with columns run, slice, condition, estimate, lower, upper, truth. The same arguments
give the same file. Exit 0 written, 2 could not run.

The example tests a mean with a t interval on order values with a long tail, at one large and one small site,
as designed and with values missing in two ways. It is invented data: none of its numbers is a finding.
"""
import argparse, pathlib, sys

import numpy as np, pandas as pd
from scipy import stats

SETTINGS = {"sites": {"large site": 400, "small site": 15},   # rows per site
            "shape": 0.6, "scale": 100.0}                      # order value: long tail, true mean shape * scale
CONDITIONS = ["as designed", "20% missing at random", "large values missing"]


def make(seed, condition):
    """One invented table and its true answers. The truth comes from SETTINGS, never from the table."""
    rng = np.random.default_rng([seed, 0])
    t = pd.concat([pd.DataFrame({"site": s, "value": rng.gamma(SETTINGS["shape"], SETTINGS["scale"], n)})
                   for s, n in SETTINGS["sites"].items()], ignore_index=True)
    worse = np.random.default_rng([seed, 1]).random(len(t))    # the same rows are made worse in every rerun
    if condition == "20% missing at random": t = t[worse > 0.2]
    if condition == "large values missing": t = t[(t["value"] < 150) | (worse > 0.5)]
    truth = {s: SETTINGS["shape"] * SETTINGS["scale"] for s in SETTINGS["sites"]}
    return t, truth


def method(table):
    """The method under test. Returns {slice: (estimate, lower, upper)}."""
    out = {}
    for s, g in table.groupby("site"):
        v = g["value"].to_numpy(); h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
        out[s] = (v.mean(), v.mean() - h, v.mean() + h)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); ap.add_argument("--runs", type=int, default=300)
    a = ap.parse_args()
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    rows = []; failed = 0
    for run in range(a.runs):
        for cond in CONDITIONS:
            table, truth = make(run, cond)
            try:
                res = method(table)
            except Exception:                                   # a run without an answer is kept, not dropped
                res = {}
            for s, tv in truth.items():
                est, lo, hi = res.get(s, (None, None, None)); failed += est is None
                rows.append(dict(run=run, slice=s, condition=cond, estimate=est, lower=lo, upper=hi, truth=tv))
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).round(6).to_csv(out / "trials.csv", index=False)
    print(f"runs {a.runs}, conditions {len(CONDITIONS)}, slices {len(SETTINGS['sites'])}, rows {len(rows)}, without an answer {failed}")


if __name__ == "__main__":
    main()
