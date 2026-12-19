#!/usr/bin/env python3
"""Grouped summary of one table from a confirmed measure definition file.

Run: python scripts/summarise.py --in data/ready/<table>.csv --out outputs/summarise-data
                                 --config config/measures.json [--check]

Each measure is a count, proportion, rate or ratio with its numerator, denominator and interval:
  proportion  Wilson score interval (numerator rows are a subset of denominator rows)
  rate        exact Poisson interval on the count, divided by the exposure
  ratio       numerator and denominator do not nest: Wilson on a/(a+b), turned back into a/b
  count       no interval: it is a count of the rows held, not an estimate
Standardised rows weight each stratum's value by one shared make-up (direct standardisation): a gamma interval
for rates, and for proportions the strata's Wilson limits combined by square-and-add.
--check prints what each rule matches and writes nothing. Exit 0 done, 1 done with blockers, 2 could not run.
"""
import argparse, json, math, pathlib, sys
try:
    import numpy as np, pandas as pd
    from scipy import stats
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

NUMERIC = {">": "gt", ">=": "ge", "<": "lt", "<=": "le"}


def stop(msg):
    print(f"could not run: {msg}"); sys.exit(2)


def blank(s):
    return s.isna() | (s.astype(str).str.strip() == "")


def mask(df, conds):
    """Rows matching every [column, op, value] condition. A missing value matches only 'missing'."""
    m = pd.Series(True, index=df.index)
    for col, op, *val in conds or []:
        if col not in df.columns: stop(f"no column '{col}'")
        s, v = df[col], (val[0] if val else None)
        if op == "missing": m &= blank(s)
        elif op == "present": m &= ~blank(s)
        elif op in ("==", "in"): m &= s.isin(v if op == "in" else [v])
        elif op in ("!=", "not in"): m &= ~blank(s) & ~s.isin(v if op == "not in" else [v])
        elif op in NUMERIC: m &= getattr(pd.to_numeric(s, errors="coerce"), NUMERIC[op])(float(v)).fillna(False)
        else: stop(f"unknown operator '{op}'")
    return m


def wilson(k, n, z):
    if not n or n <= 0: return (np.nan, np.nan)
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_exact(k, a):
    """Exact limits for the mean of a Poisson count k."""
    return (stats.chi2.ppf(a / 2, 2 * k) / 2 if k > 0 else 0.0, stats.chi2.ppf(1 - a / 2, 2 * k + 2) / 2)


def by(df, m, cols, value=None):
    """Count of rows (or sum of a column) where m holds, by group, as {group key tuple: number}."""
    d = df[m]
    v = pd.to_numeric(d[value], errors="coerce") if value else None
    if not cols: return {(): float(v.sum()) if value else float(len(d))}
    s = v.groupby([d[c] for c in cols]).sum() if value else d.groupby(cols).size()
    return {(k if isinstance(k, tuple) else (k,)): float(x) for k, x in s.items()}


def cells(df, me, cols, extra):
    """Numerator and denominator of one measure for every group of one grouping (None: no denominator exists)."""
    den_m = mask(df, me.get("denominator"))
    num_m = mask(df, me.get("numerator")) & (den_m if me["type"] == "proportion" else True)
    num, den = by(df, num_m, cols), {}
    if me["type"] == "rate":
        ex = me["exposure"]
        t = extra[ex["file"]] if ex.get("file") else df[den_m]
        if any(c not in t.columns for c in cols) or ex["column"] not in t.columns: return None   # never invented
        den = by(t, pd.Series(True, index=t.index), cols, ex["column"])
    elif me["type"] != "count": den = by(df, den_m, cols)
    keys = sorted(set(num) | set(den))                               # a group with exposure but no events counts 0
    return pd.DataFrame({"key": keys, "num": [num.get(k, 0.0) for k in keys], "den": [den.get(k, np.nan) for k in keys]})


def estimate(kind, k, n, a, z, per):
    if kind == "count": return k, np.nan, np.nan, "none: a count of rows, not an estimate"
    if not n or n <= 0 or np.isnan(n): return np.nan, np.nan, np.nan, "none: no denominator"
    if kind == "proportion": lo, hi = wilson(k, n, z); return k / n, lo, hi, "Wilson"
    if kind == "rate": lo, hi = poisson_exact(k, a); return per * k / n, per * lo / n, per * hi / n, "exact Poisson"
    lo, hi = wilson(k, k + n, z)                                     # ratio a/b from the share a/(a+b)
    return k / n, lo / (1 - lo) if lo < 1 else np.inf, hi / (1 - hi) if hi < 1 else np.inf, "Wilson on a/(a+b), transformed"


