#!/usr/bin/env python3
"""Share of items ending in an outcome while some are still open: naive, resolved-only and delay-adjusted.

Run: python scripts/outcome_rates.py --in data/ready/<table>.csv --out outputs/outcome-rates
         --start-col <when it began> --end-col <when it finished> --outcome-col <column>
         --outcome <value of interest> --closed <every value that means finished, comma separated>
         [--group <column>] [--as-of YYYY-MM-DD] [--floor 0.5] [--reps 500] [--seed 1] [--level 0.95]
         [--config <file>] [--check]

naive          outcomes / all items                 low while items that will end in the outcome are still open
resolved_only  outcomes / finished items            leans towards whichever ending arrives sooner
adjusted       outcomes / sum over items of the chance an item of that age would already show the outcome
The chance comes from the time-to-outcome of items that ended in it, estimated only from items old enough
to have shown each duration. The adjusted interval resamples items and re-estimates that timing each time.
--as-of replays an earlier date: later starts are dropped and later endings are treated as still open.
--check prints the counts and writes nothing.
Stop rules (SKILL.md, Flag and go on): ends-before-start, half-recorded-endings, too-early, slow-outcomes,
groups-differ-in-timing, follow-up-lost. One that fires ends the run with its name on the first line, unless a person
listed it under "accept" in the config. Writes outcome_rates.csv, timing.csv, method.json and commands.json (the
arguments that made them). Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, math, os, pathlib, shlex, sys
try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

DEFAULTS = dict(group=None, as_of=None, floor=0.5, reps=500, seed=1, level=0.95)
NEED = ("start_col", "end_col", "outcome_col", "outcome", "closed")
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


def wilson(k, n, z):
    if n <= 0: return (np.nan, np.nan)
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def seen_by(age, dur, D):
    """F[d]: of items that end in the outcome (within D days), the share that show it by d days old.
    Each step uses only items old enough to have shown that duration, so open items do not shorten it."""
    n = int(age.max()) + 1
    tri = np.bincount((age.max() - age) * (D + 1) + dur, minlength=n * (D + 1)).reshape(n, D + 1).astype(float)
    cum = tri.cumsum(1); F = np.ones(D + 1)
    for d in range(D, 0, -1):
        den = cum[:max(n - d, 0), d].sum()
        F[d - 1] = F[d] * (cum[:max(n - d, 0), d - 1].sum() / den if den > 0 else 1.0)
    return F


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    for k in (*NEED, *DEFAULTS): ap.add_argument("--" + k.replace("_", "-"))
    a = vars(ap.parse_args()); cfg = dict(DEFAULTS)
    try:
        if a["config"]: cfg.update(json.loads(pathlib.Path(a["config"]).read_text(encoding="utf-8")))
        df = pd.read_parquet(a["src"]) if a["src"].endswith(".parquet") else pd.read_csv(a["src"], dtype=str, keep_default_na=False)
    except Exception as e: stop(e)
    cfg.update({k: v for k, v in a.items() if v is not None and k in (*NEED, *DEFAULTS)})
    if any(not cfg.get(k) for k in NEED): stop("needs " + ", ".join("--" + k.replace("_", "-") for k in NEED))
    out = pathlib.Path(a["out"]); sc, ec, oc, grp = cfg["start_col"], cfg["end_col"], cfg["outcome_col"], cfg["group"]
    if "data/raw" in out.resolve().as_posix() + "/": stop("refusing to write inside data/raw/")
    for c in (sc, ec, oc, grp):
        if c and c not in df.columns: stop(f"no column '{c}'")
    closed = cfg["closed"] if isinstance(cfg["closed"], list) else [v.strip() for v in str(cfg["closed"]).split(",")]
    target = str(cfg["outcome"])
    if target not in closed: stop("--outcome must be one of the --closed values")
    floor, level, reps = float(cfg["floor"]), float(cfg["level"]), int(cfg["reps"])
    z = {0.9: 1.644854, 0.95: 1.959964, 0.99: 2.575829}.get(level) or stop("level is 0.9, 0.95 or 0.99")
    s = pd.to_datetime(df[sc].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    e = pd.to_datetime(df[ec].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
    val = df[oc].astype(str).str.strip()
    try: as_of = pd.Timestamp(cfg["as_of"]) if cfg["as_of"] else pd.concat([s, e]).max()
    except ValueError: stop("--as-of must be a date written YYYY-MM-DD")
    if pd.isna(as_of): stop("no usable dates")
    hidden = e > as_of                                               # replaying an earlier date: not yet known
    val = val.where(~hidden, ""); e = e.where(~hidden)
    keep = s.notna() & (s <= as_of)
    no_start, later = int(s.isna().sum()), int((s > as_of).sum())
    s, e, val = s[keep], e[keep], val[keep]
    g = df.loc[keep, grp].astype(str).str.strip().replace("", "(missing)").to_numpy() if grp else np.full(len(s), "(all)")
    age = (as_of - s).dt.days.to_numpy(); hit = (val == target).to_numpy(); other = (val.isin(closed) & (val != target)).to_numpy()
    dur = (e - s).dt.days.to_numpy(float); backwards = int(np.nansum(dur < 0))
    untyped, undated = int((e.notna() & ~val.isin(closed)).sum()), int((e.isna() & val.isin(closed)).sum())   # half-recorded endings
    timed = np.isfinite(dur) & (dur >= 0)
    if (hit & timed).sum() < 20: stop(f"only {int((hit & timed).sum())} items with the outcome have usable dates; at least 20 are needed for the timing")
    dur_i = np.where(timed, dur, 0).astype(int); D = int(dur_i[hit & timed].max())

    def rates(ix):
        """All three estimates for every group, for the items in ix (the data, or one resample)."""
        ag, hi, ot, gi = age[ix], hit[ix], other[ix], g[ix]
        m = hi & timed[ix]; F = seen_by(ag[m], dur_i[ix][m], D) if m.any() else np.ones(D + 1)
        w = F[np.minimum(ag, D)]                                     # chance an item this old would already show the outcome
        res = {}
        for name in groups:
            sel = slice(None) if name == "(all)" and grp else gi == name
            res[name] = (len(ag[sel]), int(hi[sel].sum()), int(ot[sel].sum()), float(w[sel].sum()))
        return res, F

    groups = ["(all)"] + (sorted(set(g)) if grp else [])
    base, F = rates(np.arange(len(age)))
    F_other = seen_by(age[other & timed], dur_i[other & timed], int(dur_i[other & timed].max())) if (other & timed).sum() >= 20 else None
    mean_days = lambda f: round(float((1 - f[:-1]).sum()), 1) if f is not None else None
    rng = np.random.default_rng(int(cfg["seed"])); boot = {name: [] for name in groups}
    for _ in range(reps):
        r, _f = rates(rng.integers(0, len(age), len(age)))
        for name, (n, k, o, u) in r.items(): boot[name].append(k / u if u > 0 else np.nan)
    rows, history = [], int(age.max()); short = D > history / 2
    for name, (n, k, o, u) in base.items():
        seen = u / n if n else np.nan; open_share = (n - k - o) / n if n else np.nan
        nl, nh = wilson(k, n, z); rl, rh = wilson(k, k + o, z)
        al, ah = np.nanquantile(boot[name], [(1 - level) / 2, 1 - (1 - level) / 2]) if n else (np.nan, np.nan)
        if k < 10 or o < 10: quote, note = "none", "fewer than 10 items with the outcome or 10 finished otherwise"
        elif open_share <= 0.02: quote, note = "naive", "2% or fewer items are open, so the three estimates agree"
        elif seen < floor: quote, note = "none", f"too early: under {floor:.0%} of eventual outcomes would have shown by now"
        else: quote, note = "adjusted", "the slowest outcomes take over half the history, so later ones cannot be seen yet: the adjusted share may be low" if short else ""
        own = hit & timed & ((g == name) | (name == "(all)"))            # this group's own timing, for comparison only
        days = mean_days(seen_by(age[own], dur_i[own], D)) if own.sum() >= 20 else ""
        rows.append(dict(group=name, items=n, with_outcome=k, finished_otherwise=o, open=n - k - o, mean_days_to_outcome=days, naive=k / n if n else np.nan, naive_lower=nl, naive_upper=nh,
                         resolved_only=k / (k + o) if k + o else np.nan, resolved_lower=rl, resolved_upper=rh, adjusted=k / u if u > 0 else np.nan, adjusted_lower=al, adjusted_upper=ah,
                         expected_seen=seen, quote=quote, note=note))
    res = pd.DataFrame(rows).round(4)
    mo, mx = mean_days(F), mean_days(F_other)
    lean = "unknown" if mx is None else "at about the same speed" if abs(mo - mx) <= 0.2 * max(mo, mx) else "sooner, so resolved-only leans high" if mo < mx else "later, so resolved-only leans low"
    print(f"rows {len(df)}; used {len(age)}; start date missing or not ISO {no_start}; started after {as_of.date()} {later}; "
          f"ended before starting {backwards}; end date but no closing outcome {untyped}; closing outcome but no end date {undated}")
    stale = int((~hit & ~other & (age > max(D, len(F_other) - 1 if F_other is not None else 0))).sum())    # open longer than anything has taken
    print(f"as of {as_of.date()}: outcome '{target}' {int(hit.sum())}; finished otherwise {int(other.sum())}; open {int(len(age) - hit.sum() - other.sum())}, of which open longer than any item has taken {stale}")
    print(f"mean days to the outcome {mo}; to other endings {mx}: the outcome arrives {lean}; longest time to the outcome {D} days in {history} days of history")
    for r in rows: print(f"  {r['group']}: naive {r['naive']:.3f}; resolved-only {r['resolved_only']:.3f}; adjusted {r['adjusted']:.3f} ({r['adjusted_lower']:.3f} to {r['adjusted_upper']:.3f}); quote {r['quote']}")
    n_all, none = len(age), [r["group"] for r in rows if r["quote"] == "none"]
    pace = [r["mean_days_to_outcome"] for r in rows[1:] if r["mean_days_to_outcome"] != ""]
    stop_rule("ends-before-start", backwards > 0, f"{backwards} items end before they start: clean-dates first", cfg)
    stop_rule("half-recorded-endings", max(untyped, undated) > 0.02 * n_all,
              f"{untyped} items have an end date but no closing outcome and {undated} a closing outcome but no end date: one is over 2% of {n_all}", cfg)
    stop_rule("too-early", bool(none), f"nothing can be quoted for {', '.join(none)}: under {floor:.0%} of eventual outcomes would show by now, or under 10 items with the outcome or 10 finished otherwise", cfg)
    stop_rule("slow-outcomes", short, f"the longest time to the outcome is {D} days, more than half the {history} days of history: slower outcomes cannot be seen yet", cfg)
    stop_rule("groups-differ-in-timing", len(pace) > 1 and max(pace) > 1.2 * min(pace),
              f"mean days to the outcome run from {min(pace, default=0)} to {max(pace, default=0)} between groups, over 20% apart: run each group separately", cfg)
    stop_rule("follow-up-lost", stale > 0.02 * n_all, f"{stale} of {n_all} items have been open longer than any item has ever taken, over 2%", cfg)
    stop_here()
    if a["check"]:
        print("check only: nothing written")
        sys.exit(0)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "outcome_rates.csv", index=False)
    Fo = np.ones(D + 1) if F_other is None else np.append(F_other, np.ones(max(0, D + 1 - len(F_other))))[:D + 1]
    pd.DataFrame({"days": np.arange(D + 1), "outcome_seen_by": F.round(4), "other_endings_seen_by": Fo.round(4) if F_other is not None else ""}).to_csv(out / "timing.csv", index=False)
    method = dict(input=a["src"], settings={k: cfg.get(k) for k in (*NEED, *DEFAULTS)}, as_of=str(as_of.date()), rows=len(df), used=len(age), start_missing_or_not_iso=no_start, started_after_as_of=later,
                  ended_before_starting=backwards, end_date_but_no_closing_outcome=untyped, closing_outcome_but_no_end_date=undated,
                  open_longer_than_any_item_has_taken=stale, longest_days_to_outcome=D, history_days=history, mean_days_to_outcome=mo, mean_days_to_other_endings=mx, outcome_arrives=lean,
                  assumption="items finish at the pace earlier items did; time to the outcome is pooled across groups")
    (out / "method.json").write_text(json.dumps(method, indent=1, default=float), encoding="utf-8")
    record(out, ["outcome_rates.csv", "timing.csv", "method.json"])
    print(f"wrote outcome_rates.csv ({len(res)} rows), timing.csv, method.json; stop rules accepted {len(ACCEPTED)}")


if __name__ == "__main__":
    stops_first(main)
