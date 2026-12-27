#!/usr/bin/env python3
"""Builds a count series from dated records: every period present, partial and provisional periods flagged,
a labelled moving average, and a growth rate with doubling or halving time from a log-linear fit.

Run: python scripts/build_series.py --in data/ready/<table>.csv --out outputs/time-series --date-col <column>
         [--period D|W|M] [--week-start MON] [--group <column>] [--start YYYY-MM-DD] [--end YYYY-MM-DD]
         [--ma 7] [--ma-kind trailing|centred] [--last-complete YYYY-MM-DD | --hold-back 0] [--growth-window 8]
         [--config <file>] [--check]

--end is the date the data were extracted: later empty days are real zeros only up to it.
--last-complete is the last day whose records have settled: every period holding a later day is provisional
(still filling) and stays out of the fit and the average. --hold-back gives a number of latest periods instead.
Settings may come from --config (same names, underscores); a flag given on the command line wins.
--check prints the counts and writes nothing.
Stop rules (SKILL.md, Flag and go on): date-missing, not-iso-date, dated-after-extract, groups-do-not-add-up, and for the
growth of the total: growth-window-thin, trend-bends, counts-jump. One that fires ends the run with its name on the
first line, unless a person listed it under "accept" in the config.
Writes series.csv, growth.csv, method.json and commands.json (the arguments that made them).
Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, math, os, pathlib, shlex, sys
try:
    import numpy as np, pandas as pd
    from scipy import stats
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

DAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
DEFAULTS = dict(period="D", week_start="MON", group=None, start=None, end=None, ma=7, ma_kind="trailing", last_complete=None, hold_back=0, growth_window=8, level=0.95)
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


def period_start(d, period, week_start):
    if period == "D": return d
    if period == "W": return d - pd.to_timedelta((d.dt.day_of_week - DAYS.index(week_start)) % 7, unit="D")
    return d.dt.to_period("M").dt.to_timestamp()


def period_end(s, period):
    return s if period == "D" else s + pd.Timedelta(days=6) if period == "W" else s + pd.offsets.MonthEnd(0)


def glm(X, y, off):
    """Poisson log-linear fit by iterated weighted least squares. Returns coefficients, covariance, Pearson, deviance."""
    b = np.zeros(X.shape[1]); b[0] = math.log(max(y.sum(), 0.5) / np.exp(off).sum())
    for _ in range(100):
        mu = np.exp(X @ b + off); xtw = X.T * mu
        new = np.linalg.solve(xtw @ X, xtw @ (X @ b + (y - mu) / mu))
        done = np.abs(new - b).max() < 1e-10; b = new
        if done: break
    mu = np.exp(X @ b + off)
    dev = 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu)).sum()
    return b, np.linalg.inv((X.T * mu) @ X), ((y - mu) ** 2 / mu).sum(), dev


def growth(starts, days, y, level, weekday):
    """Rate of change per day over the window, with an interval that allows for extra-Poisson scatter."""
    n = len(y); t = (starts - starts[0]).days.to_numpy(float) + days / 2; t = t - t.mean()
    cols = [np.ones(n), t]
    if weekday: cols += [(starts.day_of_week == k).astype(float) for k in range(1, 7)]
    X, off = np.column_stack(cols), np.log(days); df = n - X.shape[1]
    try:
        b, cov, pearson, dev = glm(X, y, off)
        _, _, p2, dev2 = glm(np.column_stack([X, t * t]), y, off)
    except np.linalg.LinAlgError: return None
    phi = max(1.0, pearson / df); se = math.sqrt(phi * cov[1, 1]); q = stats.t.ppf(1 - (1 - level) / 2, df)
    f = max(dev - dev2, 0) / max(1.0, p2 / (df - 1))                 # one extra term: is the trend curved?
    return dict(r=b[1], lo=b[1] - q * se, hi=b[1] + q * se, dispersion=phi, curvature_p=float(stats.f.sf(f, 1, df - 1)))


def growth_row(g, s, cfg):
    use = s[~s["partial"] & ~s["provisional"]].tail(int(cfg["growth_window"]))
    row = dict(group=g, window_start="", window_end="", periods=len(use), events=int(use["count"].sum()))
    weekday = cfg["period"] == "D" and len(use) >= 14
    if len(use) < 6 or row["events"] < 30 or len(use) - (8 if weekday else 2) < 3:
        return {**row, "note": "no fit: needs at least 6 complete periods and 30 events in the window"}
    st = pd.DatetimeIndex(use["period_start"]); days = ((pd.DatetimeIndex(use["period_end"]) - st).days + 1).to_numpy(float)
    row.update(window_start=st[0].date().isoformat(), window_end=use["period_end"].iloc[-1].date().isoformat())
    f = growth(st, days, use["count"].to_numpy(float), float(cfg["level"]), weekday)
    if f is None: return {**row, "note": "no fit: the model could not be solved"}
    pct = lambda r: round(100 * (math.exp(7 * r) - 1), 2)
    row.update(rate_per_day=round(f["r"], 6), lower=round(f["lo"], 6), upper=round(f["hi"], 6), pct_per_7_days=pct(f["r"]), pct_lower=pct(f["lo"]), pct_upper=pct(f["hi"]),
               dispersion=round(f["dispersion"], 2), weekday_terms="yes" if weekday else "no", curvature_p=round(f["curvature_p"], 4))
    clear = f["lo"] > 0 or f["hi"] < 0
    row["direction"] = "no clear change" if not clear else "growing" if f["r"] > 0 else "shrinking"
    row["measure"] = "doubling_days" if f["r"] > 0 else "halving_days"
    row["days"] = round(math.log(2) / abs(f["r"]), 1) if f["r"] != 0 else ""
    if clear: a, b = sorted(math.log(2) / abs(v) for v in (f["lo"], f["hi"])); row.update(days_lower=round(a, 1), days_upper=round(b, 1))
    notes = [] if clear else ["the interval for the rate includes zero, so the doubling or halving time has no interval"]
    if f["curvature_p"] < 0.05: notes.append("the trend bends inside the window: one rate does not describe it")
    return {**row, "note": "; ".join(notes)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--date-col"); ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    for k in DEFAULTS: ap.add_argument("--" + k.replace("_", "-"))
    a = vars(ap.parse_args()); cfg = dict(DEFAULTS)
    try:
        if a["config"]: cfg.update(json.loads(pathlib.Path(a["config"]).read_text(encoding="utf-8")))
        df = pd.read_parquet(a["src"]) if a["src"].endswith(".parquet") else pd.read_csv(a["src"], dtype=str, keep_default_na=False)
    except Exception as e: stop(e)
    cfg.update({k: v for k, v in a.items() if v is not None and k in (*DEFAULTS, "date_col")})
    out = pathlib.Path(a["out"])
    period, ws, grp, col = str(cfg["period"]).upper(), str(cfg["week_start"]).upper()[:3], cfg["group"], cfg.get("date_col")
    if "data/raw" in out.resolve().as_posix() + "/": stop("refusing to write inside data/raw/")
    if period not in ("D", "W", "M") or ws not in DAYS or cfg["ma_kind"] not in ("trailing", "centred"): stop("period is D, W or M; week-start is MON to SUN; ma-kind is trailing or centred")
    if col not in df.columns or (grp and grp not in df.columns): stop(f"no such column: {col if col not in df.columns else grp}")
    for k in ("ma", "hold_back", "growth_window"): cfg[k] = int(cfg[k])
    cfg["level"] = float(cfg["level"]); ma, hold = cfg["ma"], cfg["hold_back"]
    try: [pd.Timestamp(cfg[k]) for k in ("start", "end", "last_complete") if cfg[k]]
    except ValueError: stop("--start, --end and --last-complete must be dates written YYYY-MM-DD")
    if cfg["ma_kind"] == "centred" and ma % 2 == 0: stop("a centred moving average needs an odd number of periods")
    raw = df[col].astype(str).str.strip(); d = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce")
    missing, bad = int((raw == "").sum()), int((d.isna() & (raw != "")).sum())
    start = pd.Timestamp(cfg["start"]) if cfg["start"] else d.min(); end = pd.Timestamp(cfg["end"]) if cfg["end"] else d.max()
    if pd.isna(start) or start > end: stop("no usable dates")
    outside = int(((d < start) | (d > end)).sum()); keep = d.notna() & (d >= start) & (d <= end)
    print(f"rows {len(df)}; used {int(keep.sum())}; date missing {missing}; not an ISO date {bad}; outside {start.date()} to {end.date()} {outside}")
    p = period_start(d[keep], period, ws); first, last = period_start(pd.Series([start, end]), period, ws)
    idx = pd.date_range(first, last, freq={"D": "D", "W": "7D", "M": "MS"}[period])
    ends = pd.DatetimeIndex(period_end(pd.Series(idx), period))
    base = pd.DataFrame({"period_start": idx, "period_end": ends, "partial": (idx < start) | (ends > end)})
    base["provisional"] = ends > pd.Timestamp(cfg["last_complete"]) if cfg["last_complete"] else np.arange(len(idx)) >= len(idx) - hold
    hold = int(base["provisional"].sum())
    groups = {"(all)": p}
    if grp:
        gv = df.loc[keep, grp].astype(str).str.strip().replace("", "(missing)")
        groups.update({g: p[gv == g] for g in sorted(gv.unique())})
    series, fits = [], []
    for g, pg in groups.items():
        s = base.copy(); s.insert(2, "group", g)
        s["count"] = pg.value_counts().reindex(idx, fill_value=0).to_numpy()      # an empty period is a zero, not a gap
        clean = s["count"].where(~s["partial"] & ~s["provisional"]).astype(float)   # a window touching a flagged period has no average
        s["moving_average"] = clean.rolling(ma, center=cfg["ma_kind"] == "centred", min_periods=ma).mean().round(3)
        series.append(s); fits.append(growth_row(g, s, cfg))
    allrows = pd.concat(series, ignore_index=True); allrows["ma_kind"] = f"{cfg['ma_kind']} {ma} periods"
    adds_up = not grp or (allrows[allrows["group"] != "(all)"].groupby("period_start")["count"].sum().to_numpy() == series[0]["count"].to_numpy()).all()
    fit = pd.DataFrame(fits, columns=["group", "window_start", "window_end", "periods", "events", "rate_per_day", "lower", "upper", "pct_per_7_days", "pct_lower", "pct_upper",
                                      "direction", "measure", "days", "days_lower", "days_upper", "dispersion", "weekday_terms", "curvature_p", "note"])
    print(f"periods {len(idx)} ({period}{', weeks start ' + ws if period == 'W' else ''}); partial {int(base['partial'].sum())}; provisional {hold}; "
          f"zero periods {int((series[0]['count'] == 0).sum())}; groups {len(groups) - 1}; groups add up {'yes' if adds_up else 'NO'}")
    f0 = fits[0]
    print(f"growth (all): {f0.get('rate_per_day', 'no fit')} per day ({f0.get('lower', '')} to {f0.get('upper', '')}); {f0.get('direction', f0['note'])}")
    after = int((d > end).sum()) if cfg["end"] else 0
    stop_rule("date-missing", missing > 0.2 * len(df), f"the date {col} is missing in {missing} of {len(df)} rows, over 20%", cfg)
    stop_rule("not-iso-date", bad > 0, f"{bad} values of {col} are not ISO dates: clean-dates first", cfg)
    stop_rule("dated-after-extract", after > 0.01 * len(df), f"{after} of {len(df)} rows are dated after {end.date()}, over 1%", cfg)
    stop_rule("groups-do-not-add-up", not adds_up, "the groups do not add up to the total in every period", cfg)
    stop_rule("growth-window-thin", f0["note"].startswith("no fit: needs"),
              f"the growth window holds {f0['periods']} complete periods and {f0['events']} events: at least 6 and 30 are needed", cfg)
    stop_rule("trend-bends", f0.get("curvature_p", 1) < 0.05, f"curvature_p is {f0.get('curvature_p')}: the trend bends inside the growth window, so one rate does not describe it", cfg)
    stop_rule("counts-jump", f0.get("dispersion", 0) > 4, f"dispersion is {f0.get('dispersion')}, above 4: counts jump more than chance allows", cfg)
    stop_here()
    if a["check"]:
        print("check only: nothing written")
        sys.exit(0)
    out.mkdir(parents=True, exist_ok=True)
    for c in ("period_start", "period_end"): allrows[c] = allrows[c].dt.date
    allrows.to_csv(out / "series.csv", index=False)
    fit.to_csv(out / "growth.csv", index=False)
    method = dict(input=a["src"], settings={k: cfg.get(k) for k in (*DEFAULTS, "date_col")}, first_date=str(start.date()), last_date=str(end.date()),
                  rows=len(df), used=int(keep.sum()), date_missing=missing, not_iso_date=bad, outside_range=outside, groups_add_up=bool(adds_up),
                  growth_model="Poisson log-linear, scatter estimated, t interval" + ("; weekday terms when daily with 14 or more periods" if period == "D" else ""))
    (out / "method.json").write_text(json.dumps(method, indent=1, default=str), encoding="utf-8")
    record(out, ["series.csv", "growth.csv", "method.json"])
    print(f"wrote series.csv ({len(allrows)} rows), growth.csv ({len(fit)} rows), method.json; stop rules accepted {len(ACCEPTED)}")


if __name__ == "__main__":
    stops_first(main)
