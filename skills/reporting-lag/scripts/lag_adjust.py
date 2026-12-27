#!/usr/bin/env python3
"""Adjusts recent daily counts for records that have not arrived yet, and shows adjusted beside raw.

Run: python scripts/lag_adjust.py --in data/ready/<table>.csv --out outputs/reporting-lag
         --event-col <when it happened> --record-col <when it was recorded> [--as-of YYYY-MM-DD]
         [--max-lag <days>] [--window <days>] [--floor 0.5] [--period W|M] [--week-start MON]
         [--reps 1000] [--seed 1] [--level 0.95] [--backtest 12] [--config <file>] [--check]

Method: completeness by age comes from the reporting triangle (event day by lag), each step estimated only
from event days old enough to have shown that lag. Adjusted = observed / completeness. Intervals come from
resampling the records (uncertainty in completeness) plus a gamma-Poisson draw for the records still to come.
The back-test replays earlier cut-off dates, where the final counts are now known.
--check prints the counts and writes nothing.
Stop rules (SKILL.md, Flag and go on): recorded-before-happened, lag-pattern-drift, backtest-off, late-arrivals.
One that fires ends the run with its name on the first line, unless a person listed it under "accept" in the config.
Writes adjusted.csv, completeness.csv, backtest.csv, method.json, adjusted_periods.csv with --period, and commands.json
(the arguments that made them). Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, os, pathlib, shlex, sys
try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

DAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
DEFAULTS = dict(as_of=None, max_lag=None, window=None, floor=0.5, period=None, week_start="MON", reps=1000, seed=1, level=0.95, backtest=12)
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


def stop(msg):
    print(f"could not run: {msg}"); sys.exit(2)


def completeness(tri):
    """F[a]: share of an event day's records (within the longest lag) that have arrived by age a."""
    n, d1 = tri.shape; cum = tri.cumsum(1); F = np.ones(d1)
    for d in range(d1 - 1, 0, -1):
        den = cum[:n - d, d].sum()                                   # only event days old enough to show lag d
        F[d - 1] = F[d] * (cum[:n - d, d - 1].sum() / den if den > 0 else 1.0)
    return F


