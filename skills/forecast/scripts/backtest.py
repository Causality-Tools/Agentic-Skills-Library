"""Back-test simple forecasts by rolling origin, then forecast only as far as was tested, with the track record.

  python scripts/backtest.py --in data/ready/events.csv --date occurred --out outputs/forecast --last-complete 2026-11-20 \
      [--value amount] [--where "group=(all)"] [--freq D|W|M] [--season 7] [--horizon 14] [--scale sqrt|abs] [--min-train 84] [--check]

Without --value each row is one event and rows are counted per period; with it the column is summed per period.
--where keeps the rows of one series when the table holds several (a series table with a total and its groups).
--last-complete is the last period whose figure is final: later periods are left out (see reporting-lag).
--season is the length of the repeating pattern in periods (7 for daily data with a weekly pattern, 1 for none).
--scale sqrt suits counts (errors grow with the level); abs suits anything else.

At each origin every method sees only the periods before it. Intervals at an origin are taken from the errors of
earlier origins whose targets had already happened, so the coverage reported is out of sample, not built in.
Methods: last value, same period last cycle, drift, and one model (average cycle profile with a damped log trend).
Writes backtest_scores.csv, backtest_trials.csv, forecast.csv. --check writes nothing. Exit 0 done, 1 warnings, 2 could not run.
"""
import argparse, pathlib, sys

try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

LEVELS = {95: .05, 80: .20}; MIN_CAL = 40          # errors needed before a 95% interval can be read off


