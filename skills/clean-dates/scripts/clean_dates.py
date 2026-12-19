#!/usr/bin/env python3
"""clean-dates: audit, then repair, the date columns of a table (a CSV with one row per record).

  python scripts/clean_dates.py --in data/work/schema-map --out data/work/clean-dates --check
  python scripts/clean_dates.py --in data/work/schema-map --out data/work/clean-dates --config config/clean-dates.json

--in is one CSV, or a stage folder: each table the config names under "tables" is cleaned (with no "tables", each
table that holds the config's columns) and every other table is copied through unchanged, so the next stage finds
every table in one folder.
--check prints the audit and writes <reports>/<table>.dates-check.csv (every cell that would be changed or
flagged; --reports defaults to outputs/clean-dates). It writes no table and no log, and needs no confirmed config.
Without --check the config must hold "confirmed": true; the run writes <out>/<table>.csv (each date column
followed by <col>__clean and <col>__flag) and its rows in logs/changes.csv and logs/issues.csv (--logs names
another folder for the two logs; default logs). Run it from the project folder. Exit 0 done, 1 done with blockers found, 2 could not run. Rules: references/date-rules.md.
"""
import argparse, csv, datetime as dt, json, pathlib, re, shutil, statistics, sys

try:
    import pandas as pd
except ImportError:
    print("clean-dates could not run: pandas is not installed"); sys.exit(2)

SKILL = "clean-dates"
MISSING = {"", "na", "n/a", "nan", "nat", "null", "none", "unknown", "-", "--", "?", "tbc"}
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
EPOCH = dt.date(1899, 12, 30)        # day 0 of the 1900 spreadsheet date system
PROOF = 3                            # rows needed to prove a day-month order for one column and one way of writing
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def stop(msg):
    print(f"clean-dates could not run: {msg}"); sys.exit(2)


def dictionary_personal(config):
    """Columns the shared dictionary marks personal (dictionary.json beside the config, as schema-map writes it)."""
    dic = pathlib.Path(config).parent / "dictionary.json" if config else pathlib.Path("config/dictionary.json")
    try: tables = json.loads(dic.read_text(encoding="utf-8")).get("tables", {}) if dic.is_file() else {}
    except ValueError as e: stop(f"{dic} is not readable ({e})")
    return {c.get("name") for t in tables.values() for c in t.get("columns", []) if c.get("personal") is True}


def mk(y, m, d):
    try: return dt.date(y, m, d)
    except ValueError: return None


def shape(raw):
    """How one value is written, and its numbers: (shape, parts). Numeric day-month shapes start with 'n'."""
    s = raw.strip()
    if s.lower() in MISSING: return "missing", None
    m = re.fullmatch(r"(\d{4})([-/.])(\d{1,2})\2(\d{1,2})(?:[ T]\d{1,2}:\d{2}\S*)?", s)
    if m: return f"yyyy{m[2]}mm{m[2]}dd", (int(m[1]), int(m[3]), int(m[4]))
    m = re.fullmatch(r"(\d{1,2})([-/.])(\d{1,2})\2(\d{4})", s)
    if m: return f"n{m[2]}n{m[2]}yyyy", (int(m[1]), int(m[3]), int(m[4]))
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?[ -]([A-Za-z]{3,9})\.?,?[ -](\d{4})", s)
    if m and m[2][:3].lower() in MONTHS: return "d mon yyyy", (int(m[3]), MONTHS[m[2][:3].lower()], int(m[1]))
    m = re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})", s)
    if m and m[1][:3].lower() in MONTHS: return "mon d yyyy", (int(m[3]), MONTHS[m[1][:3].lower()], int(m[2]))
    if re.fullmatch(r"\d{5}(\.0+)?", s): return "serial", int(float(s))
    return "other", None


def read_cell(raw, orders, serials):
    """One raw value -> (date or None, flag, the other day-month reading or None). Never guesses."""
    sh, p = shape(raw)
    if sh == "missing": return None, "missing", None
    if sh == "other" or (sh == "serial" and not serials): return None, "unreadable", None
    if sh == "serial": return EPOCH + dt.timedelta(days=p), "serial", None
    if not sh.startswith("n"):
        d = mk(*p)
        return d, ("" if d and raw == d.isoformat() else "reformatted" if d else "unreadable"), None
    a, b, y = p
    order = "dmy" if a == b else orders.get(sh) or ("dmy" if a > 12 >= b else "mdy" if b > 12 >= a else None)
    if order is None: return None, ("unreadable" if a > 12 and b > 12 else "ambiguous"), None
    d, alt = (mk(y, b, a), mk(y, a, b)) if order == "dmy" else (mk(y, a, b), mk(y, b, a))
    alone = a == b or a > 12 or b > 12                       # the cell says its own order; otherwise only its column does
    return d, (("reformatted" if alone else "column_order") if d else "unreadable"), (alt if a != b else None)


