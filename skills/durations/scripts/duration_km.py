"""Time between two dated events, counting unfinished items properly (Kaplan-Meier with Greenwood intervals).

  python scripts/duration_km.py --in data/ready/requests.csv --start opened --end closed --extract 2026-12-19 \
      --out outputs/durations [--by category] [--within 1,3,7,14,30] [--issues logs/issues.csv] [--config config/durations.json] [--check]

--extract is the last day the data are complete for. A row with a start and a blank end is still open on that day:
it is censored there, not dropped. --by takes a column, or start:month, start:quarter or start:year to group by
when the item started. Dates must already be clean ISO dates (YYYY-MM-DD, or with a time).
Reads only the columns named, plus _row if the table has it.

Writes <out>/duration_summary.csv, km_curve.csv, duration_audit.csv, and brings this skill's open rows for this
table in the issues log up to date: other skills' rows, and rows a person answered, are left as they are, and writes
commands.json (the arguments that made the files). --check prints the audit and writes nothing.
Stop rules (SKILL.md, Flag and go on): end-before-start, unreadable-dates, dates-after-extract, zero-durations,
never-finishing, few-finished. One that fires ends the run with its name on the first line, unless a person listed it
under "accept" in --config (that file holds nothing else). Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, datetime, io, json, os, pathlib, shlex, sys

try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

Z = 1.959964
ISSUE_COLS = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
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


def km(time, event):
    """Kaplan-Meier share still unfinished S(t) at each distinct time, with log-log Greenwood 95% limits."""
    t = np.unique(time)
    d = np.array([(event & (time == x)).sum() for x in t]); c = np.array([(~event & (time == x)).sum() for x in t])
    n = len(time) - np.concatenate([[0], np.cumsum(d + c)[:-1]])            # at risk just before t
    s = np.cumprod(1 - d / n)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.cumsum(np.where(n > d, d / (n * (n - d)), 0.0))             # Greenwood sum
        se = np.sqrt(v) / np.abs(np.log(s))                                # standard error of log(-log S)
        lo, hi = s ** np.exp(Z * se), s ** np.exp(-Z * se)
    edge = ~np.isfinite(se) | (s <= 0) | (s >= 1)
    lo[edge], hi[edge] = s[edge], s[edge]
    return pd.DataFrame(dict(time=t, at_risk=n, finished=d, censored=c, s=s, s_lo=lo, s_hi=hi))


def first_at_or_below(cur, col, level):
    hit = cur.loc[cur[col] <= level + 1e-12, "time"]
    return float(hit.iloc[0]) if len(hit) else np.nan


def summarise(g, label, within):
    time, event = g["_time"].to_numpy(float), g["_event"].to_numpy(bool)
    cur = km(time, event); n, nf = len(g), int(event.sum()); rows = []
    base = dict(group=label, n=n, finished=nf, open=n - nf)
    weak = "fewer than 30 items: unreliable" if n < 30 else ""
    for name, p in (("median", .5), ("p80", .8), ("p95", .95)):
        est = first_at_or_below(cur, "s", 1 - p)
        # limits: the times at which the band around the curve crosses the same level
        lo, hi = first_at_or_below(cur, "s_lo", 1 - p), first_at_or_below(cur, "s_hi", 1 - p)
        note = weak if np.isfinite(est) else f"not reached: only {100 * (1 - cur['s'].iloc[-1]):.0f}% finished by day {cur['time'].iloc[-1]:g}"
        if np.isfinite(est) and not np.isfinite(hi): note = (note + "; " if note else "") + "upper limit not reached"
        rows.append(dict(base, measure=name, unit="days", estimate=est, lower=lo, upper=hi, note=note))
    for w in within:
        r = cur[cur["time"] <= w].tail(1)
        s, lo, hi = (1.0, 1.0, 1.0) if r.empty else (r["s"].iloc[0], r["s_lo"].iloc[0], r["s_hi"].iloc[0])
        note = weak if w <= time.max() else "beyond the longest follow-up"
        rows.append(dict(base, measure=f"finished_within_{w:g}", unit="share", estimate=1 - s, lower=1 - hi, upper=1 - lo, note=note))
    fin = time[event]
    rows.append(dict(base, measure="median_finished_only", unit="days", estimate=float(np.median(fin)) if nf else np.nan,
                     lower=np.nan, upper=np.nan, note="ignores open items, so biased short: for contrast only"))
    p95f = np.percentile(fin, 95) if nf else np.nan
    stale = int(((~event) & (time > p95f)).sum()) if nf else 0
    rows.append(dict(base, measure="open_longer_than_95pct_of_finished", unit="share", estimate=stale / n, lower=np.nan, upper=np.nan,
                     note="over 0.05 suggests items that will never finish" if stale / n > .05 else ""))
    cur.insert(0, "group", label)
    cur["share_finished"], cur["lower"], cur["upper"] = 1 - cur["s"], 1 - cur["s_hi"], 1 - cur["s_lo"]
    return rows, cur[["group", "time", "at_risk", "finished", "censored", "share_finished", "lower", "upper"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--start", required=True); ap.add_argument("--end", required=True); ap.add_argument("--extract", required=True)
    ap.add_argument("--by"); ap.add_argument("--within", default="1,3,7,14,30"); ap.add_argument("--issues", default="logs/issues.csv")
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cfg = accepted_in(a.config)
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    try:
        head = pd.read_csv(a.inp, nrows=0).columns
        per = {"start:month": "M", "start:quarter": "Q", "start:year": "Y"}.get(a.by)                # group by start period
        use = [c for c in dict.fromkeys([a.start, a.end, None if per else a.by, "_row"]) if c and c in head]
        if a.start not in use or a.end not in use or (a.by and not per and a.by not in use): raise ValueError(f"columns not found among {list(head)}")
        df = pd.read_csv(a.inp, usecols=use, dtype=str, keep_default_na=False)
        extract = pd.Timestamp(a.extract)
    except (OSError, ValueError) as e:
        print(f"could not read input: {e}"); sys.exit(2)
    table = pathlib.Path(a.inp).stem
    if "_row" not in df: df["_row"] = [f"{table}:{i}" for i in range(2, len(df) + 2)]
    s = pd.to_datetime(df[a.start].str.strip(), format="ISO8601", errors="coerce")
    e = pd.to_datetime(df[a.end].str.strip(), format="ISO8601", errors="coerce")
    blank_end = df[a.end].str.strip() == ""
    if per: df[a.by] = s.dt.to_period(per).astype(str)
    timed = any((x.dropna() != x.dropna().dt.normalize()).any() for x in (s, e))                  # times of day present
    stop = extract + pd.Timedelta(days=1) if timed else extract                                   # the extract day is complete
    dur = (e - s).dt.total_seconds() / 86400 if timed else (e - s).dt.days
    cat = np.select([s.isna(), ~blank_end & e.isna(), (s > stop) | (e > stop), dur < 0, blank_end, dur == 0],
                    ["start missing or unreadable", "end unreadable", "date after the extract date", "end before start",
                     "open at extract", "finished, zero duration"], "finished")
    order = ["finished", "finished, zero duration", "open at extract", "start missing or unreadable", "end unreadable",
             "date after the extract date", "end before start"]
    audit = pd.Series(cat).value_counts().reindex(order, fill_value=0).rename_axis("category").reset_index(name="rows")
    audit.loc[len(audit)] = ["TOTAL", len(df)]
    bad = {"start missing or unreadable": (a.start,), "end unreadable": (a.end,), "date after the extract date": (a.end,), "end before start": (a.end,)}
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")            # full UTC time, as every log row
    issues = [dict(zip(ISSUE_COLS, [today, "durations", table, r, bad[c][0], c, "blocker", "repair with clean-dates, or accept the exclusion", "open"]))
              for r, c in zip(df["_row"], cat) if c in bad]                                    # one row per excluded record
    nz = int((cat == "finished, zero duration").sum())
    if nz: issues.append(dict(zip(ISSUE_COLS, [today, "durations", table, "", a.end, f"{nz} finished items have zero duration (kept)", "minor",
                                               "confirm same-day finishes are real, not an end date copied from the start", "open"])))
    issues = pd.DataFrame(issues, columns=ISSUE_COLS)
    ok = np.isin(cat, ["finished", "finished, zero duration", "open at extract"])
    g = df[ok].copy(); g["_event"] = ~blank_end[ok]
    g["_time"] = np.where(g["_event"], dur[ok], (stop - s[ok]).dt.total_seconds() / 86400 if timed else (extract - s[ok]).dt.days)
    blockers = int((issues["severity"] == "blocker").sum()); nf = int(g["_event"].sum())
    print(audit.to_string(index=False))
    if nf < 10:
        print(f"usable items {len(g)}, finished {nf}: too few finished items to estimate a duration"); sys.exit(2)
    within = [float(x) for x in a.within.split(",") if x]
    rows, curves = summarise(g, "all", within); rows, curves = list(rows), [curves]
    if a.by:
        for lev, gg in g.groupby(a.by, sort=True):
            if gg["_event"].sum() < 10: rows.append(dict(group=str(lev), n=len(gg), finished=int(gg["_event"].sum()), open=int((~gg["_event"]).sum()),
                                                         measure="median", unit="days", note="fewer than 10 finished: not estimated")); continue
            r, c = summarise(gg, str(lev), within); rows += r; curves.append(c)
    res = pd.DataFrame(rows)[["group", "measure", "unit", "estimate", "lower", "upper", "n", "finished", "open", "note"]].round(4)
    count = dict(zip(audit["category"], audit["rows"]))
    unread, never = count["start missing or unreadable"] + count["end unreadable"], rows[len(within) + 4]["estimate"]
    stop_rule("end-before-start", count["end before start"] > 0.02 * len(df), f"{count['end before start']} of {len(df)} rows end before they start, over 2%: clean-dates first", cfg)
    stop_rule("unreadable-dates", unread > 0.05 * len(df), f"{unread} of {len(df)} rows have an unreadable date, over 5%: clean-dates first", cfg)
    stop_rule("dates-after-extract", count["date after the extract date"] > 0, f"{count['date after the extract date']} rows hold a date after the extract date {a.extract}", cfg)
    stop_rule("zero-durations", nz > 0.2 * nf, f"{nz} of {nf} finished items have zero duration, over 20%: confirm same-day finishes are real", cfg)
    stop_rule("never-finishing", never > 0.05, f"{100 * never:.1f}% of items have been open longer than 95% of finished ones took, over 5%: some may never finish", cfg)
    stop_rule("few-finished", nf < 30, f"only {nf} finished items, under 30", cfg)
    stop_here()
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        res.to_csv(out / "duration_summary.csv", index=False); pd.concat(curves).round(4).to_csv(out / "km_curve.csv", index=False)
        audit.to_csv(out / "duration_audit.csv", index=False)
        ip = pathlib.Path(a.issues); ip.parent.mkdir(parents=True, exist_ok=True)
        old = pd.read_csv(ip, dtype=str, keep_default_na=False) if ip.exists() else pd.DataFrame(columns=ISSUE_COLS)
        key = lambda d: d["_row"] + "|" + d["column"] + "|" + d["issue"]
        mine = (old["skill"] == "durations") & (old["table"] == table)
        kept = mine & (key(old).isin(key(issues)) | (old["status"] != "open"))                    # same issue again, or a person answered it
        issues = issues[~key(issues).isin(key(old[kept]))]                                        # a row already logged keeps its time and status
        pd.concat([old[~mine | kept], issues]).to_csv(ip, index=False)
        record(out, ["duration_summary.csv", "km_curve.csv", "duration_audit.csv"])
    top = res[res["group"] == "all"].set_index("measure")
    v = lambda x: "not reached" if pd.isna(x) else f"{x:g}"
    f = lambda m: v(top.loc[m, "estimate"]) + ("" if pd.isna(top.loc[m, "estimate"]) else f" ({v(top.loc[m, 'lower'])} to {v(top.loc[m, 'upper'])})")
    print(f"rows {len(df)}, used {len(g)}, finished {nf}, open {len(g) - nf} ({100 * (len(g) - nf) / len(g):.1f}%), zero durations {nz}, rows left out {blockers}, stop rules accepted {len(ACCEPTED)}")
    print(f"{'timestamps' if timed else 'whole days'}: median {f('median')}, 80th percentile {f('p80')}, 95th percentile {f('p95')}; "
          f"finished-only median {top.loc['median_finished_only', 'estimate']:g}" + (" [check only, nothing written]" if a.check else ""))


if __name__ == "__main__":
    stops_first(main)
