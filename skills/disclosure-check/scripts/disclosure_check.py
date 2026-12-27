#!/usr/bin/env python3
"""disclosure-check: make a table of counts safe to publish, and prove it.

  python scripts/disclosure_check.py --in data/work/disclosure-check/by_site.csv --out outputs/disclosure-check --config config/disclosure-check.json --check
  python scripts/disclosure_check.py --in data/work/disclosure-check/by_site.csv --out outputs/disclosure-check --config config/disclosure-check.json
  (add --previous <earlier counts.csv> when an earlier release of the same table exists)

--in is a count table: first column the row labels, every other column a category, cells whole numbers, no
totals (the script adds them). In order: (1) a count from 1 to min_count-1 is withheld, in cells and in totals;
(2) with --previous, so is a count that differs from the earlier table's by 1 to min_count-1; (3) more cells
are withheld until none can be worked back; (4) what is left is rounded to round_base.
The proof: for each withheld figure it finds the smallest and largest value consistent with everything published
(rounded cells, rounded totals, the rule itself), by linear programming. Every such range must be at least
min_range wide (default min_count), or nothing is written.
--check prints the counts and writes nothing. Without it the config must hold "confirmed": true; the run writes
<table>.published.csv, <table>.disclosure.csv (status and range per cell, no withheld value) and
<table>.disclosure.json (rules and proof), and commands.json (the arguments that made them).
Stop rules (SKILL.md, Flag and go on): cannot-be-made-safe, over-quarter-withheld, small-total. One that fires ends the run
with its name on the first line, unless a person listed it under "accept" in the config. cannot-be-made-safe is never
accepted: nothing unsafe is written. Exit 0 done, 1 stopped by a rule (nothing written), 2 could not run.
"""
import argparse, contextlib, hashlib, io, json, math, os, pathlib, re, shlex, sys

try:
    import numpy as np, pandas as pd
    from scipy.optimize import linprog
except ImportError as e:
    print(f"disclosure-check could not run: {e.name} is not installed (it needs numpy, pandas and scipy)"); sys.exit(2)

SENSITIVE = ("small", "difference")           # the figures that must not be worked back
SUPPRESSED = SENSITIVE + ("secondary",)       # everything withheld


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def stop(msg):
    print(f"disclosure-check could not run: {msg}"); sys.exit(2)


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


def rounded(t, base):
    return int(base * math.floor(t / base + .5))


def read_counts(path, label):
    """A wide count table -> (row labels, column labels, counts with a total row and a total column added)."""
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    label = label or df.columns[0]
    if label not in df.columns: stop(f"{path} has no column '{label}'")
    try: body = df.drop(columns=label).astype(int).to_numpy()
    except ValueError: stop(f"{path} holds something that is not a whole number")
    if (body < 0).any() or df[label].duplicated().any(): stop(f"{path} has a negative count or a repeated row label")
    full = np.zeros((body.shape[0] + 1, body.shape[1] + 1), dtype=int)
    full[:-1, :-1] = body; full[:-1, -1] = body.sum(1); full[-1, :-1] = body.sum(0); full[-1, -1] = body.sum()
    return list(df[label]), [c for c in df.columns if c != label], full


def ranges(status, shown, rules, targets):
    """What a reader can work out: {cell: (lowest, highest)} over every table that fits what is published.

    Unknowns are all cells and totals. Each row and each column must add up to its total. A published figure
    pins its true value to the numbers that round to it and that the rule would not have withheld.
    """
    k, base, zeros = rules["min_count"], rules["round_base"], rules["suppress_zeros"]
    n_r, n_c = status.shape; idx = np.arange(n_r * n_c).reshape(n_r, n_c); rows = []
    for i in range(n_r):
        r = np.zeros(idx.size); r[idx[i, :-1]] = 1; r[idx[i, -1]] = -1; rows.append(r)
    for j in range(n_c):
        r = np.zeros(idx.size); r[idx[:-1, j]] = 1; r[idx[-1, j]] = -1; rows.append(r)
    bounds = []
    for i in range(n_r):
        for j in range(n_c):
            if status[i, j] != "published": bounds.append((0, None)); continue
            fit = [t for t in range(max(0, shown[i, j] - base), shown[i, j] + base + 1)
                   if rounded(t, base) == shown[i, j] and (t >= k or (t == 0 and not zeros))]
            bounds.append((min(fit), max(fit)))
    out = {}
    for i, j in targets:
        c = np.zeros(idx.size); c[idx[i, j]] = 1
        solve = lambda sign: linprog(sign * c, A_eq=np.array(rows), b_eq=np.zeros(len(rows)), bounds=bounds, method="highs")
        low, high = solve(1), solve(-1)                     # status 3 means unbounded: no upper limit can be worked out
        if low.status != 0 or high.status not in (0, 3):
            stop("the published figures contradict each other; this is a fault in the script, report it")
        out[(i, j)] = (int(round(low.fun)), math.inf if high.status == 3 else int(round(-high.fun)))
    return out


