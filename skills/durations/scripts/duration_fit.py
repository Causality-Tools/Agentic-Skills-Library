"""Fit lognormal, gamma and Weibull distributions to durations by maximum likelihood, allowing for unfinished items
(censoring), extracts that hold finished items only (truncation), and dates recorded to the day.

  python scripts/duration_fit.py --in data/ready/events.csv --start occurred --end finished --extract 2026-12-05 \
      --out outputs/durations [--mode censored|truncated] [--recorded day|floor|exact] [--n-boot 300] [--seed 1]
      [--config config/durations.json] [--check]

--mode censored   open items (blank end) are in the table: each adds "longer than its age so far".
--mode truncated  the table holds finished items only: each is weighed by the chance it had finished by the extract.
--recorded day    both dates are calendar days: a recorded d days means a true time between d-1 and d+1 (default).
--recorded floor  the duration is a count of completed whole days: a recorded d means between d and d+1.
--recorded exact  both columns are timestamps: durations are used as they are.

Negative durations and unreadable dates are left out (duration_km.py lists them). Writes <out>/fit_compare.csv,
fit_curve.csv, fit_sensitivity.csv and commands.json (the arguments that made them). --check fits and prints but writes nothing.
--n-boot is the number of resamples behind the chosen family's limits, --seed their seed.
Stop rules (SKILL.md, Flag and go on): no-family-fits, few-finished. One that fires ends the run with its name on the
first line, unless a person listed it under "accept" in --config (that file holds nothing else).
Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, os, pathlib, shlex, sys

try:
    import numpy as np, pandas as pd
    from scipy import optimize, special, stats
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

FAMILIES = {"lognormal": "sdlog,median", "gamma": "shape,scale", "weibull": "shape,scale"}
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


def frozen(fam, th):
    a, b = np.exp(th)
    return {"lognormal": stats.lognorm, "gamma": stats.gamma, "weibull": stats.weibull_min}[fam](a, scale=b)


def int_cdf(F, fam, x):
    """Integral of the distribution function from 0 to x: x*F(x) minus the partial mean E[T; T <= x]."""
    x = np.clip(np.asarray(x, float), 0, None); a, sc = F.args[0], F.kwds["scale"]
    with np.errstate(divide="ignore"):
        if fam == "gamma": pm = a * sc * stats.gamma.cdf(x, a + 1, scale=sc)
        elif fam == "lognormal": pm = np.exp(np.log(sc) + a * a / 2) * stats.norm.cdf((np.log(x) - np.log(sc) - a * a) / a)
        else: pm = sc * special.gamma(1 + 1 / a) * special.gammainc(1 + 1 / a, (x / sc) ** a)
    return x * F.cdf(x) - pm


def p_at(F, fam, d, rec):
    """Chance of a recorded duration of exactly d."""
    if rec == "exact": return F.pdf(np.maximum(d, 1e-9))
    if rec == "floor": return F.cdf(d + 1) - F.cdf(d)
    return int_cdf(F, fam, d + 1) - 2 * int_cdf(F, fam, d) + int_cdf(F, fam, d - 1)      # start time uniform within its day


def p_upto(F, fam, c, rec):
    """Chance of a recorded duration of c or less."""
    if rec == "exact": return F.cdf(c)
    if rec == "floor": return F.cdf(c + 1)
    return int_cdf(F, fam, c + 1) - int_cdf(F, fam, c)


def fit(fam, d, c, ev, w, mode, rec):
    """d recorded duration, c age at extract, ev finished, w row weights (identical rows are grouped)."""
    def nll(th):
        F = frozen(fam, th); ll = np.zeros(len(d))
        ll[ev] = np.log(np.clip(p_at(F, fam, d[ev], rec), 1e-300, None))
        if mode == "truncated": ll[ev] -= np.log(np.clip(p_upto(F, fam, c[ev], rec), 1e-300, None))
        else: ll[~ev] = np.log(np.clip(1 - p_upto(F, fam, c[~ev], rec), 1e-300, None))
        return -(w * ll).sum()
    x = np.repeat(d[ev], w[ev].astype(int)) + (0.5 if rec == "floor" else 0); x = np.maximum(x, 0.25)
    m, v = x.mean(), max(x.var(), 1e-3); s = np.sqrt(np.log(1 + v / m ** 2))
    start = {"lognormal": [s, m / np.exp(s * s / 2)], "gamma": [m * m / v, v / m], "weibull": [1.2, m]}[fam]
    r = optimize.minimize(nll, np.log(start), method="Nelder-Mead", options=dict(xatol=1e-7, fatol=1e-7, maxiter=4000))
    return r.x, -r.fun, bool(r.success)


def summ(fam, th):
    F = frozen(fam, th)
    return dict(mean=F.mean(), median=F.ppf(.5), p80=F.ppf(.8), p95=F.ppf(.95))


def km_cdf(d, c, ev, w, grid):
    """Kaplan-Meier share finished by each grid time."""
    t = np.where(ev, d, c); u = np.unique(t[ev])
    s = np.cumprod([1 - w[ev & (t == x)].sum() / w[t >= x].sum() for x in u])
    return np.concatenate([[0.0], 1 - s])[np.searchsorted(u, grid, side="right")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--start", required=True); ap.add_argument("--end", required=True); ap.add_argument("--extract", required=True)
    ap.add_argument("--mode", choices=["censored", "truncated"], default="censored")
    ap.add_argument("--recorded", choices=["day", "floor", "exact"], default="day")
    ap.add_argument("--n-boot", type=int, default=300); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cfg = accepted_in(a.config)
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    exact = a.recorded == "exact"
    try:
        df = pd.read_csv(a.inp, usecols=[a.start, a.end], dtype=str, keep_default_na=False)
        ext = pd.Timestamp(a.extract) + pd.Timedelta(days=1 if exact else 0)          # the extract day is complete
    except (OSError, ValueError) as e:
        print(f"could not read input: {e}"); sys.exit(2)
    s = pd.to_datetime(df[a.start].str.strip(), format="ISO8601", errors="coerce")
    e = pd.to_datetime(df[a.end].str.strip(), format="ISO8601", errors="coerce")
    days = (lambda x: x.dt.total_seconds() / 86400) if exact else (lambda x: x.dt.days.astype(float))
    blank = (df[a.end].str.strip() == "").to_numpy(); dur, age = days(e - s).to_numpy(), days(ext - s).to_numpy()
    ev = ~blank & np.isfinite(dur) & (dur >= 0) & (dur <= age)
    keep = ev | (blank & np.isfinite(age) & (age >= 0) & (a.mode == "censored"))
    if a.mode == "truncated" and blank.any(): print(f"note: {int(blank.sum())} open rows ignored in truncated mode; if open items are in the table, use --mode censored")
    left_out = int(len(df) - keep.sum())
    g = pd.DataFrame(dict(d=np.where(ev, dur, 0.0), c=age, ev=ev))[keep].groupby(["d", "c", "ev"]).size().reset_index(name="w")
    d, c, evg, w = g["d"].to_numpy(), g["c"].to_numpy(), g["ev"].to_numpy(), g["w"].to_numpy(float)
    nf = int(w[evg].sum()); n = int(w.sum())
    if nf < 10:
        print(f"finished items {nf}: too few to fit"); sys.exit(2)
    fits = {f: fit(f, d, c, evg, w, a.mode, a.recorded) for f in FAMILIES}
    best = max(fits, key=lambda f: fits[f][1]); rng = np.random.default_rng(a.seed)
    boot = []
    for _ in range(a.n_boot):                                   # resample items, refit the chosen family
        wb = rng.multinomial(n, w / n).astype(float); k = wb > 0
        if wb[k & evg].sum() >= 10: boot.append(list(summ(best, fit(best, d[k], c[k], evg[k], wb[k], a.mode, a.recorded)[0]).values()))
    ci = np.percentile(np.array(boot), [2.5, 97.5], axis=0) if len(boot) >= 50 else np.full((2, 4), np.nan)
    grid = np.arange(0, int(np.ceil(max(d.max(), frozen(best, fits[best][0]).ppf(.99)))) + 1, dtype=float)
    if a.mode == "censored": emp = km_cdf(d, c, evg, w, grid)
    else: emp = np.array([w[d <= x].sum() for x in grid]) / n
    curve = pd.DataFrame(dict(day=grid, empirical=emp)); rows = []
    for f, (th, ll, okc) in fits.items():
        F = frozen(f, th); cdf = p_upto(F, f, grid, a.recorded)
        if a.mode == "truncated":                               # what a table of finished-only items should show
            cu, iw = np.unique(c, return_inverse=True); pc = p_upto(F, f, cu, a.recorded)
            wc = np.bincount(iw, w); cdf = np.array([(wc * np.minimum(p_upto(F, f, np.minimum(x, cu), a.recorded) / pc, 1)).sum() for x in grid]) / n
        curve[f] = cdf; p1, p2 = np.exp(th)
        rows.append(dict(family=f, parameters=FAMILIES[f], p1=p1, p2=p2, loglik=ll, aic=4 - 2 * ll, **summ(f, th),
                         max_gap=float(np.abs(cdf - emp).max()), converged=okc, chosen=f == best))
    comp = pd.DataFrame(rows).sort_values("aic").reset_index(drop=True); comp.insert(6, "delta_aic", comp["aic"] - comp["aic"].min())
    for j, k in enumerate(("mean", "median", "p80", "p95")): comp.loc[comp["chosen"], [k + "_lo", k + "_hi"]] = ci[:, j]
    close = comp.loc[(comp["delta_aic"] < 2) & ~comp["chosen"], "family"].tolist()
    fin = np.repeat(d[evg], w[evg].astype(int))
    sens = [dict(analysis=f"{best}, {a.mode}, recorded={a.recorded} (main)", n=n, **summ(best, fits[best][0]))]
    one = np.ones(len(fin)); nv = fit(best, fin, fin, one.astype(bool), one, "censored", a.recorded)[0]
    sens.append(dict(analysis=f"{best}, finished items only, no allowance for open or unseen items", n=nf, **summ(best, nv)))
    p99 = float(np.ceil(frozen(best, fits[best][0]).ppf(.99))); old = c >= p99
    if w[old].sum() >= 30:                                      # items old enough that nearly all have finished: no model needed
        x = np.repeat(np.where(evg, d, np.inf)[old], w[old].astype(int)); q = lambda p: float(np.quantile(x, p, method="inverted_cdf"))
        sens.append(dict(analysis=f"as recorded, items started {p99:g}+ days before the extract", n=len(x),
                         mean=x.mean(), median=q(.5), p80=q(.8), p95=q(.95)))
    sens = pd.DataFrame(sens).replace(np.inf, np.nan)
    print(comp[["family", "p1", "p2", "aic", "delta_aic", "mean", "median", "p80", "p95", "max_gap", "converged"]].round(3).to_string(index=False))
    print(sens.round(2).to_string(index=False))
    b = comp[comp["chosen"]].iloc[0]
    print(f"items {n}, finished {nf}, open {n - nf}, left out {left_out}, bootstrap fits {len(boot)}")
    print(f"chosen {best}" + (f" (no clear preference over {', '.join(close)})" if close else "") + f": median {b['median']:.2f} ({b['median_lo']:.2f} to {b['median_hi']:.2f}), "
          f"80th {b['p80']:.2f} ({b['p80_lo']:.2f} to {b['p80_hi']:.2f}), 95th {b['p95']:.2f} ({b['p95_lo']:.2f} to {b['p95_hi']:.2f}), "
          f"largest gap from the empirical curve {b['max_gap']:.3f}" + (" [check only, nothing written]" if a.check else ""))
    stop_rule("no-family-fits", b["max_gap"] > 0.05, f"the chosen family, {best}, is {b['max_gap']:.3f} from the empirical curve at its widest, over 0.05: report the Kaplan-Meier figures only", cfg)
    stop_rule("few-finished", nf < 30, f"only {nf} finished items, under 30", cfg)
    stop_here()
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        comp.round(4).to_csv(out / "fit_compare.csv", index=False)
        curve.round(4).to_csv(out / "fit_curve.csv", index=False)
        sens.round(3).to_csv(out / "fit_sensitivity.csv", index=False)
        record(out, ["fit_compare.csv", "fit_curve.csv", "fit_sensitivity.csv"])


if __name__ == "__main__":
    stops_first(main)
