"""Score a method against known truth: bias, error, and whether its intervals contain the truth as often as they claim.

Input: one row per estimate, with columns estimate, lower, upper, truth; optionally slice columns (--by, one name
or several joined by commas) and a column naming the independent run each row came from (--cluster).

  python scripts/coverage_check.py --in outputs/method-check/trials.csv --out outputs/method-check \
      [--by slice,condition] [--cluster run] [--where "condition=as designed"] [--config config/method-check.json] [--check]

--where keeps only the rows where a column equals a value, so that one condition can be judged on its own.
Writes <out>/method_check.csv (one row for all trials kept, then one per slice) and <out>/method_check.json.
--check prints the same summary and writes nothing. Exit 0 passed, 1 a blocker was found, 2 could not run.

Coverage has its own interval. Rows that are independent get a Wilson interval. Rows that share a run are not
independent (one bad run misses everywhere at once), so with --cluster the intervals come from resampling whole runs.
"""
import argparse, json, pathlib, sys

try:
    import numpy as np, pandas as pd
    from scipy import stats
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

DEFAULT = {"nominal": 0.95,          # the coverage the intervals claim
           "min_trials": 50,         # fewer than this: too few to judge coverage
           "bias_tolerance_pct": 5,  # bias inside this share of the mean truth is not a blocker
           "n_boot": 2000, "seed": 1}
NEED = ["estimate", "lower", "upper", "truth"]


