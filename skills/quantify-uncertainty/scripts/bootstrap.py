"""Bootstrap 95% intervals for a statistic with no simple formula, resampling the unit that is independent.

  python scripts/bootstrap.py --in data/ready/events.csv --out outputs/quantify-uncertainty --stat mean --value value \
      [--cluster site] [--by group] [--compare A,B] [--over col] [--equals X] [--q 0.9] [--n-boot 2000] [--seed 1]
      [--config config/quantify-uncertainty.json] [--check]

--stat mean | median | quantile (with --q) | share (rows where --value equals --equals) | ratio (sum of --value over sum of --over)
--cluster  rows from the same cluster are not independent (one customer's orders, one site's readings, one day's
           events): whole clusters are resampled. Without it each row is taken as independent.
--by       an estimate for each group. --compare A,B adds A minus B and A over B, worked out inside each resample
           so that what the two groups share is not counted twice.

Percentile intervals. Writes <out>/bootstrap.csv and commands.json (the arguments that made it). --check prints and writes nothing.
Stop rules (SKILL.md, Flag and go on): under-30-units, resamples-without-value. One that fires ends the run with its name
on the first line, unless a person listed it under "accept" in --config (only that key is read here).
Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run (under 10 units among them).
"""
import argparse, contextlib, io, json, os, pathlib, shlex, sys

try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)


def stat(kind, num, den, w, q):
    """The statistic for rows weighted by how often each was drawn. num is sorted ascending for quantiles."""
    if kind in ("mean", "share"): return (w * num).sum() / w.sum()
    if kind == "ratio": return (w * num).sum() / (w * den).sum()
    cw = np.cumsum(w); return num[min(np.searchsorted(cw, q * cw[-1] - 1e-9), len(num) - 1)]      # smallest value with at least q below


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

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--stat", required=True, choices=["mean", "median", "quantile", "share", "ratio"]); ap.add_argument("--value", required=True)
    ap.add_argument("--over"); ap.add_argument("--equals"); ap.add_argument("--q", type=float, default=.5)
    ap.add_argument("--cluster"); ap.add_argument("--by"); ap.add_argument("--compare")
    ap.add_argument("--n-boot", type=int, default=2000); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); q = .5 if a.stat == "median" else a.q
    cfg = accepted_in(a.config)
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    if (a.stat == "ratio" and not a.over) or (a.stat == "share" and a.equals is None) or (a.compare and not a.by):
        print("ratio needs --over; share needs --equals; --compare needs --by"); sys.exit(2)
    try:
        cols = [c for c in dict.fromkeys([a.value, a.over, a.cluster, a.by]) if c]
        df = pd.read_csv(a.inp, usecols=cols, dtype=str, keep_default_na=False)
    except (OSError, ValueError) as e:
        print(f"could not read input: {e}"); sys.exit(2)
    n_all = len(df)
    if a.stat == "share":
        df = df[df[a.value].str.strip() != ""]; num = (df[a.value].str.strip() == a.equals).to_numpy(float); den = np.ones(len(df))
    else:
        v = pd.to_numeric(df[a.value], errors="coerce"); d = pd.to_numeric(df[a.over], errors="coerce") if a.over else pd.Series(1.0, index=df.index)
        keep = v.notna() & d.notna(); df = df[keep]; num, den = v[keep].to_numpy(float), d[keep].to_numpy(float)
    dropped = n_all - len(df)                                   # blank or unreadable values: left out and counted
    order = np.argsort(num, kind="stable"); num, den = num[order], den[order]; df = df.iloc[order]
    unit, units = (pd.factorize(df[a.cluster])[0], df[a.cluster].nunique()) if a.cluster else (np.arange(len(df)), len(df))
    if units < 10:
        print(f"independent units {units}: too few to bootstrap (need 10)"); sys.exit(2)
    groups = {"all": np.ones(len(df), bool)}
    if a.by: groups.update({str(g): (df[a.by] == g).to_numpy() for g in sorted(df[a.by].unique())})
    pair = a.compare.split(",") if a.compare else None
    if pair and (len(pair) != 2 or any(p not in groups for p in pair)):
        print(f"--compare needs two of the groups {sorted(groups)[:10]}"); sys.exit(2)
    est = {g: stat(a.stat, num[m], den[m], np.ones(m.sum()), q) for g, m in groups.items()}
    rng = np.random.default_rng(a.seed); B = {g: np.full(a.n_boot, np.nan) for g in groups}
    for b in range(a.n_boot):
        w = np.bincount(rng.integers(units, size=units), minlength=units)[unit].astype(float)     # times each row's unit was drawn
        for g, m in groups.items():
            if w[m].sum() > 0 and (a.stat != "ratio" or (w[m] * den[m]).sum() != 0): B[g][b] = stat(a.stat, num[m], den[m], w[m], q)
    rows, empty = [], 0

    def add(name, e, draws, m):
        nonlocal empty
        ok = draws[np.isfinite(draws)]; lo, hi = np.percentile(ok, [2.5, 97.5]); u = len(np.unique(unit[m]))
        note = "fewer than 30 units: the interval is likely too narrow" if u < 30 else ""
        if len(ok) < .99 * a.n_boot: note = (note + "; " if note else "") + f"{a.n_boot - len(ok)} resamples gave no value"
        empty = max(empty, a.n_boot - len(ok))
        rows.append(dict(group=name, stat=a.stat if a.stat != "quantile" else f"quantile {q:g}", estimate=e, lower=lo, upper=hi, se=ok.std(ddof=1),
                         bias=ok.mean() - e, n_rows=int(m.sum()), n_units=u, unit=a.cluster or "row", n_boot=a.n_boot, seed=a.seed, note=note))
    for g, m in groups.items(): add(g, est[g], B[g], m)
    if pair:
        x, y = pair; both = groups[x] | groups[y]
        add(f"{x} minus {y}", est[x] - est[y], B[x] - B[y], both)
        with np.errstate(divide="ignore", invalid="ignore"): add(f"{x} over {y}", est[x] / est[y], B[x] / B[y], both)
    res = pd.DataFrame(rows)
    print(res[["group", "stat", "estimate", "lower", "upper", "se", "n_rows", "n_units", "note"]].round(4).to_string(index=False))
    few = int((res["n_units"] < 30).sum())
    print(f"rows {n_all}, left out (blank or unreadable) {dropped}, unit {a.cluster or 'row'}, units {units}, resamples {a.n_boot}, estimates {len(res)}, with under 30 units {few}"
          + (" [check only, nothing written]" if a.check else ""))
    stop_rule("under-30-units", few > 0, f"{few} estimates rest on fewer than 30 independent units: their intervals are likely too narrow; say so beside them", cfg)
    stop_rule("resamples-without-value", empty > 0.05 * a.n_boot, f"{empty} of {a.n_boot} resamples gave no value for one estimate, over 5%", cfg)
    stop_here()
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        res.round(6).to_csv(out / "bootstrap.csv", index=False)
        record(out, ["bootstrap.csv"])


if __name__ == "__main__":
    stops_first(main)