def standardised(c, kind, a, z, per, n_cmp, weights):
    """Directly standardised value for each compared group: sum over strata of weight x stratum value."""
    c = c.assign(cmp=[k[:n_cmp] for k in c["key"]], st=[k[n_cmp:] for k in c["key"]])
    if weights: w = pd.Series({tuple(str(k).split("|")): float(v) for k, v in weights.items()})
    else: w = c.groupby("st")["den"].sum()
    w = w / w.sum(); rows = []
    for g, d in c.groupby("cmp", sort=True):
        d = d.set_index("st").reindex(w.index)
        k, n, crude = d["num"].fillna(0).to_numpy(), d["den"].to_numpy(), d["num"].sum() / d["den"].sum()
        if np.isnan(n).any() or (n <= 0).any():
            rows.append((g, d["num"].sum(), d["den"].sum(), np.nan, np.nan, np.nan, "none: a stratum is empty in this group", crude, 0)); continue
        wv = w.to_numpy(); r = float((wv * k / n).sum())
        if kind == "rate":                                           # gamma interval for a weighted sum of Poisson counts
            v, wm = float(((wv / n) ** 2 * k).sum()), float((wv / n).max())
            lo = v / (2 * r) * stats.chi2.ppf(a / 2, 2 * r * r / v) if r > 0 else 0.0
            hi = (v + wm ** 2) / (2 * (r + wm)) * stats.chi2.ppf(1 - a / 2, 2 * (r + wm) ** 2 / (v + wm ** 2))
            rows.append((g, k.sum(), n.sum(), per * r, per * lo, per * hi, "gamma (weighted Poisson)", per * crude, n.min()))
        else:                                                        # square-and-add of each stratum's Wilson limits
            lim = np.array([wilson(ki, ni, z) for ki, ni in zip(k, n)]); ps = k / n
            lo, hi = r - math.sqrt(((wv * (ps - lim[:, 0])) ** 2).sum()), r + math.sqrt(((wv * (lim[:, 1] - ps)) ** 2).sum())
            rows.append((g, k.sum(), n.sum(), r, max(0.0, lo), min(1.0, hi), "Wilson limits of the strata, combined", crude, n.min()))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if "data/raw" in out.resolve().as_posix() + "/": stop("refusing to write inside data/raw/")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config: {e}")
    read = lambda p: (pd.read_parquet(p).astype("string").fillna("") if str(p).endswith(".parquet") else pd.read_csv(p, dtype=str, keep_default_na=False)).astype(object)
    try: df = read(a.src)
    except Exception as e: stop(f"input: {e}")
    measures, groupings = cfg.get("measures", []), [list(g) for g in cfg.get("group_by", [[]])]
    if [] not in groupings: groupings.insert(0, [])
    std = cfg.get("standardise", [])
    gcols = sorted({c for g in groupings for c in g} | {c for s in std for c in s["compare"] + s["over"]})
    fixed = ["measure", "type", "group_by", "numerator", "denominator", "estimate", "lower", "upper", "per", "interval", "small", "note"]
    if set(gcols) - set(df.columns) or set(gcols) & set(fixed): stop(f"grouping columns missing or clash with output names: {gcols}")
    label = cfg.get("missing_label", "(missing)")
    extra = {}
    for me in measures:
        if me.get("type") not in ("count", "proportion", "rate", "ratio"): stop(f"measure '{me.get('name')}': unknown type")
        f = me.get("exposure", {}).get("file")
        if f and f not in extra:
            try: extra[f] = read(f)
            except Exception as e: stop(f"exposure table: {e}")
    for t in [df, *extra.values()]:
        for c in gcols:
            if c in t.columns: t[c] = t[c].where(~blank(t[c]), label)  # a missing group is its own named group
    level = float(cfg.get("level", 0.95)); alpha = 1 - level; z = stats.norm.ppf(1 - alpha / 2)
    small = cfg.get("small", {"numerator": 5, "denominator": 30})
    print(f"rows {len(df)}; groupings {len(groupings)}; measures {len(measures)}; level {level}")
    for c in gcols: print(f"  group column {c}: {int((df[c] == label).sum())} rows missing, shown as {label}")
    rows, blockers = [], 0
    for me in measures:
        per = float(me.get("per", 1)); used = {c[0] for c in (me.get("numerator") or []) + (me.get("denominator") or [])}
        undetermined = int(pd.concat([blank(df[c]) for c in used], axis=1).any(axis=1).sum()) if used else 0
        total = cells(df, me, [], extra)
        print(f"  {me['name']} ({me['type']}): numerator {total['num'].iloc[0]:g}, denominator {total['den'].iloc[0]:g}, rows with a missing value in a rule column {undetermined}")
        for cols in groupings:
            c = cells(df, me, cols, extra)
            if c is None: print(f"    by {'+'.join(cols)}: skipped, the exposure table has no such column"); continue
            ok = math.isclose(c["num"].sum(), total["num"].iloc[0]) and (me["type"] == "count" or math.isclose(c["den"].sum(), total["den"].iloc[0]))
            if not ok: blockers += 1; print(f"    BLOCKER by {'+'.join(cols)}: groups do not add up to the total")
            for key, r in zip(c["key"], c.to_dict("records")):
                e, lo, hi, how = estimate(me["type"], r["num"], r["den"], alpha, z, per)
                sm = r["num"] < small["numerator"] or (me["type"] != "count" and not (r["den"] >= small["denominator"]))
                rows.append({"measure": me["name"], "type": me["type"], "group_by": "+".join(cols) or "(all)", **dict(zip(cols, key)), "numerator": r["num"], "denominator": r["den"],
                             "estimate": e, "lower": lo, "upper": hi, "per": per if me["type"] == "rate" else "", "interval": how, "small": "yes" if sm else "", "note": me.get("note", "")})
    for s in std:
        me = next((m for m in measures if m["name"] == s["measure"] and m["type"] in ("proportion", "rate")), None)
        if me is None: stop(f"standardise: '{s['measure']}' is not a proportion or rate measure")
        c = cells(df, me, s["compare"] + s["over"], extra)
        if c is None: stop(f"standardise '{s['measure']}': the exposure table lacks {s['compare'] + s['over']}")
        per = float(me.get("per", 1))
        for g, k, n, e, lo, hi, how, crude, least in standardised(c, me["type"], alpha, z, per, len(s["compare"]), s.get("weights")):
            rows.append({"measure": me["name"], "type": me["type"] + "_standardised", "group_by": "+".join(s["compare"]), **dict(zip(s["compare"], g)), "numerator": k, "denominator": n,
                         "estimate": e, "lower": lo, "upper": hi, "per": per if me["type"] == "rate" else "", "interval": how, "small": "yes" if k < small["numerator"] or least < small["denominator"] else "",
                         "note": f"standardised over {'+'.join(s['over'])} to {'given weights' if s.get('weights') else 'the make-up of all rows'}; crude {crude:.6g}"})
    res = pd.DataFrame(rows, columns=fixed[:3] + gcols + fixed[3:])
    for c in ("estimate", "lower", "upper"): res[c] = res[c].astype(float).round(6)
    whole = lambda x: "" if pd.isna(x) else int(x) if float(x).is_integer() else round(float(x), 6)
    for c in ("numerator", "denominator"): res[c] = res[c].map(whole).astype(object)
    words = lambda r: " and ".join(" ".join(str(x) for x in c) for c in r) if r else "all rows"
    defs = pd.DataFrame([{"measure": m["name"], "type": m["type"], "numerator_rule": words(m.get("numerator")),
                          "denominator_rule": "" if m["type"] == "count" else f"sum of {m['exposure']['column']} in {m['exposure'].get('file', 'the same rows')}" if m["type"] == "rate" else words(m.get("denominator")),
                          "per": m.get("per", ""), "interval": estimate(m["type"], 1, 2, alpha, z, 1)[3], "note": m.get("note", "")} for m in measures])
    print(f"summary rows {len(res)}; flagged small {int((res['small'] == 'yes').sum())}; blockers {blockers}")
    if a.check: print("check only: nothing written"); sys.exit(1 if blockers else 0)
    if cfg.get("confirmed") is not True: stop("config is not confirmed. A person sets \"confirmed\": true after reading the measure table (--check shows it)")
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "summary.csv", index=False); defs.to_csv(out / "measures.csv", index=False)
    print(f"wrote summary.csv ({len(res)} rows) and measures.csv ({len(defs)} rows)")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
