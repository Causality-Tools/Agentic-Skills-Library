"""Turn each estimate's interval width, sample size and (where known) completeness and tested coverage into a
High / Medium / Low confidence rating, by a fixed rule a person confirmed before the numbers were seen.

  python scripts/rate_confidence.py --in outputs/summarise-data/summary.csv --config config/quantify-uncertainty.json \
      --out outputs/quantify-uncertainty/summarise-data [--check]

The rule is in the config (see assets/quantify-uncertainty.example.json). A figure gets the lowest rating any one
test gives it: High needs every test at its "high" level, Medium every test at its "medium" level, anything else is Low.
A test whose column is null in the config is left out, and the published rule says so.
Tables name their columns differently: "tables" in the config gives, by file name without .csv, the column names of
a table that differ from "columns" (and "reason": the column that states why a figure has no interval). The
thresholds stay the same for every table. Rate each table into its own folder: --out outputs/quantify-uncertainty/<name>.

--check validates the config and the table and prints the rule in words; it rates nothing and needs no confirmation.
The full run refuses unless the config has "confirmed": true, and refuses a confirmed_by that is a test or stand-in.
Writes confidence.csv (the input rows plus half_width, rating, reason), confidence_rule.md and commands.json (the
arguments that made them).
Stop rule (SKILL.md, Flag and go on): mostly-low, when more than half the rated figures rate Low. Fired, it ends the run with
its name on the first line, unless a person listed it under "accept" in the config.
Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, io, json, os, pathlib, re, shlex, sys

try:
    import numpy as np, pandas as pd
except ImportError as e:
    print(f"missing package: {e.name}"); sys.exit(2)

NAMES = ["High", "Medium", "Low"]
KEY = {"n": "min_n", "completeness": "min_completeness", "coverage": "min_coverage"}      # test -> its threshold in each level


def rule_text(cfg, col):
    rel = cfg["width_scale"] == "relative"
    fw = (lambda v: f"within ±{100 * v:g}% of the estimate") if rel else (lambda v: f"within ±{v:g} {cfg.get('width_unit') or 'units'}")
    parts = {lvl: [f"95% interval {fw(cfg[lvl]['max_half_width'])}"] for lvl in ("high", "medium")}; left = []
    for key, label in (("n", "{:g} or more independent units"), ("completeness", "at least {:.0%} of the expected input present"),
                       ("coverage", "the method's intervals held the known answer at least {:.0%} of the time in testing")):
        if col.get(key):
            for lvl in ("high", "medium"): parts[lvl].append(label.format(cfg[lvl][KEY[key]]))
        else: left.append(key)
    lines = ["# How confidence ratings are given", "", "| Rating | All of these hold for the figure |", "|---|---|",
             f"| High | {'; '.join(parts['high'])} |", f"| Medium | {'; '.join(parts['medium'])} |", "| Low | Anything weaker, or no interval |", ""]
    if left: lines.append(f"Not tested here, because the table has no such column: {', '.join(left)}.")
    if col.get("reason"): lines.append(f"A figure with no interval and a stated reason for none (column {col['reason']}: a count of rows, say) is not an estimate and is not rated.")
    if col.get("coverage"): lines.append("A figure whose method was not tested against a known answer is rated Medium at best.")
    lines += [f"Rule confirmed by {cfg.get('confirmed_by') or '[not confirmed]'} on {cfg.get('confirmed_on') or '[no date]'}, before the figures were rated.",
              "A rating describes sampling uncertainty and data coverage only. It says nothing about whether the measure is the right one.", ""]
    return "\n".join(lines)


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

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--config", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out); parts = out.resolve().parts
    if any(parts[i:i + 2] == ("data", "raw") for i in range(len(parts) - 1)):
        print("refusing to write inside data/raw/"); sys.exit(2)
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")); df = pd.read_csv(a.inp); hi_, med_ = cfg["high"], cfg["medium"]
        col = {**cfg["columns"], **cfg.get("tables", {}).get(pathlib.Path(a.inp).stem, {})}          # this table's own column names
        for key in ("estimate", "lower", "upper") + (("reason",) if col.get("reason") else ()):
            if col[key] not in df.columns: raise KeyError(f"column {col[key]} not in the table")
        tests = [k for k in ("n", "completeness", "coverage") if col.get(k)]
        for k in tests:
            if col[k] not in df.columns: raise KeyError(f"column {col[k]} not in the table")
            if not hi_[KEY[k]] >= med_[KEY[k]]: raise ValueError(f"{KEY[k]}: the high level must be at least the medium level")
        if cfg["width_scale"] not in ("relative", "absolute") or not hi_["max_half_width"] <= med_["max_half_width"]:
            raise ValueError("width_scale is relative or absolute, and the high level must have the narrower max_half_width")
    except (OSError, ValueError, KeyError) as e:
        print(f"could not read the table or the config: {e}"); sys.exit(2)
    text = rule_text(cfg, col); print(text)
    if a.check:
        print(f"rows {len(df)}, tests that can be applied: width, {', '.join(tests) or 'no others'} [check only: nothing rated, nothing written]")
        sys.exit(0)
    if cfg.get("confirmed") is not True:
        print('the rule is not confirmed: a person sets "confirmed": true in the config before any figure is rated. Use --check to see the rule.')
        sys.exit(2)
    if re.search(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", str(cfg.get("confirmed_by") or ""), re.I):
        print(f"the rule was confirmed by '{cfg['confirmed_by']}': a test or stand-in is never a person's yes. Nothing was rated.")
        sys.exit(2)
    est, lo, hi = (pd.to_numeric(df[col[k]], errors="coerce") for k in ("estimate", "lower", "upper"))
    half = (hi - lo) / 2; rel = cfg["width_scale"] == "relative"
    with np.errstate(divide="ignore", invalid="ignore"): width = (half / est.abs()).where(est != 0) if rel else half
    ratings, reasons = [], []
    for i in range(len(df)):
        level, why = 0, []
        def test(value, hi_ok, med_ok, words, missing=2):
            nonlocal level
            g = missing if pd.isna(value) else (2 if not med_ok(value) else (1 if not hi_ok(value) else 0))
            if g: why.append(words(value))
            level = max(level, g)
        said = df[col["reason"]].iloc[i] if col.get("reason") and pd.isna(half.iloc[i]) else None
        if isinstance(said, str) and said.strip():
            ratings.append("Not rated"); reasons.append("no interval, with the reason stated: " + said.strip()); continue
        if pd.isna(half.iloc[i]): level = 2; why.append("no interval")
        elif rel and est.iloc[i] == 0: level = 2; why.append("estimate is zero, so a relative width cannot be given")
        else: test(width.iloc[i], lambda v: v <= hi_["max_half_width"], lambda v: v <= med_["max_half_width"], lambda v: f"interval is ±{100 * v:.0f}%" if rel else f"interval is ±{v:g}")
        for k, words in (("n", lambda v: "units not given" if pd.isna(v) else f"only {v:g} units"),
                         ("completeness", lambda v: "completeness not given" if pd.isna(v) else f"{v:.0%} of expected input present"),
                         ("coverage", lambda v: "method not tested" if pd.isna(v) else f"intervals held the known answer {v:.0%} of the time")):
            if k in tests: test(pd.to_numeric(df[col[k]], errors="coerce").iloc[i], lambda v: v >= hi_[KEY[k]], lambda v: v >= med_[KEY[k]], words,
                                missing=1 if k == "coverage" else 2)          # an untested method is capped at Medium, not failed
        ratings.append(NAMES[level]); reasons.append("; ".join(why) if why else "all tests met at the high level")
    res = df.copy(); res["half_width"] = width.round(4); res["rating"] = ratings; res["reason"] = reasons
    counts = res["rating"].value_counts().reindex(NAMES + ["Not rated"], fill_value=0)
    rated = int(counts[NAMES].sum())
    stop_rule("mostly-low", counts["Low"] > rated / 2, f"{counts['Low']} of {rated} rated figures rate Low, more than half: the table is finer than the data supports", cfg)
    stop_here()
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "confidence.csv", index=False)
    (out / "confidence_rule.md").write_text(text, encoding="utf-8")
    record(out, ["confidence.csv", "confidence_rule.md"])
    print(f"rows {len(res)}, High {counts['High']}, Medium {counts['Medium']}, Low {counts['Low']}, not rated {counts['Not rated']}, tests applied: width, {', '.join(tests) or 'no others'}")


if __name__ == "__main__":
    stops_first(main)
