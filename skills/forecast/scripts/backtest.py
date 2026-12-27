"""Back-test simple forecasts by rolling origin, then forecast only as far as was tested, with the track record.

  python scripts/backtest.py --in data/ready/events.csv --date occurred --out outputs/forecast --last-complete 2026-11-20 \
      [--value amount] [--where "group=(all)"] [--freq D|W|M] [--season 7] [--horizon 14] [--scale sqrt|abs] [--min-train 84]
      [--adjusted outputs/reporting-lag/adjusted.csv] [--total-from 1 --total-to 14] [--config config/forecast.json] [--check]

Without --value each row is one event and rows are counted per period; with it the column is summed per period.
--where keeps the rows of one series when the table holds several (a series table with a total and its groups).
--last-complete is the last period whose figure is final: later periods are left out (see reporting-lag).
--season is the length of the repeating pattern in periods (7 for daily data with a weekly pattern, 1 for none).
--scale sqrt suits counts (errors grow with the level); abs suits anything else.
--min-train is the number of periods before the first origin (default 12 cycles, at least 24 periods).
--adjusted is reporting-lag's adjusted.csv (days) or adjusted_periods.csv (weeks, months). The periods after
  --last-complete that it adjusted join the history at their adjusted value (the series times adjusted over observed),
  up to the first period it did not adjust, so the forecast starts after them. The back-test still uses final periods
  only. Each forecast limit is the widest of three: from the adjusted values, and from their lower and upper limits.
--total-from and --total-to choose the steps of the horizon the total covers (default all of them). The window is
  back-tested as its own target. A step beyond --horizon is refused: nothing is forecast further than was tested.

At each origin every method sees only the periods before it. Intervals at an origin are taken from the errors of
earlier origins whose targets had already happened, so the coverage reported is out of sample, not built in.
Methods: last value, same period last cycle, drift, and one model (average cycle profile with a damped log trend).
Writes backtest_scores.csv, backtest_trials.csv, forecast.csv and commands.json (the arguments that made them). --check writes nothing.
Stop rules (SKILL.md, Flag and go on): tail-looks-incomplete, intervals-too-narrow, no-method-beats-baseline, few-origins,
part-period, empty-periods. One that fires ends the run with its name on the first line, unless a person listed it under
"accept" in --config (that file holds nothing else). Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, os, pathlib, shlex, sys

try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

LEVELS = {95: .05, 80: .20}; MIN_CAL = 40          # errors needed before a 95% interval can be read off
STOPS, ACCEPTED = [], []                                             # stop rules that fired: not accepted, and accepted by a person


def stop_rule(rule, fired, what, cfg):
    """A 'Flag and go on' rule of SKILL.md. Fired, it ends the run unless the config's "accept" list names it."""
    if fired and rule in (cfg.get("accept") or []):
        ACCEPTED.append(rule)
        print(f"accepted by a person in the config: {rule}: {what}")
    elif fired:
        STOPS.append(f"STOP {rule}: {what}")


def stop_here():
    """Ends the run when a rule fired and was not accepted: exit 1, nothing written."""
    if STOPS:
        print(f'{len(STOPS)} stop rule(s) fired: nothing written. Deal with the cause, or a person adds the rule to "accept" in the config')
        sys.exit(1)


def stops_first(main):
    """Runs main and prints any STOP line before everything else: the first line of a stopped run names the rule."""
    held = io.StringIO()
    try:
        with contextlib.redirect_stdout(held):
            main()
    finally:
        sys.stdout.write("".join(s + "\n" for s in STOPS) + held.getvalue())