def loop_through(t, cost):
    """The cheapest closed loop of cells through t: a path from t's row to t's column that does not use t.

    Rows and columns are the stops and each cell joins its row to its column (the totals are one more row and
    column). If every cell on such a loop is withheld, t can move up and down without any published sum changing.
    """
    n_r, n_c = cost.shape; start, end = ("r", t[0]), ("c", t[1])
    dist, via, todo = {start: 0.0}, {}, {("r", p) for p in range(n_r)} | {("c", q) for q in range(n_c)}
    while todo:
        u = min(todo, key=lambda x: (dist.get(x, math.inf), x)); todo.discard(u)      # ties broken by name, so every run agrees
        if u not in dist: break
        for other in range(n_c if u[0] == "r" else n_r):
            cell = (u[1], other) if u[0] == "r" else (other, u[1]); v = ("c" if u[0] == "r" else "r", other)
            if cell != t and dist[u] + cost[cell] < dist.get(v, math.inf): dist[v], via[v] = dist[u] + cost[cell], (u, cell)
    path = []
    while end in via and end != start: end, cell = via[end]; path.append(cell)
    return path


def protect(true, status, rules):
    """Withhold more figures until no sensitive one can be worked back. Returns the cells it could not protect."""
    shown, need, banned = np.vectorize(lambda t: rounded(t, rules["round_base"]))(true), rules["min_range"], {}
    pending = {(i, j) for i, j in np.argwhere(np.isin(status, SENSITIVE))}
    while pending:                      # withholding more only ever widens a range, so a cell that passed stays passed
        got = ranges(status, shown, rules, sorted(pending))
        pending = {t for t in pending if got[t][1] - got[t][0] < need}
        for t in sorted(pending, key=lambda t: (got[t][1] - got[t][0], t)):
            while True:
                # the cost of using a cell: published 1, a bit more the larger it is; a zero dear; already withheld nearly free
                dear = np.where(true == 0, 50.0, 1 + true / max(1, true[-1, -1]))
                cost = np.where(status == "published", dear, np.where(true < need, .5, .01))
                for c in banned.get(t, ()): cost[c] = math.inf
                path = loop_through(t, cost)
                new = [c for c in path if status[c] == "published"]
                if new or not path: break
                # that loop is already all withheld and still too tight: rule out its smallest cell and look for another
                banned.setdefault(t, set()).add(min(path, key=lambda c: (true[c], c)))
            for c in new: status[c] = "secondary"
            if new: break
        else:
            return sorted(pending)
    return []