def merge_log(path, cols, rows, key, table):
    """Replace this skill's rows for this table. A row seen before keeps its first `when` and its `status`."""
    old = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if path.exists() else []
    mine = lambda r: r.get("skill") == SKILL and r.get("table") == table
    seen = {tuple(r[k] for k in key): r for r in old if mine(r)}
    for r in rows:
        prev = seen.get(tuple(r[k] for k in key))
        if prev: r.update({k: prev[k] for k in ("when", "status") if k in prev})
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows([r for r in old if not mine(r)] + rows)


def settle_orders(shapes, stated):
    """Day-month order for each numeric way of writing in one column: ({shape: order or None}, {shape: note}, clash)."""
    orders, notes, clash = {}, {}, []
    for sh in sorted({s for s, _ in shapes if s.startswith("n")}):
        pairs = [p for s, p in shapes if s == sh]
        dmy, mdy = sum(x > 12 >= y for x, y, _ in pairs), sum(y > 12 >= x for x, y, _ in pairs)
        given = stated.get(sh) if isinstance(stated, dict) else (stated if stated in ("dmy", "mdy") else None)
        orders[sh] = given or ("dmy" if dmy >= PROOF and not mdy else "mdy" if mdy >= PROOF and not dmy else None)
        notes[sh] = (f"{orders[sh] or 'order not proved'}{', stated in the config' if given else ''}; "
                     f"{dmy} rows prove day first, {mdy} month first")
        if dmy and mdy and not given: clash.append((sh, dmy, mdy))
    return orders, notes, clash


def heaps_and_spikes(dates):
    """Column-level oddities, as (issue text, suggestion). Nothing is changed because of them."""
    found, per = [], {}
    for day in (1, 15):                   # a day of the month that holds far more than its 1 in 30.4 share
        k, exp = sum(d.day == day for d in dates), len(dates) * 12 / 365.25
        if k >= 2 * exp and k - exp >= 10:
            found.append((f"heaping: {k} of {len(dates)} dates fall on day {day} of the month (about {exp:.0f} expected)",
                          "likely a default for an unknown day; treat the day as unknown in anything measured in days"))
    for d in dates: per[d] = per.get(d, 0) + 1
    for d, k in sorted(per.items()):      # one calendar day far above the fortnight around it
        near = statistics.median(per.get(d + dt.timedelta(days=j), 0) for j in range(-7, 8) if j)
        if k >= 20 and k >= 3 * max(near, 1):
            found.append((f"spike: {k} rows on {d} against a median of {near:g} on the days around it",
                          "a backlog entered in one go or a default date; ask before trusting these rows' dates"))
    return found


def cell_advice(flag, raw, other, lo, hi):
    """What to tell the person about one flagged cell. `other` is the date as read, for a date outside the window."""
    if flag == "unreadable":
        return ("looks like a spreadsheet serial; serials are switched off in the config" if shape(raw)[0] == "serial"
                else "not a date that exists; check the source")
    if flag == "ambiguous":
        return "day and month could be either way and this column gives no proof; state the order in the config if the source is known"
    near = [d for d in (mk(other.year + k, other.month, other.day) for k in (-1, 1)) if d and (not lo or d >= lo) and (not hi or d <= hi)]
    hint = f"the same day in {near[0].year} would be inside, if the year was mistyped" if len(near) == 1 else "check the source"
    return f"outside {lo or 'any start'} to {hi or 'any end'}; {hint}"