def run(ev, lag, T, D, window, reps, rng):
    """What could be known on day T. Returns completeness, the ages 0..D-1, observed counts, and draws of the final counts."""
    seen = (ev + lag <= T) & (lag <= D); ev, lag = ev[seen], lag[seen]
    first = max(int(ev.min()), T - window + 1) if window else int(ev.min())
    use = ev >= first; n = T - first + 1
    tri = np.zeros((n, D + 1)); np.add.at(tri, (ev[use] - first, lag[use]), 1)
    F = completeness(tri); ages = np.arange(min(D, n)); obs = tri[n - 1 - ages].sum(1)
    total = int(tri.sum()); sims = np.empty((reps, len(ages)))
    for b in range(reps):
        Fb = completeness(rng.multinomial(total, tri.ravel() / total).reshape(tri.shape).astype(float))
        c = np.clip(Fb[ages], 1e-3, 1.0)
        sims[b] = obs + rng.poisson(rng.gamma(obs + 0.5, 1 / c) * (1 - c))   # records still to come
    return F, ages, obs, sims


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--event-col"); ap.add_argument("--record-col"); ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    for k in DEFAULTS: ap.add_argument("--" + k.replace("_", "-"))
    a = vars(ap.parse_args()); cfg = dict(DEFAULTS)
    try:
        if a["config"]: cfg.update(json.loads(pathlib.Path(a["config"]).read_text(encoding="utf-8")))
        df = pd.read_parquet(a["src"]) if a["src"].endswith(".parquet") else pd.read_csv(a["src"], dtype=str, keep_default_na=False)
    except Exception as e: stop(e)
    cfg.update({k: v for k, v in a.items() if v is not None and k in (*DEFAULTS, "event_col", "record_col")})
    out = pathlib.Path(a["out"]); ec, rc = cfg.get("event_col"), cfg.get("record_col")
    if "data/raw" in out.resolve().as_posix() + "/": stop("refusing to write inside data/raw/")
    if ec not in df.columns or rc not in df.columns: stop("give --event-col and --record-col, both columns of the table")
    floor, level, reps, seed, K = float(cfg["floor"]), float(cfg["level"]), int(cfg["reps"]), int(cfg["seed"]), int(cfg["backtest"])
    e = pd.to_datetime(df[ec].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    r = pd.to_datetime(df[rc].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    try: as_of = pd.Timestamp(cfg["as_of"]) if cfg["as_of"] else r.max()
    except ValueError: stop("--as-of must be a date written YYYY-MM-DD")
    if pd.isna(as_of): stop("no usable record dates")
    undated, negative, later = int((e.isna() | r.isna()).sum()), int((r < e).sum()), int((r > as_of).sum())
    ok = e.notna() & r.notna() & (r >= e) & (r <= as_of)
    if ok.sum() < 200: stop(f"only {int(ok.sum())} usable records; at least 200 are needed to measure the lag")
    day0 = e[ok].min(); ev = (e[ok] - day0).dt.days.to_numpy(); lag = (r[ok] - e[ok]).dt.days.to_numpy(); T = int((as_of - day0).days)
    longest = int(lag.max()); mature = ev <= T - longest                # event days old enough to have shown every lag seen
    window = int(cfg["window"]) if cfg["window"] else None
    inwin = mature & (ev > T - window) if window else mature           # with --window the longest lag is learnt there too
    if window and not cfg["max_lag"] and inwin.sum() < 100: stop("the window holds under 100 records from settled event days, too few to learn the longest lag: lengthen --window or give --max-lag")
    if cfg["max_lag"]: D = int(cfg["max_lag"])
    else: D = max(1, int(np.ceil(np.quantile(lag[inwin], 0.99)))) if inwin.sum() >= 100 else longest
    if T < 3 * D or (window and window < 3 * D): stop(f"the history (or --window) must cover at least 3 x the longest lag of {D} days")
    late = float((lag[inwin] > D).mean()) if inwin.any() else 0.0
    q = [(1 - level) / 2, 1 - (1 - level) / 2]
    F, ages, obs, sims = run(ev, lag, T, D, window, reps, np.random.default_rng(seed))
    F_recent = run(ev, lag, T, D, max(3 * D, 42), 1, np.random.default_rng(seed))[0]
    drift = None if window and window <= max(3 * D, 42) else float(np.abs(F_recent - F)[:-1].max())   # None: the window is the recent stretch
    comp = F[ages]; lo, hi = np.quantile(sims, q, axis=0)
    status = np.where(comp < floor, "too early", np.where(obs == 0, "none seen yet", "adjusted"))
    adj = np.where(status == "adjusted", obs / comp, np.nan)
    daily = pd.DataFrame({"date": [(day0 + pd.Timedelta(days=int(T - x))).date() for x in ages], "age_days": ages, "observed": obs.astype(int), "completeness": comp.round(4),
                          "adjusted": adj.round(1), "lower": np.where(status == "too early", np.nan, lo), "upper": np.where(status == "too early", np.nan, hi), "status": status}).iloc[::-1]
    print(f"rows {len(df)}; used {int(ok.sum())}; a date missing or not ISO {undated}; recorded before it happened {negative}; recorded after {as_of.date()} {later}")
    mean_all = float(lag[inwin].mean()) if inwin.any() else float("nan")   # event days old enough to have shown every lag
    print(f"longest lag kept {D} days ({100 * late:.1f}% of records arrive later and are outside the estimate); "
          f"mean lag {mean_all:.2f} days over settled event days, {float((1 - F[:-1]).sum()):.2f} within the {D} days kept")
    print("completeness by age: " + ", ".join(f"{x}d {F[x]:.2f}" for x in range(min(D, 7)))
          + ("; recent lag pattern not compared (the window is the recent stretch)" if drift is None else f"; recent lag pattern differs by up to {drift:.3f}"))
    # back-test: replay earlier cut-offs whose final counts are now known
    rows = []
    for k in range(K):
        Tk = T - D - 1 - 3 * k
        if Tk < 3 * D: break
        Fk, ak, ok_, sk = run(ev, lag, Tk, D, window, max(200, reps // 4), np.random.default_rng(seed + 1 + k))
        final = np.array([((ev == Tk - x) & (lag <= D)).sum() for x in ak]); l, h = np.quantile(sk, q, axis=0)
        m = (Fk[ak] >= floor) & (ok_ > 0)
        rows.append(dict(cut_off=(day0 + pd.Timedelta(days=int(Tk))).date(), days_adjusted=int(m.sum()), observed=int(ok_[m].sum()), adjusted=round(float((ok_[m] / Fk[ak][m]).sum()), 1),
                         final=int(final[m].sum()), days_inside_interval=int(((l <= final) & (final <= h))[m].sum())))
    bt = pd.DataFrame(rows, columns=["cut_off", "days_adjusted", "observed", "adjusted", "final", "days_inside_interval"])
    tot = bt.sum(numeric_only=True); cover = raw_bias = adj_bias = None
    if len(bt) and tot["final"] > 0:
        cover, raw_bias, adj_bias = tot["days_inside_interval"] / tot["days_adjusted"], tot["observed"] / tot["final"] - 1, tot["adjusted"] / tot["final"] - 1
        print(f"back-test over {len(bt)} cut-offs, {int(tot['days_adjusted'])} days: raw {100 * raw_bias:+.1f}% against final, adjusted {100 * adj_bias:+.1f}%; "
              f"{100 * level:.0f}% interval held the final count on {100 * cover:.0f}% of days")
    n_adj, n_early, under95 = int((status == "adjusted").sum()), int((status != "adjusted").sum()), int((F < 0.95).sum())
    settled = (as_of - pd.Timedelta(days=under95)).date()             # the last event day at least 95% complete
    print(f"days adjusted {n_adj}; too early or none seen {n_early}; floor {floor}; latest days under 95% complete {under95}; last date at least 95% complete {settled}")
    stop_rule("recorded-before-happened", negative > 0, f"{negative} records are dated as recorded before they happened: clean-dates first", cfg)
    stop_rule("lag-pattern-drift", drift is not None and drift > 0.05, f"the recent lag pattern differs from the history by {drift or 0:.3f} in completeness, over 0.05", cfg)
    stop_rule("backtest-off", cover is not None and (abs(adj_bias) > 0.05 or cover < 0.85),
              f"in the back-test the adjusted total was {100 * (adj_bias or 0):+.1f}% from the final total and the interval held on {100 * (cover or 0):.0f}% of days (limits 5% and 85%)", cfg)
    stop_rule("late-arrivals", late > 0.05, f"{100 * late:.1f}% of records arrive after the longest lag kept ({D} days), over 5%", cfg)
    stop_here()
    if a["check"]:
        print("check only: nothing written")
        sys.exit(0)
    out.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out / "adjusted.csv", index=False)
    bt.to_csv(out / "backtest.csv", index=False)
    pd.DataFrame({"age_days": np.arange(D + 1), "share_arriving": np.diff(F, prepend=0).round(4), "completeness": F.round(4), "completeness_recent": F_recent.round(4)}).to_csv(out / "completeness.csv", index=False)
    if cfg["period"]:
        per = str(cfg["period"]).upper(); d = pd.Series(pd.to_datetime(daily["date"]).to_numpy()[::-1])     # index = age
        if per == "W":
            start = d - pd.to_timedelta((d.dt.day_of_week - DAYS.index(str(cfg["week_start"]).upper()[:3])) % 7, unit="D")
            end = start + pd.Timedelta(days=6)
        elif per == "M": start = d.dt.to_period("M").dt.to_timestamp(); end = start + pd.offsets.MonthEnd(0)
        else: stop("period is W or M")
        prow = []
        for s, idx in d.groupby(start).groups.items():
            idx = np.array(idx); en = end[idx[0]]; s_obs = int(((ev >= (s - day0).days) & (ev <= (en - day0).days) & (lag <= D)).sum())
            older = s_obs - int(obs[idx].sum())                              # days of the period that are already complete
            st = "partial: not all days have happened" if en > as_of else "too early" if (comp[idx] < floor).any() else "adjusted"
            tot_s = older + sims[:, idx].sum(1); pl, ph = np.quantile(tot_s, q)  # a period's interval comes from summed draws
            point = older + np.where(obs[idx] > 0, obs[idx] / comp[idx], 0).sum()
            shown = (round(float(point), 1), pl, ph) if st == "adjusted" else ("", "", "")
            prow.append(dict(period_start=s.date(), period_end=en.date(), observed=s_obs, adjusted=shown[0], lower=shown[1], upper=shown[2], status=st))
        pd.DataFrame(prow).sort_values("period_start").to_csv(out / "adjusted_periods.csv", index=False)
    method = dict(input=a["src"], settings={k: cfg.get(k) for k in (*DEFAULTS, "event_col", "record_col")}, as_of=str(as_of.date()), rows=len(df), used=int(ok.sum()), date_missing_or_not_iso=undated,
                  recorded_before_happened=negative, recorded_after_as_of=later, longest_lag_days=D, share_arriving_later=round(late, 4), mean_lag_days_settled=round(mean_all, 3), mean_lag_days_within_longest_kept=round(float((1 - F[:-1]).sum()), 3),
                  recent_pattern_difference=None if drift is None else round(drift, 4), days_under_95_complete=under95, last_date_95_complete=str(settled),
                  backtest=dict(cut_offs=len(bt), days=int(tot.get("days_adjusted", 0)), raw_vs_final=raw_bias, adjusted_vs_final=adj_bias, interval_held=cover),
                  assumption="the lag pattern of the days used holds for the latest days")
    (out / "method.json").write_text(json.dumps(method, indent=1, default=float), encoding="utf-8")
    record(out, ["adjusted.csv", "completeness.csv", "backtest.csv", "method.json"] + (["adjusted_periods.csv"] if cfg["period"] else []))
    print(f"wrote adjusted.csv ({len(daily)} rows), completeness.csv, backtest.csv, method.json; stop rules accepted {len(ACCEPTED)}")


if __name__ == "__main__":
    stops_first(main)