def main():
    ap = argparse.ArgumentParser(description="Threshold, secondary suppression and rounding for a count table, with a proof.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True); ap.add_argument("--check", action="store_true"); ap.add_argument("--previous")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    if not src.is_file(): stop(f"{src} is not a file")
    if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    if not a.check and not confirmed(cfg):
        stop('the config does not hold "confirmed": true and their name in confirmed_by. A person sets it after agreeing the rules')
    table = src.stem
    rules = dict(min_count=5, round_base=1, min_range=None, suppress_zeros=False, publish_row_totals=True, publish_col_totals=True,
                 marker="[c]", total_label="Total", row_label=None)
    rules.update({k: v for k, v in {**cfg, **(cfg.get("tables") or {}).get(table, {})}.items() if k in rules})
    rules["min_range"] = rules["min_range"] or rules["min_count"]
    if rules["min_count"] < 2 or not 1 <= rules["round_base"] <= 2 * rules["min_count"]:
        stop("min_count must be 2 or more, and round_base between 1 and twice min_count (a larger base would print a real count as 0)")
    rlab, clab, true = read_counts(src, rules["row_label"])
    k, low = rules["min_count"], (0 if rules["suppress_zeros"] else 1)
    status = np.full(true.shape, "published", dtype=object)
    status[(true >= low) & (true < k)] = "small"
    if a.previous:                                         # differencing: a small change since the last release shows a small group
        r2, c2, prev = read_counts(a.previous, rules["row_label"])
        if (r2, c2) != (rlab, clab): stop("--previous must have the same row and column labels as --in")
        status[(abs(true - prev) > 0) & (abs(true - prev) < k) & (status == "published")] = "difference"
    if not rules["publish_row_totals"]: status[:-1, -1] = "not_published"
    if not rules["publish_col_totals"]: status[-1, :-1] = "not_published"
    if not (rules["publish_row_totals"] or rules["publish_col_totals"]): status[-1, -1] = "not_published"
    failed = protect(true, status, rules)
    shown = np.vectorize(lambda t: rounded(t, rules["round_base"]))(true)
    hidden = [(i, j) for i, j in np.argwhere(np.isin(status, SUPPRESSED))]
    proof = ranges(status, shown, rules, hidden)          # the proof is a fresh pass over every withheld figure
    narrow = min((r[1] - r[0] for t, r in proof.items() if status[t] in SENSITIVE), default=math.inf)
    safe = not failed and narrow >= rules["min_range"]
    count = {s: int((status == s).sum()) for s in ("published", *SUPPRESSED)}
    share = 100 * (len(hidden)) / max(1, true.size - int((status == "not_published").sum()))
    sens, wide = count["small"] + count["difference"], "unbounded" if narrow == math.inf else narrow
    print(f"table {table}: {len(rlab)} rows by {len(clab)} columns, plus totals; "
          f"min_count {k}, round_base {rules['round_base']}, min_range {rules['min_range']}")
    print(f"withheld: {count['small']} small, {count['difference']} for a small change since the earlier table, "
          f"{count['secondary']} more so none can be worked back ({share:.0f}% of the figures)")
    print(f"proof: {sens} sensitive figures, narrowest range a reader can work out {wide}, "
          f"needed {rules['min_range']}: {'PASS' if safe else 'FAIL'}")
    small_totals = int((status[-1, :] == "small").sum() + (status[:-1, -1] == "small").sum())
    stop_rule("cannot-be-made-safe", not safe, f"{len(failed)} figures cannot be protected in this layout (proof {'failed' if failed else 'too narrow'}): merge categories or drop a breakdown", {})
    stop_rule("over-quarter-withheld", share > 25, f"{len(hidden)} figures would be withheld, {share:.0f}% of the table and over 25%: a table of gaps says little; merge categories first", cfg)
    stop_rule("small-total", small_totals > 0, f"{small_totals} row or column totals are below the minimum count of {k}", cfg)
    stop_here()
    if a.check:
        print("CHECK ONLY, nothing written"); sys.exit(0)
    cell = lambda i, j: rules["marker"] if status[i, j] in SUPPRESSED else str(shown[i, j])
    keep_r = list(range(len(rlab))) + ([len(rlab)] if rules["publish_col_totals"] else [])
    keep_c = list(range(len(clab))) + ([len(clab)] if rules["publish_row_totals"] else [])
    names_r, names_c = rlab + [rules["total_label"]], clab + [rules["total_label"]]
    head = rules["row_label"] or pd.read_csv(src, nrows=0).columns[0]
    out.mkdir(parents=True, exist_ok=True)
    table_rows = [[names_r[i]] + [cell(i, j) for j in keep_c] for i in keep_r]
    pd.DataFrame(table_rows, columns=[head] + [names_c[j] for j in keep_c]).to_csv(out / f"{table}.published.csv", index=False)
    rec = []
    for i in range(true.shape[0]):
        for j in range(true.shape[1]):                      # the record never holds a withheld value, only what can be worked out
            lo_hi = proof.get((i, j), ("", ""))
            rec.append(dict(row=names_r[i], column=names_c[j], status=status[i, j],
                            published=shown[i, j] if status[i, j] == "published" else "",
                            range_low=lo_hi[0], range_high="" if lo_hi[1] == math.inf else lo_hi[1]))
    pd.DataFrame(rec).to_csv(out / f"{table}.disclosure.csv", index=False)
    proved = dict(table=table, input=src.as_posix(), input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                  previous=a.previous, rules=rules, figures=count,
                  proof=dict(method="smallest and largest value of each withheld figure consistent with all published figures, "
                                    "by linear programming",
                             sensitive=sens, withheld=len(hidden), narrowest_range=None if narrow == math.inf else narrow,
                             needed=rules["min_range"], passed=True))
    (out / f"{table}.disclosure.json").write_text(json.dumps(proved, indent=1) + "\n", encoding="utf-8")
    record(out, [f"{table}.published.csv", f"{table}.disclosure.csv", f"{table}.disclosure.json"])
    print(f"DONE: {count['published']} figures published, {len(hidden)} withheld, proof passed. "
          f"Wrote {table}.published.csv, .disclosure.csv, .disclosure.json")
    sys.exit(0)


if __name__ == "__main__":
    stops_first(main)