def main():
    ap = argparse.ArgumentParser(description="Audit and repair date columns.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--reports", default="outputs/clean-dates")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    if not src.exists(): stop(f"nothing at {src}")
    if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    if not a.check and not confirmed(cfg):
        stop('the config does not hold "confirmed": true and their name in confirmed_by. A person sets it after reading the --check audit')
    if src.is_file(): sys.exit(one(a, cfg, src, out, alone=True))
    files, named = sorted(src.glob("*.csv")), cfg.get("tables")
    absent = [t for t in named or {} if t not in [f.stem for f in files]]
    if absent or not files: stop(f"tables in the config but not in {src}: {absent}" if absent else f"no CSV table in {src}")
    codes, through = [], 0
    for f in files:                       # a stage folder: clean the tables that have date rules, copy the rest through
        code = one(a, cfg, f, out, alone=False) if named is None or f.stem in named else None
        if code is not None: codes.append(code); continue
        through += 1
        if not a.check: out.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, out / f.name)
    if not codes: stop("no table with date columns found")
    print(f"tables: {len(codes)} with date columns, {through} {'would be ' if a.check else ''}copied through unchanged")
    sys.exit(max(codes))


def one(a, cfg, src, out, alone):
    """Audit or repair one table. Returns the exit code, or None when a folder's table has none of the date columns."""
    df = pd.read_csv(src, dtype=str, keep_default_na=False)
    table, now = src.stem, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cfg = {**cfg, **(cfg.get("tables") or {}).get(table, {})}      # a table's own columns, window and pairs come first
    if "_row" not in df.columns: df.insert(0, "_row", [f"{table}:{i}" for i in range(2, len(df) + 2)])
    cols = cfg.get("columns")
    if isinstance(cols, list): cols = {c: {} for c in cols}
    if not cols:                          # no config: take every column where most filled values are written like dates
        cols = {}
        for c in (c for c in df.columns[1:] if not c.endswith(("__clean", "__flag"))):
            sh = [shape(v)[0] for v in df[c]]; n = len(sh) - sh.count("missing")
            if n and (n - sh.count("other") - sh.count("serial")) / n >= .5: cols[c] = {}
    df = df.drop(columns=[c + e for c in cols for e in ("__clean", "__flag") if c + e in df.columns])   # a re-run replaces its own
    absent = [c for c in list(cols) + [c for p in cfg.get("pairs", []) for c in p] if c not in df.columns]
    if (absent or not cols) and not alone and table not in (cfg.get("tables") or {}): return None
    if absent or not cols: stop(f"date columns not in table {table}: {absent}" if absent else "no date columns found")
    serials, personal = cfg.get("serials", True), set(cfg.get("personal", [])) | dictionary_personal(a.config)
    mask = lambda c, v: "[changed]" if c in personal else v
    cells, read_as, changes, issues = {}, {}, [], []

    def issue(row, col, what, severity, suggestion):
        issues.append(dict(when=now, skill=SKILL, table=table, _row=row, column=col, issue=what, severity=severity,
                           suggestion=suggestion, status="open"))

    print(f"table {table}: {len(df)} rows, {len(cols)} date columns" + ("" if a.config else " (found by their values; no config)"))
    for c, opt in cols.items():
        win = opt.get("window") or cfg.get("window") or {}         # a column may carry its own window
        lo, hi = (dt.date.fromisoformat(win[k]) if win.get(k) else None for k in ("min", "max"))
        shapes = [shape(v) for v in df[c]]
        orders, notes, clash = settle_orders(shapes, opt.get("order", "auto"))
        for sh, dmy, mdy in clash:
            issue("*", c, f"both_orders: {sh} has {dmy} rows that prove day first and {mdy} that prove month first", "blocker",
                  "find out which sources write which order; split the table by source or state the order in the config")
        got = [read_cell(v, orders, serials) for v in df[c]]
        for i, (row, raw, (d, flag, alt)) in enumerate(zip(df["_row"], df[c], got)):
            if d and ((lo and d < lo) or (hi and d > hi)):          # a confirmed window says which dates are impossible
                got[i] = (None, "outside_window", None); d, flag, alt = None, "outside_window", d
            new = d.isoformat() if d else ""
            if flag and new != raw:
                changes.append(dict(when=now, skill=SKILL, table=table, _row=row, column=c, old=mask(c, raw), new=mask(c, new), rule=flag))
            if flag in ("unreadable", "ambiguous", "outside_window"): issue(row, c, flag, "major", cell_advice(flag, raw, alt, lo, hi))
        cells[c] = got
        flags, ok = [f for _, f, _ in got], [d for d, _, _ in got if d]
        read_as[c] = flags                                   # as read, before a pair can replace a flag with out_of_order
        n, bad = len(flags) - flags.count("missing"), flags.count("unreadable") + flags.count("ambiguous")
        if n and 100 * bad / n > cfg.get("max_unreadable_pct", 5):
            issue("*", c, f"unreadable_share: {bad} of {n} filled values cannot be read", "blocker", "find the cause before using this column")
        for what, advice in heaps_and_spikes(ok): issue("*", c, what, "minor", advice)
        count, ser = {}, [d for d, f, _ in got if f == "serial"]
        for s, _ in shapes: count[s] = count.get(s, 0) + 1
        if ser: notes["serial"] = f"would read {min(ser)} to {max(ser)}"
        print(f"column {c}: {n} filled, {len(flags) - n} missing, {flags.count('')} already ISO")
        print("  written as: " + "; ".join(f"{s} {k}" + (f" ({notes[s]})" if s in notes else "")
                                          for s, k in sorted(count.items(), key=lambda x: -x[1]) if s != "missing"))
        print(f"  result: {len(ok)} readable, " + ", ".join(f"{flags.count(k)} {k}" for k in ("unreadable", "ambiguous", "outside_window"))
              + (f"; range {min(ok)} to {max(ok)}" if ok else ""))
        if any(s.startswith("n") for s, _ in shapes):
            print(f"  column_order: {flags.count('column_order')} of the readable dates could be read either way alone and rest on the column's day-month order")
    for first, later in cfg.get("pairs", []):
        both = wrong = 0
        for i, row in enumerate(df["_row"]):
            (d1, _, alt1), (d2, _, alt2) = cells[first][i], cells[later][i]
            if not (d1 and d2): continue
            both += 1
            if d2 >= d1: continue
            wrong += 1                     # flag both, change neither: nobody can tell which of the two is wrong
            cells[first][i], cells[later][i] = (d1, "out_of_order", alt1), (d2, "out_of_order", alt2)
            fixes = [c for c, yes in ((first, alt1 and alt1 <= d2), (later, alt2 and alt2 >= d1)) if yes]
            hint = f"; reading {fixes[0]} with day and month the other way round would put them in order" if fixes else ""
            issue(row, later, f"out_of_order: {later} is before {first}", "major", "both values kept; one is wrong, check the source" + hint)
        print(f"pair {first} then {later}: {wrong} of {both} rows with both dates are out of order")
    iso = lambda c, i: cells[c][i][0].isoformat() if cells[c][i][0] else ""
    if a.check:
        rows = [dict(_row=r, column=c, raw=mask(c, df[c].iloc[i]), would_be=mask(c, iso(c, i)), flag=cells[c][i][1], read_as=read_as[c][i])
                for i, r in enumerate(df["_row"]) for c in cols if cells[c][i][1] and (cells[c][i][1] != "missing" or df[c].iloc[i])]
        rep = pathlib.Path(a.reports)
        if "/data/raw/" in rep.resolve().as_posix() + "/": stop("--reports is inside data/raw/, which is never written to")
        rep.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows, columns=["_row", "column", "raw", "would_be", "flag", "read_as"]).to_csv(rep / f"{table}.dates-check.csv", index=False)
    else:
        out.mkdir(parents=True, exist_ok=True)
        for c in cols:
            at = df.columns.get_loc(c) + 1
            df.insert(at, c + "__clean", [iso(c, i) for i in range(len(df))])
            df.insert(at + 1, c + "__flag", [f for _, f, _ in cells[c]])
        df.to_csv(out / f"{table}.csv", index=False)
        merge_log(pathlib.Path(a.logs) / "changes.csv", CHANGES, changes, ("_row", "column", "old", "new", "rule"), table)
        merge_log(pathlib.Path(a.logs) / "issues.csv", ISSUES, issues, ("_row", "column", "issue"), table)
    by, blockers = {}, sum(r["severity"] == "blocker" for r in issues)
    for r in issues: by[r["issue"].split(":")[0]] = by.get(r["issue"].split(":")[0], 0) + 1
    rest = sum(f.count("column_order") for f in read_as.values())
    print(("CHECK ONLY, nothing changed: " if a.check else "DONE: ")
          + f"{len(changes)} cells {'would differ' if a.check else 'differ'} from raw in __clean, {rest} of them read by their column's day-month order; "
          + f"{len(issues)} issues ({', '.join(f'{k} {v}' for k, v in sorted(by.items())) or 'none'}); {blockers} blockers")
    return 1 if blockers else 0


if __name__ == "__main__":
    main()
