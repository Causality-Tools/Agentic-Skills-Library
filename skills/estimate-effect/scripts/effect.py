"""Did a change make a difference? Three designs on period counts, weakest to strongest, each with a 95% interval.

  python scripts/effect.py --in data/ready/events.csv --config config/estimate-effect.json --out outputs/estimate-effect [--check]

The config is the plan, written and confirmed before the after-period is looked at (see assets/estimate-effect.example.json).
--check works without confirmation and reads the before-period only: it shows whether the design can be trusted and
never shows the effect. The full run refuses unless the config has "confirmed": true.

Periods are blocks of period_days counted from the change date, so no block straddles it. Empty periods count as zero.
  before_after   after against before for the changed unit. Any trend or outside event is counted as effect.
  interrupted    the changed unit's own trend carried forward (log-linear, step at the change), interval from the wider of two
                 standard errors (over-dispersion, serial correlation). An outside event at the same date is counted as effect.
  diff_in_diff   the changed unit's after/before ratio divided by the comparison's. Assumes both would have moved
                 by the same proportion without the change. Interval from period-to-period variation in the ratio.
"serial_correlation_lags" in the plan (0 if absent) widens the before_after and diff_in_diff intervals for periods that
carry over into the next: the variance takes in the covariance of periods up to that many apart (Newey-West weights)
and is never smaller than the plain one. It is part of the plan: set it before the plan is confirmed, not after.
Stop rules (SKILL.md, Flag and go on): too-few-periods, under-5-a-period, before-check-failed, serial-correlation,
designs-disagree. One that fires ends the run with its name on the first line, unless a person listed it under "accept"
in the plan. Writes effect.csv, periods.csv, checks.csv and commands.json (the arguments that made them).
Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, os, pathlib, re, shlex, sys

try:
    import numpy as np, pandas as pd
    from scipy import stats
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

NB, SEED = 4000, 1          # draws and seed for the step-and-slope average only
STOPS, ACCEPTED = [], []                                             # stop rules that fired: not accepted, and accepted by a person


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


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


def ratio_ci(y, c, post, lags=0):
    """Ratio of ratios (y after / y before) / (c after / c before) from period sums, with a 95% interval.

    The spread comes from how much y/c varies from one period to the next (not from assuming Poisson counts), on the
    log scale, with a t multiplier so that a handful of periods gives a suitably wide interval. Pass c = 1 for no comparison.
    With lags > 0 the variance of each side takes in the covariance between periods up to `lags` apart, weighted
    1 - lag / (lags + 1) (Newey-West), and is never smaller than the plain variance.
    """
    est = (y[post].sum() / c[post].sum()) / (y[~post].sum() / c[~post].sum())

    def var(m):
        d = y[m] / y[m].mean() - c[m] / c[m].mean()
        d = d - d.mean()
        n = len(d)
        plain = (d ** 2).sum()                                             # periods taken as independent
        carried = sum((1 - k / (lags + 1)) * (d[k:] * d[:-k]).sum() for k in range(1, min(lags, n - 1) + 1))
        return max(plain, plain + 2 * carried) / (n - 1) / n
    v1, v0 = var(post), var(~post)
    df = (v1 + v0) ** 2 / (v1 ** 2 / (post.sum() - 1) + v0 ** 2 / ((~post).sum() - 1)); h = stats.t.ppf(.975, df) * np.sqrt(v1 + v0)
    return est, est * np.exp(-h), est * np.exp(h)


def quasi_poisson(X, y):
    """Log-linear fit by iterated weighted least squares. Returns two covariances: one robust to serial correlation
    (Newey-West), one scaled by the spread against Poisson."""
    b = np.zeros(X.shape[1]); b[0] = np.log(max(y.mean(), 1e-9))
    for _ in range(100):
        mu = np.exp(X @ b); new = np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (mu * (X @ b) + y - mu))
        done = np.abs(new - b).max() < 1e-10; b = new
        if done: break
    mu = np.exp(X @ b); n, p = X.shape; u = X * (y - mu)[:, None]; L = int(4 * (n / 100) ** (2 / 9)); S = u.T @ u
    for lag in range(1, L + 1):
        g = u[lag:].T @ u[:-lag]; S += (1 - lag / (L + 1)) * (g + g.T)
    A = np.linalg.inv(X.T @ (X * mu[:, None])); r = (y - mu) / np.sqrt(mu)
    phi = float((r ** 2).sum() / (n - p))
    return b, A @ S @ A * n / (n - p), A * phi, mu, phi, float(np.corrcoef(r[1:], r[:-1])[0, 1])


def pick(df, rule):
    """Rows matching every column: [values] pair of the rule."""
    m = np.ones(len(df), bool)
    for col, vals in rule.items(): m &= df[col].astype(str).isin([str(v) for v in (vals if isinstance(vals, list) else [vals])]).to_numpy()
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--config", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
        P = int(cfg.get("period_days", 7))
        change = pd.Timestamp(cfg["change_date"])
        tr, co, dc, vc = cfg["treated"], cfg.get("comparison") or {}, cfg["date_column"], cfg.get("value_column")
        rest = co == "rest"                                    # "rest": every row that is not the changed unit
        df = pd.read_csv(a.inp, usecols=list(dict.fromkeys([dc, *tr, *({} if rest else co)] + ([vc] if vc else []))))
        df[dc] = pd.to_datetime(df[dc], format="ISO8601", errors="coerce")
        lo_d, hi_d = pd.Timestamp(cfg["window_start"]), pd.Timestamp(cfg["window_end"])
    except (OSError, ValueError, KeyError) as e:
        print(f"could not read the input or the config: {e!r}"); sys.exit(2)
    if not a.check and not confirmed(cfg):
        print('the plan is not confirmed: a person sets "confirmed": true and their name in confirmed_by in the config before the effect is estimated. Use --check for the before-period checks.')
        sys.exit(2)
    undated = int(df[dc].isna().sum()); df = df.dropna(subset=[dc])
    k = np.floor((df[dc] - change).dt.days / P).astype(int).to_numpy()
    k0, k1 = int(np.ceil((lo_d - change).days / P)), int(np.floor(((hi_d - change).days + 1) / P)) - 1      # whole blocks inside the window
    if a.check: k1 = -1                                                                                     # the after-period stays unread
    wash, lags = int(cfg.get("washout_periods", 0)), int(cfg.get("serial_correlation_lags", 0))
    ks = np.array([x for x in range(k0, k1 + 1) if not 0 <= x < wash])
    val = df[vc].to_numpy(float) if vc else np.ones(len(df))
    def series(m): m = m & (k >= k0) & (k <= k1); return pd.Series(val[m]).groupby(k[m]).sum().reindex(ks, fill_value=0).to_numpy(float)
    y = series(pick(df, tr))
    c = series(~pick(df, tr) if rest else pick(df, co)) if co else None
    post = ks >= 0
    npre, npost = int((~post).sum()), int(post.sum())
    rng = np.random.default_rng(SEED); checks, rules = [], []
    allowed = f"allowed for in the plan: {lags} lags" if lags else ""

    def add(name, value, lo=np.nan, hi=np.nan, ok=True, note="", rule="before-check-failed"):
        checks.append(dict(check=name, value=value, lower=lo, upper=hi, verdict="ok" if ok else "FAIL", note=note))
        rules.append(rule)                                                 # the stop rule a FAIL of this check fires
    add("periods before the change", npre, ok=npre >= 8, note="fewer than 8 gives no usable trend or interval", rule="too-few-periods")
    add("periods of the changed unit with a zero count, before", int((y[~post] == 0).sum()), ok=(y[~post] == 0).mean() <= .2, note="over 20%: use longer periods", rule="under-5-a-period")
    add("mean per period before, changed unit", float(y[~post].mean()), ok=y[~post].mean() >= 5, note="under 5 per period: use longer periods", rule="under-5-a-period")
    if c is not None and npre >= 8:
        add("mean per period before, comparison", float(c[~post].mean()), ok=c[~post].mean() >= 5)
        pre = ~post; half = ks[pre] >= np.median(ks[pre]); r, l, h = ratio_ci(y[pre], c[pre], half, lags)
        add("placebo: pretend the change came halfway through the before-period", r, l, h, ok=l <= 1 <= h, note="should be 1: the two moved together before the change")
        late = ks[pre] >= -4; r, l, h = ratio_ci(y[pre], c[pre], late, lags)
        add("placebo: last 4 periods before the change against the earlier ones", r, l, h, ok=l <= 1 <= h, note="not 1: an early start, or a unit picked because it had just been unusual")
        lr = np.log((y[pre] + .5) / (c[pre] + .5)); f = stats.linregress(ks[pre], lr); hw = stats.t.ppf(.975, npre - 2) * f.stderr
        add("drift per period in log(changed/comparison), before", f.slope, f.slope - hw, f.slope + hw, ok=abs(f.slope) <= hw, note="should be 0")
        res = lr - f.intercept - f.slope * ks[pre]; ac = float(np.corrcoef(res[1:], res[:-1])[0, 1])
        add("correlation of one period's log ratio with the next, before", ac, ok=abs(ac) < .3 or lags > 0, rule="serial-correlation",
            note=allowed or "over 0.3: intervals are too narrow; use longer periods, or set serial_correlation_lags in the plan")
    rows = []
    if not a.check:
        add("periods after the change", npost, ok=npost >= 8, note="fewer than 8: too soon to tell", rule="too-few-periods")
        base = dict(changed_before=y[~post].sum(), changed_after=y[post].sum(), periods_before=npre, periods_after=npost)
        def row(design, r, l, h, how, **kw):
            exp = y[post].sum() / r
            rows.append(dict(design=design, ratio=r, lower=l, upper=h, pct_change=100 * (r - 1), pct_lower=100 * (l - 1), pct_upper=100 * (h - 1),
                             expected_without_change=exp, difference=y[post].sum() - exp, difference_lower=y[post].sum() * (1 - 1 / l),
                             difference_upper=y[post].sum() * (1 - 1 / h), **base, interval=how, **kw))
        how = f"; widened for serial correlation, {lags} lags" if lags else ""
        row("before_after", *ratio_ci(y, np.ones_like(y), post, lags), "period-to-period variation, t" + how)
        t = ks.astype(float); cols = [np.ones_like(t), t, post.astype(float)]; slope = bool(cfg.get("its_slope_change"))
        if slope: cols.append(post * t)
        sp = int(cfg.get("seasonal_period", 0))
        cols += [((ks % sp) == j).astype(float) for j in range(1, sp)]
        X = np.column_stack(cols); b, Vh, Vm, mu, phi, ac = quasi_poisson(X, y); tq = stats.t.ppf(.975, len(y) - X.shape[1])
        V = Vh if Vh[2, 2] > Vm[2, 2] * max(1, 1 / phi) else Vm * max(1, 1 / phi)       # the wider of: serial-correlation robust; spread never below Poisson
        se = np.sqrt(V[2, 2])
        row("interrupted_series", np.exp(b[2]), np.exp(b[2] - tq * se), np.exp(b[2] + tq * se), "step at the change; wider of two standard errors, t")
        if slope:                                           # average over the after-period of fitted against the carried-forward trend
            Xc = X[post].copy(); Xc[:, 2] = 0; Xc[:, 3] = 0; draws = rng.multivariate_normal(b, V, NB)
            avg = np.exp(X[post] @ draws.T).sum(0) / np.exp(Xc @ draws.T).sum(0); l, h = np.percentile(avg, [2.5, 97.5])
            row("interrupted_series_step_and_slope", float(mu[post].sum() / np.exp(Xc @ b).sum()), l, h, "simulated from the fit")
        add("interrupted series: spread against Poisson (1 = as expected)", phi, note="well over 1 widens the interval; it is allowed for")
        add("interrupted series: correlation of one period's residual with the next", ac, ok=abs(ac) < .3, rule="serial-correlation", note="over 0.3: the interval is too narrow; use longer periods")
        if c is not None:
            row("diff_in_diff", *ratio_ci(y, c, post, lags), "period-to-period variation in the ratio, t" + how, comparison_before=c[~post].sum(), comparison_after=c[post].sum())
            apart = (rows[-1]["ratio"] - 1) * (rows[1]["ratio"] - 1) < 0
            add("diff_in_diff and interrupted_series point the same way", float(not apart), ok=not apart, rule="designs-disagree", note="opposite directions: the reason is the finding")
    per = pd.DataFrame(dict(period=ks, starts=[(change + pd.Timedelta(days=int(x) * P)).date().isoformat() for x in ks], after=post.astype(int), changed=y))
    if c is not None: per["comparison"] = c; per["ratio"] = np.where(c > 0, y / np.where(c > 0, c, 1), np.nan)
    chk = pd.DataFrame(checks); eff = pd.DataFrame(rows); failed = int((chk["verdict"] == "FAIL").sum())
    print(chk.round(3).to_string(index=False))
    if len(eff): print(eff[["design", "ratio", "lower", "upper", "pct_change", "difference", "interval"]].round(3).to_string(index=False))
    print(f"rows read {len(df) + undated}, undated {undated}, periods before {npre}, after {npost}, design checks failed {failed}"
          + (" [check only: the after-period was not read, nothing written]" if a.check else ""))
    for ck, rule in zip(checks, rules):
        stop_rule(rule, ck["verdict"] == "FAIL", f"{ck['check']}: {ck['value']:.4g}. {ck['note']}", cfg)
    stop_here()
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        eff.round(4).to_csv(out / "effect.csv", index=False)
        per.round(4).to_csv(out / "periods.csv", index=False)
        chk.round(4).to_csv(out / "checks.csv", index=False)
        record(out, ["effect.csv", "periods.csv", "checks.csv"])


if __name__ == "__main__":
    stops_first(main)