def f_last(y, H, m): return np.full(H, y[-1])
def f_seasonal(y, H, m): return y[len(y) - m + np.arange(H) % m]
def f_drift(y, H, m): return y[-1] + np.arange(1, H + 1) * (y[-1] - y[0]) / (len(y) - 1)
def f_profile(y, H, m, cycles=8, damp=.9):
    """Average shape of the last cycles times a level that follows their log trend, the trend fading by `damp` each cycle."""
    K = min(cycles, len(y) // m); w = y[len(y) - K * m:].reshape(K, m); tot = w.sum(1)
    share = w.sum(0) / w.sum() if w.sum() > 0 else np.full(m, 1 / m)
    slope, icpt = np.polyfit(np.arange(K), np.log(tot + .5), 1) if K >= 3 else (0.0, np.log(tot[-1] + .5))
    j = np.arange(H) // m + 1; grow = slope * damp * (1 - damp ** j) / (1 - damp)
    return np.maximum(np.exp(icpt + slope * (K - 1) + grow) - .5, 0) * share[np.arange(H) % m]
METHODS = {"last_value": f_last, "seasonal_naive": f_seasonal, "drift": f_drift, "profile_trend": f_profile}


def band(errs, alpha):
    """Lower and upper error quantiles with the finite-sample correction, so n past errors give at least 1-alpha."""
    e = np.sort(errs); n = len(e)
    return e[max(int(np.floor((n + 1) * alpha / 2)) - 1, 0)], e[min(int(np.ceil((n + 1) * (1 - alpha / 2))) - 1, n - 1)]


def wilson(p, n):
    if n <= 0: return np.nan, np.nan
    z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True); ap.add_argument("--date", required=True)
    ap.add_argument("--value"); ap.add_argument("--where"); ap.add_argument("--freq", default="D", choices=["D", "W", "M"]); ap.add_argument("--season", type=int, default=7)
    ap.add_argument("--horizon", type=int, default=14); ap.add_argument("--last-complete"); ap.add_argument("--min-train", type=int)
    ap.add_argument("--scale", default="sqrt", choices=["sqrt", "abs"]); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); H, m = a.horizon, max(a.season, 1)
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    try:
        wc, _, wv = (a.where or "").partition("=")
        df = pd.read_csv(a.inp, usecols=[c for c in dict.fromkeys([a.date, a.value, wc]) if c])
        if wc: df = df[df[wc].astype(str) == wv]
        df[a.date] = pd.to_datetime(df[a.date], format="ISO8601", errors="coerce")
    except (OSError, ValueError) as e:
        print(f"could not read input: {e}"); sys.exit(2)
    undated = int(df[a.date].isna().sum()); df = df.dropna(subset=[a.date])
    rule = {"D": "D", "W": "W-SUN", "M": "MS"}[a.freq]
    g = df.set_index(a.date)[a.value] if a.value else pd.Series(1.0, index=df[a.date])
    gaps = int((g.resample(rule).count() == 0).sum()); s = g.resample(rule).sum().astype(float)   # an empty period is zero
    if a.freq != "D" and len(s) and df[a.date].min() > s.index[0].to_period("M" if a.freq == "M" else rule).start_time: s = s.iloc[1:]   # a part period at the start
    full = s.copy(); warn = []
    ends = s.index + pd.offsets.MonthEnd(0) if a.freq == "M" else s.index                         # the last day of each period
    if a.last_complete: s = s[ends <= pd.Timestamp(a.last_complete)]
    elif a.freq != "D": warn.append("no --last-complete given: the last week or month may be a part period")
    y = s.to_numpy(); n = len(y); t0 = a.min_train or max(12 * m if m <= 7 else 3 * m, 24)
    if n < t0 + MIN_CAL + 2 * H:
        print(f"periods {n}: too few to back-test a horizon of {H} (need {t0 + MIN_CAL + 2 * H})"); sys.exit(2)
    if a.value and gaps > len(full) / 2:
        print(f"{gaps} of {len(full)} periods have no rows: the table is coarser than --freq {a.freq}; set --freq to match it"); sys.exit(2)
    if a.value and gaps: warn.append(f"{gaps} periods have no rows and were taken as zero: confirm, or build the series with time-series")
    tail = full.to_numpy(); k = min(3, m) if m > 1 else 3
    st = max(m, k); ref = np.mean([tail[len(tail) - k - c * st: len(tail) - c * st].sum() for c in range(1, 5)]) if len(tail) > 5 * st else np.nan
    if not a.last_complete and ref > 0 and tail[-k:].sum() < .7 * ref:
        warn.append(f"the last {k} periods total {tail[-k:].sum():g} against {ref:.0f} usual: they look incomplete; set --last-complete (see reporting-lag)")
    sc = (lambda f: np.sqrt(np.maximum(f, 1))) if a.scale == "sqrt" else (lambda f: np.ones_like(f))
    origins = np.arange(t0, n - H + 1)                      # every origin has all H targets observed
    F = {k_: np.array([fn(y[:t], H, m) for t in origins]) for k_, fn in METHODS.items()}     # origin x horizon
    A = np.array([y[t:t + H] for t in origins])
    F = {k_: np.column_stack([v, v.sum(1)]) for k_, v in F.items()}                          # last column: the total over the horizon
    A = np.column_stack([A, A.sum(1)]); lag = np.r_[np.arange(1, H + 1), H]                   # periods until each target is known
    trials = []; Z = {k_: (A - v) / sc(v) for k_, v in F.items()}
    for name, f in F.items():
        for j in range(H + 1):
            for i in range(len(origins)):
                past = Z[name][:max(i - lag[j] + 1, 0), j]                                   # errors already known at this origin
                if len(past) < MIN_CAL: continue
                r = dict(method=name, origin=s.index[origins[i] - 1].date().isoformat(), h="total" if j == H else str(j + 1), estimate=f[i, j], truth=A[i, j])
                for lv, al in LEVELS.items():
                    lo, hi = band(past, al); r[f"lower{lv}"] = max(f[i, j] + lo * sc(f[i, j]), 0 if y.min() >= 0 else -np.inf); r[f"upper{lv}"] = f[i, j] + hi * sc(f[i, j])
                trials.append(r)
    T = pd.DataFrame(trials); T["err"] = T["truth"] - T["estimate"]; T["abs_err"] = T["err"].abs()
    if T["origin"].nunique() < 30: warn.append(f"only {T['origin'].nunique()} origins scored: too thin a record to judge a method or its intervals")
    isc = lambda lo, hi, al: (hi - lo) + (2 / al) * ((lo - T["truth"]).clip(lower=0) + (T["truth"] - hi).clip(lower=0))
    T["wis"] = (.5 * T["abs_err"] + sum(al / 2 * isc(T[f"lower{lv}"], T[f"upper{lv}"], al) for lv, al in LEVELS.items())) / (len(LEVELS) + .5)
    for lv in LEVELS: T[f"in{lv}"] = (T["truth"] >= T[f"lower{lv}"]) & (T["truth"] <= T[f"upper{lv}"])
    T["width95"] = T["upper95"] - T["lower95"]; T["block"] = np.where(T["h"] == "total", "total", "each period")
    ref_m = "seasonal_naive" if m > 1 else "last_value"
    def table(keys):
        return T.groupby(keys, sort=False).agg(n=("err", "size"), mean_actual=("truth", "mean"), bias=("err", "mean"), mae=("abs_err", "mean"), wis=("wis", "mean"),
                                              cover95=("in95", "mean"), cover80=("in80", "mean"), width95=("width95", "mean")).reset_index()
    S = pd.concat([table(["method", "block"]).rename(columns={"block": "h"}), table(["method", "h"])[lambda q: q["h"] != "total"]], ignore_index=True)
    base = S[S["method"] == ref_m].set_index("h")                                # ratios of mean scores on the same targets
    S["rel_mae"] = S["mae"] / S["h"].map(base["mae"]).to_numpy(); S["rel_wis"] = S["wis"] / S["h"].map(base["wis"]).to_numpy()
    hh = S["h"].map(lambda v: H if v == "total" else (H + 1) / 2 if v == "each period" else int(v))   # overlapping targets: fewer independent trials
    ci = [wilson(p, nn / h_) for p, nn, h_ in zip(S["cover95"], S["n"], hh)]; S["cover95_lo"], S["cover95_hi"] = [c[0] for c in ci], [c[1] for c in ci]
    def pick(block):                                                             # the rule is applied to each target on its own
        q = S[S["h"] == block].set_index("method"); w = q["wis"].idxmin()
        return (ref_m if w != ref_m and q.loc[w, "rel_wis"] > .95 else w), q     # a method must beat the baseline by 5% to be used
    (best, allp), (best_t, allt) = pick("each period"), pick("total")
    f = np.r_[METHODS[best](y, H, m), METHODS[best_t](y, H, m).sum()]; rows = []
    nxt = pd.date_range(s.index[-1], periods=H + 1, freq=rule)[1:]
    for j in range(H + 1):
        mj = best_t if j == H else best
        past = Z[mj][:, j]; r = dict(period="total" if j == H else nxt[j].date().isoformat(), h="total" if j == H else str(j + 1), method=mj, forecast=f[j])
        for lv, al in LEVELS.items():
            lo, hi = band(past, al); r[f"lower{lv}"] = max(f[j] + lo * sc(f[j]), 0 if y.min() >= 0 else -np.inf); r[f"upper{lv}"] = f[j] + hi * sc(f[j])
        r["tested_cover95"] = S[(S["method"] == mj) & (S["h"] == r["h"])]["cover95"].iloc[0]; rows.append(r)
    FC = pd.DataFrame(rows); b, tb = allp.loc[best], allt.loc[best_t]
    for nm, q, what in ((best, b, "each period"), (best_t, tb, "the total")):
        if q["cover95_hi"] < .95: warn.append(f"95% intervals of {nm} for {what} held the outcome {100 * q['cover95']:.0f}% of the time: too narrow, say so")
    cols = ["method", "h", "n", "mean_actual", "bias", "mae", "rel_mae", "wis", "rel_wis", "cover95", "cover95_lo", "cover95_hi", "cover80", "width95"]
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        S[cols].round(4).to_csv(out / "backtest_scores.csv", index=False); FC.round(3).to_csv(out / "forecast.csv", index=False)
        T[["method", "origin", "h", "estimate", "lower95", "upper95", "lower80", "upper80", "truth"]].rename(columns={"lower95": "lower", "upper95": "upper"}).round(3).to_csv(out / "backtest_trials.csv", index=False)
    print(S[S["h"].isin(["each period", "total"])][cols].round(3).to_string(index=False))
    for w in warn: print("WARNING: " + w)
    print(f"rows {len(df) + undated}, undated {undated}, periods used {n} (to {s.index[-1].date()}), origins scored {T['origin'].nunique()}, horizon {H}, baseline {ref_m}")
    print(f"next {H} periods total {FC['forecast'].iloc[-1]:.0f} ({FC['lower95'].iloc[-1]:.0f} to {FC['upper95'].iloc[-1]:.0f}) by {best_t}: in back-test MAE {tb['mae']:.1f} "
          f"({tb['rel_mae']:.2f} of baseline), 95% intervals held {100 * tb['cover95']:.0f}%; each period by {best}: MAE {b['mae']:.2f} ({b['rel_mae']:.2f} of baseline), held {100 * b['cover95']:.0f}%"
          + (" [check only, nothing written]" if a.check else ""))
    sys.exit(1 if warn else 0)


if __name__ == "__main__":
    main()