def wilson(k, n, z):
    if n == 0: return np.nan, np.nan
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def score(g, cfg, cluster, rng):
    """All measures for one set of trials."""
    nom = cfg["nominal"]; a = 1 - nom; z = stats.norm.ppf(1 - a / 2); n = len(g)
    err = (g["estimate"] - g["truth"]).to_numpy(float)
    hit = ((g["truth"] >= g["lower"]) & (g["truth"] <= g["upper"])).to_numpy()
    width = (g["upper"] - g["lower"]).to_numpy(float)
    below = (g["truth"] < g["lower"]).to_numpy(); above = (g["truth"] > g["upper"]).to_numpy()
    # interval score: width plus a penalty for each miss, so an interval cannot pass by being very wide
    iscore = width + (2 / a) * ((g["lower"] - g["truth"]).clip(lower=0) + (g["truth"] - g["upper"]).clip(lower=0)).to_numpy(float)
    tm = float(np.mean(np.abs(g["truth"])))
    out = dict(n=n, runs=n, truth_mean=float(g["truth"].mean()), bias=float(err.mean()),
               mae=float(np.abs(err).mean()), rmse=float(np.sqrt((err ** 2).mean())),
               coverage=float(hit.mean()), nominal=nom, truth_below=int(below.sum()), truth_above=int(above.sum()),
               mean_width=float(width.mean()), rel_half_width=float(width.mean() / 2 / tm) if tm else np.nan,
               interval_score=float(iscore.mean()))
    if cluster and g[cluster].nunique() < n:              # rows share runs: resample whole runs
        ids = g[cluster].to_numpy(); u, inv = np.unique(ids, return_inverse=True); m = len(u); out["runs"] = m
        se_, sh, sn = (np.bincount(inv, w, m) for w in (err, hit.astype(float), np.ones(n)))
        pick = rng.integers(m, size=(cfg["n_boot"], m))
        b_bias = se_[pick].sum(1) / sn[pick].sum(1); b_cov = sh[pick].sum(1) / sn[pick].sum(1)
        out["bias_lo"], out["bias_hi"] = np.percentile(b_bias, [2.5, 97.5])
        out["coverage_lo"], out["coverage_hi"] = np.percentile(b_cov, [2.5, 97.5]); units = m
    else:
        h = stats.t.ppf(0.975, n - 1) * err.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
        out["bias_lo"], out["bias_hi"] = out["bias"] - h, out["bias"] + h
        out["coverage_lo"], out["coverage_hi"] = wilson(int(hit.sum()), n, 1.96); units = n
    out["bias_pct"] = 100 * out["bias"] / tm if tm else np.nan
    if units < cfg["min_trials"]: cov = "too few trials"
    elif out["coverage_hi"] < nom: cov = "under-covers"
    elif out["coverage_lo"] > nom: cov = "over-covers"
    else: cov = "consistent"
    biased = (out["bias_lo"] > 0 or out["bias_hi"] < 0) and abs(out["bias_pct"]) > cfg["bias_tolerance_pct"]
    out["coverage_verdict"] = cov; out["bias_verdict"] = "biased" if biased else "within tolerance"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--by"); ap.add_argument("--cluster"); ap.add_argument("--where"); ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cfg = dict(DEFAULT)
    try:
        if a.config: cfg.update({k: v for k, v in json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")).items() if k in DEFAULT})
        df = pd.read_csv(a.inp)
    except (OSError, ValueError) as e:
        print(f"could not read input: {e}"); sys.exit(2)
    out = pathlib.Path(a.out)
    parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    by = [c.strip() for c in a.by.split(",")] if a.by else []
    miss = [c for c in NEED + by + ([a.cluster] if a.cluster else []) if c not in df.columns]
    if miss:
        print(f"missing columns: {miss}"); sys.exit(2)
    if a.where:
        col, _, val = a.where.partition("=")
        if col not in df.columns or not (df[col].astype(str) == val).any():
            print(f"--where: no rows with {col} equal to {val!r}"); sys.exit(2)
        df = df[df[col].astype(str) == val]
    for c in NEED: df[c] = pd.to_numeric(df[c], errors="coerce")
    failed = int(df[NEED].isna().any(axis=1).sum())        # trials where the method gave no answer: counted, not hidden
    df = df.dropna(subset=NEED)
    crossed = int((df["lower"] > df["upper"]).sum())
    if len(df) < 2 or crossed:
        print(f"usable trials: {len(df)}; rows with lower above upper: {crossed}"); sys.exit(2)
    rng = np.random.default_rng(cfg["seed"])
    rows = [dict(slice="all", **score(df, cfg, a.cluster, rng))]
    if by:
        key = df[by].astype(str).agg(" / ".join, axis=1)
        for lev, g in df.groupby(key, sort=True): rows.append(dict(slice=lev, **score(g, cfg, a.cluster, rng)))
    res = pd.DataFrame(rows)
    cols = ["slice", "n", "runs", "truth_mean", "bias", "bias_lo", "bias_hi", "bias_pct", "bias_verdict", "mae", "rmse", "coverage",
            "coverage_lo", "coverage_hi", "nominal", "coverage_verdict", "truth_below", "truth_above", "mean_width",
            "rel_half_width", "interval_score"]
    res = res[cols].round(4)
    top = res.iloc[0]; sl = res.iloc[1:]
    blockers = int(top["coverage_verdict"] == "under-covers") + int(top["bias_verdict"] == "biased")
    weak = sl[(sl["coverage_verdict"] == "under-covers") | (sl["bias_verdict"] == "biased")]["slice"].tolist()
    verdict = "fails" if blockers else ("holds, except in some slices" if weak else
              ("not enough trials to say" if top["coverage_verdict"] == "too few trials" else "holds"))
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        res.to_csv(out / "method_check.csv", index=False)
        (out / "method_check.json").write_text(json.dumps(dict(verdict=verdict, trials=int(top["n"]), trials_without_answer=failed, settings=cfg,
                       slices_failing=weak, by=a.by, cluster=a.cluster, where=a.where), indent=1), encoding="utf-8")
    print(res[["slice", "n", "bias_pct", "bias_verdict", "coverage", "coverage_lo", "coverage_hi", "coverage_verdict", "rel_half_width"]].to_string(index=False))
    print(f"trials {int(top['n'])}, without an answer {failed}, slices {len(sl)}, slices failing {len(weak)}")
    print(f"coverage {top['coverage']:.3f} ({top['coverage_lo']:.3f} to {top['coverage_hi']:.3f}) against {cfg['nominal']}; "
          f"bias {top['bias_pct']:.1f}% of the mean truth; verdict: {verdict}" + (" [check only, nothing written]" if a.check else ""))
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