def record(out, wrote):
    """commands.json beside the outputs: for each file, the script and arguments that wrote it, so it can be traced and rerun."""
    f = pathlib.Path(out) / "commands.json"
    log = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    args = [os.path.relpath(x) if os.path.isabs(x) else x for x in sys.argv[1:]]           # no path from above the project
    for name in wrote:
        log[name] = dict(command=shlex.join([pathlib.Path(__file__).name] + args), accepted=sorted(set(ACCEPTED)))
    f.write_text(json.dumps(log, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def accepted_in(path):
    """The "accept" list of the config, if one was given: the stop rules a person has accepted for this run."""
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError) as e:
        print(f"could not read the config: {e}")
        sys.exit(2)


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


def adjusted_tail(path, ends, values, last_complete):
    """The periods after the last complete one that reporting-lag adjusted, in order, up to the first it did not:
    the series value times adjusted over observed, and the same with the adjusted figure's lower and upper limit."""
    adj = pd.read_csv(path)
    adj.index = pd.to_datetime(adj["date" if "date" in adj.columns else "period_end"])
    adj = adj[(adj["status"] == "adjusted") & (adj["observed"] > 0)]
    tail = []
    for end, v in zip(ends, values):
        if end <= last_complete: continue
        if end not in adj.index: break
        r = adj.loc[end]
        tail.append([v * r[k] / r["observed"] for k in ("adjusted", "lower", "upper")])
    return np.array(tail).reshape(-1, 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True); ap.add_argument("--date", required=True)
    ap.add_argument("--adjusted")
    ap.add_argument("--total-from", type=int, default=1)
    ap.add_argument("--total-to", type=int)
    ap.add_argument("--config")
    ap.add_argument("--value")
    ap.add_argument("--where")
    ap.add_argument("--freq", default="D", choices=["D", "W", "M"])
    ap.add_argument("--season", type=int, default=7)
    ap.add_argument("--horizon", type=int, default=14); ap.add_argument("--last-complete"); ap.add_argument("--min-train", type=int)
    ap.add_argument("--scale", default="sqrt", choices=["sqrt", "abs"]); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); H, m = a.horizon, max(a.season, 1)
    cfg = accepted_in(a.config)
    t_from, t_to = a.total_from, a.total_to or H
    if not 1 <= t_from <= t_to <= H:
        print(f"the total must cover steps inside the horizon tested: 1 <= --total-from <= --total-to <= {H}"); sys.exit(2)
    if a.adjusted and not a.last_complete:
        print("--adjusted needs --last-complete: the adjusted periods are those after it"); sys.exit(2)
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
    full = s.copy()
    ends = s.index + pd.offsets.MonthEnd(0) if a.freq == "M" else s.index                         # the last day of each period
    if a.last_complete: s = s[ends <= pd.Timestamp(a.last_complete)]
    stop_rule("part-period", not a.last_complete and a.freq != "D", "no --last-complete given: the last week or month may be a part period", cfg)
    y = s.to_numpy(); n = len(y); t0 = a.min_train or max(12 * m if m <= 7 else 3 * m, 24)
    if n < t0 + MIN_CAL + 2 * H:
        print(f"periods {n}: too few to back-test a horizon of {H} (need {t0 + MIN_CAL + 2 * H})"); sys.exit(2)
    if a.value and gaps > len(full) / 2:
        print(f"{gaps} of {len(full)} periods have no rows: the table is coarser than --freq {a.freq}; set --freq to match it"); sys.exit(2)
    stop_rule("empty-periods", bool(a.value and gaps), f"{gaps} periods have no rows and were taken as zero: confirm, or build the series with time-series", cfg)
    tail = full.to_numpy(); k = min(3, m) if m > 1 else 3
    st = max(m, k); ref = np.mean([tail[len(tail) - k - c * st: len(tail) - c * st].sum() for c in range(1, 5)]) if len(tail) > 5 * st else np.nan
    stop_rule("tail-looks-incomplete", not a.last_complete and ref > 0 and tail[-k:].sum() < .7 * ref,
              f"the last {k} periods total {tail[-k:].sum():g} against {ref:.0f} usual, under 70%: they look incomplete; set --last-complete (see reporting-lag)", cfg)
    try:
        extra = adjusted_tail(a.adjusted, ends, full.to_numpy(), pd.Timestamp(a.last_complete)) if a.adjusted else np.empty((0, 3))
    except (OSError, ValueError, KeyError) as e:
        print(f"could not read --adjusted (reporting-lag's adjusted.csv or adjusted_periods.csv): {e!r}"); sys.exit(2)
    if a.adjusted and not len(extra):
        print("--adjusted holds no adjusted period straight after --last-complete: check the two come from the same run of reporting-lag, and --freq")
        sys.exit(2)
    sc = (lambda f: np.sqrt(np.maximum(f, 1))) if a.scale == "sqrt" else (lambda f: np.ones_like(f))
    origins = np.arange(t0, n - H + 1)                      # every origin has all H targets observed
    F = {k_: np.array([fn(y[:t], H, m) for t in origins]) for k_, fn in METHODS.items()}     # origin x horizon
    A = np.array([y[t:t + H] for t in origins])
    win = slice(t_from - 1, t_to)                                                            # the steps the total covers
    F = {k_: np.column_stack([v, v[:, win].sum(1)]) for k_, v in F.items()}                  # last column: the total over those steps
    A = np.column_stack([A, A[:, win].sum(1)]); lag = np.r_[np.arange(1, H + 1), t_to]        # periods until each target is known
    trials = []; Z = {k_: (A - v) / sc(v) for k_, v in F.items()}
    for name, f in F.items():
        for j in range(H + 1):
            for i in range(len(origins)):
                past = Z[name][:max(i - lag[j] + 1, 0), j]                                   # errors already known at this origin
                if len(past) < MIN_CAL: continue
                r = dict(method=name, origin=s.index[origins[i] - 1].date().isoformat(), h="total" if j == H else str(j + 1), estimate=f[i, j], truth=A[i, j])
                for lv, al in LEVELS.items():
                    lo, hi = band(past, al)
                    r[f"lower{lv}"] = max(f[i, j] + lo * sc(f[i, j]), 0 if y.min() >= 0 else -np.inf)
                    r[f"upper{lv}"] = f[i, j] + hi * sc(f[i, j])
                trials.append(r)
    T = pd.DataFrame(trials); T["err"] = T["truth"] - T["estimate"]; T["abs_err"] = T["err"].abs()
    stop_rule("few-origins", T["origin"].nunique() < 30, f"only {T['origin'].nunique()} origins scored, under 30: too thin a record to judge a method or its intervals", cfg)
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
    ci = [wilson(p, nn / h_) for p, nn, h_ in zip(S["cover95"], S["n"], hh)]
    S["cover95_lo"], S["cover95_hi"] = [c[0] for c in ci], [c[1] for c in ci]
    def pick(block):                                                             # the rule is applied to each target on its own
        q = S[S["h"] == block].set_index("method"); w = q["wis"].idxmin()
        return (ref_m if w != ref_m and q.loc[w, "rel_wis"] > .95 else w), q     # a method must beat the baseline by 5% to be used
    (best, allp), (best_t, allt) = pick("each period"), pick("total")
    histories = [np.r_[y, extra[:, j]] for j in ((0, 1, 2) if len(extra) else (0,))]         # adjusted values; then their lower and upper limits
    point = lambda hist: np.r_[METHODS[best](hist, H, m), METHODS[best_t](hist, H, m)[win].sum()]
    f, alt = point(histories[0]), [point(h_) for h_ in histories]; rows = []
    nxt = pd.date_range(s.index[-1], periods=len(extra) + H + 1, freq=rule)[len(extra) + 1:]
    last_day = lambda j: (nxt[j] + pd.offsets.MonthEnd(0) if a.freq == "M" else nxt[j]).date().isoformat()
    first_day = lambda j: (nxt[j] - pd.Timedelta(days=6) if a.freq == "W" else nxt[j]).date().isoformat()
    span = f"{first_day(t_from - 1)} to {last_day(t_to - 1)}"
    rows_sum = float(f[:H][win].sum())
    origin = f"; the last {len(extra)} periods of the history are reporting-lag's adjusted estimates, and the track record was measured on final counts only" if len(extra) else ""
    for j in range(H + 1):
        mj = best_t if j == H else best
        past = Z[mj][:, j]
        r = dict(period="total" if j == H else nxt[j].date().isoformat(), h="total" if j == H else str(j + 1), method=mj, forecast=f[j])
        for lv, al in LEVELS.items():
            lo, hi = band(past, al)
            r[f"lower{lv}"] = max(min(g[j] + lo * sc(g[j]) for g in alt), 0 if y.min() >= 0 else -np.inf)
            r[f"upper{lv}"] = max(g[j] + hi * sc(g[j]) for g in alt)
        r["tested_cover95"] = S[(S["method"] == mj) & (S["h"] == r["h"])]["cover95"].iloc[0]
        if j < H: r["covers"], r["note"] = (last_day(j) if a.freq == "D" else f"{first_day(j)} to {last_day(j)}"), origin.lstrip("; ")
        else:                                                                    # say exactly what the total is, and why the rows need not add up to it
            r["covers"] = f"{span} (steps {t_from} to {t_to} of {H})"
            r["note"] = (f"forecast and tested as its own target, by {mj}; the rows above for the same steps are by {best} and add up to {rows_sum:.1f}"
                         + ("" if mj != best else ", the same") + ": quote this row for a total, and never add up the rows' limits" + origin)
        rows.append(r)
    FC = pd.DataFrame(rows); b, tb = allp.loc[best], allt.loc[best_t]
    for nm, q, what in ((best, b, "each period"), (best_t, tb, "the total")):
        stop_rule("intervals-too-narrow", q["cover95_hi"] < .95, f"95% intervals of {nm} for {what} held the outcome {100 * q['cover95']:.0f}% of the time in the back-test: too narrow, say so", cfg)
        stop_rule("no-method-beats-baseline", nm == ref_m, f"for {what} no method beat the baseline {ref_m} by 5%: the baseline is reported, and the series has no more signal than that", cfg)
    cols = ["method", "h", "n", "mean_actual", "bias", "mae", "rel_mae", "wis", "rel_wis", "cover95", "cover95_lo", "cover95_hi", "cover80", "width95"]
    print(S[S["h"].isin(["each period", "total"])][cols].round(3).to_string(index=False))
    print(f"rows {len(df) + undated}, undated {undated}, periods used {n} (to {s.index[-1].date()}), origins scored {T['origin'].nunique()}, horizon {H}, baseline {ref_m}")
    if len(extra):
        print(f"history extended by {len(extra)} adjusted periods, so the forecast starts {first_day(0)}: the back-test used final periods only, "
              "so the track record does not cover the adjustment")
    if best_t != best:
        print(f"the total is forecast as its own target by {best_t}; the rows for the same steps are by {best} and add up to {rows_sum:.0f}: "
              "the two need not agree, quote the total row")
    print(f"total over {span}, steps {t_from} to {t_to} of {H}: {FC['forecast'].iloc[-1]:.0f} ({FC['lower95'].iloc[-1]:.0f} to {FC['upper95'].iloc[-1]:.0f}) by {best_t}: in back-test MAE {tb['mae']:.1f} "
          f"({tb['rel_mae']:.2f} of baseline), 95% intervals held {100 * tb['cover95']:.0f}%; each period by {best}: MAE {b['mae']:.2f} ({b['rel_mae']:.2f} of baseline), held {100 * b['cover95']:.0f}%"
          + (" [check only, nothing written]" if a.check else ""))
    stop_here()
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        S[cols].round(4).to_csv(out / "backtest_scores.csv", index=False)
        FC.round(3).to_csv(out / "forecast.csv", index=False)
        trials = T[["method", "origin", "h", "estimate", "lower95", "upper95", "lower80", "upper80", "truth"]].rename(columns={"lower95": "lower", "upper95": "upper"})
        trials.round(3).to_csv(out / "backtest_trials.csv", index=False)
        record(out, ["backtest_scores.csv", "backtest_trials.csv", "forecast.csv"])


if __name__ == "__main__":
    stops_first(main)
