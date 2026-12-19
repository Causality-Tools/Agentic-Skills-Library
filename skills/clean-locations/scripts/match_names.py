#!/usr/bin/env python3
"""clean-locations, part 1: standardise place names against a reference list, through a confirmed mapping only.

  python scripts/match_names.py --in data/work/clean-values --out data/work/clean-locations/names --config config/clean-locations.json --check
  python scripts/match_names.py --in data/work/clean-values --out data/work/clean-locations/names --config config/clean-locations.json

--in is one CSV, or a stage folder: each table with "names" in the config is treated and every other table is
copied through unchanged, so check_points.py finds every table in one folder.
--check prints counts and writes <reports>/<table>.name-suggestions.csv (--reports defaults to
outputs/clean-locations): each value that is not a reference name, how many rows hold it, and a draft target for
a person to confirm. It writes no table and no log.
Without --check the config must hold "confirmed": true. The run writes <out>/<table>.csv with <col>__clean and
<col>__flag beside each name column, and its rows in logs/changes.csv and logs/issues.csv (--logs names
another folder for the two logs; default logs).
A name is changed only when it is a key of the mapping. A suggestion is never applied from here.
Exit 0 done, 1 done with blockers found, 2 could not run.
"""
import argparse, csv, datetime as dt, difflib, json, pathlib, re, shutil, sys, unicodedata

try:
    import pandas as pd
except ImportError:
    print("clean-locations could not run: pandas is not installed"); sys.exit(2)

SKILL = "clean-locations"
MISSING = {"", "na", "n/a", "nan", "null", "none", "unknown", "-", "--", "?"}
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def dictionary_personal(config):
    """Columns the shared dictionary marks personal (dictionary.json beside the config, as schema-map writes it)."""
    dic = pathlib.Path(config).parent / "dictionary.json" if config else pathlib.Path("config/dictionary.json")
    try: tables = json.loads(dic.read_text(encoding="utf-8")).get("tables", {}) if dic.is_file() else {}
    except ValueError as e: stop(f"{dic} is not readable ({e})")
    return {c.get("name") for t in tables.values() for c in t.get("columns", []) if c.get("personal") is True}


def stop(msg):
    print(f"clean-locations could not run: {msg}"); sys.exit(2)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def suggest(value, ref):
    """A draft target for one unmatched name, and why. A person confirms it."""
    k = norm(value)
    same = [r for r in ref if norm(r) == k]
    if len(same) == 1:
        return same[0], "same after removing case, spacing, accents and punctuation"
    scored = sorted(((difflib.SequenceMatcher(None, k, norm(r)).ratio(), r) for r in ref), reverse=True)
    best, nxt = scored[0], (scored[1][0] if len(scored) > 1 else 0)
    if best[0] >= .85 and best[0] - nxt >= .10:
        return best[1], f"closest reference name (similarity {best[0]:.2f}, next {nxt:.2f})"
    if best[0] >= .85:
        return "", "two reference names are about as close"
    return "", f"no reference name is close (best {best[0]:.2f})"


def reference_names(ref):
    """The official names: a column of a table, or a property of the features of a boundary file."""
    try:
        if "property" in ref:
            feats = json.loads(pathlib.Path(ref["file"]).read_text(encoding="utf-8")).get("features", [])
            names = {str((f.get("properties") or {}).get(ref["property"], "")) for f in feats}
        else:
            names = set(pd.read_csv(ref["file"], dtype=str, keep_default_na=False)[ref["column"]])
    except (OSError, ValueError, KeyError) as e:
        stop(f"reference not readable ({e})")
    return sorted(names - {""}) or stop(f"the reference {ref['file']} holds no names")


def merge_log(path, cols, rows, key, table, part):
    """Replace this script's rows for this table. A row seen before keeps its first `when` and its `status`."""
    old = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if path.exists() else []
    mine = lambda r: r.get("skill") == SKILL and r.get("table") == table and r.get("column") in part
    seen = {tuple(r[k] for k in key): r for r in old if mine(r)}
    for r in rows:
        prev = seen.get(tuple(r[k] for k in key))
        if prev: r.update({k: prev[k] for k in ("when", "status") if k in prev})
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows([r for r in old if not mine(r)] + rows)


def main():
    ap = argparse.ArgumentParser(description="Standardise place names through a confirmed mapping.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True); ap.add_argument("--check", action="store_true")
    ap.add_argument("--logs", default="logs"); ap.add_argument("--reports", default="outputs/clean-locations")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    if not src.exists(): stop(f"nothing at {src}")
    if "/data/raw/" in pathlib.Path(a.reports).resolve().as_posix() + "/": stop("--reports is inside data/raw/, which is never written to")
    if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    if not a.check and not confirmed(cfg):
        stop('the config does not hold "confirmed": true and their name in confirmed_by. A person sets it after agreeing the mapping')
    if src.is_file(): sys.exit(one(a, cfg, src, out))
    files, named = sorted(src.glob("*.csv")), cfg.get("tables") or {}
    if not files: stop(f"no CSV table in {src}")
    codes, through = [0], 0
    for f in files:                       # a stage folder: the tables with names in the config, the rest copied through
        if (named.get(f.stem) or {}).get("names"): codes.append(one(a, cfg, f, out)); continue
        through += 1
        if not a.check: out.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, out / f.name)
    print(f"tables: {len(codes) - 1} with name columns, {through} {'would be ' if a.check else ''}copied through unchanged")
    sys.exit(max(codes))


def one(a, cfg, src, out):
    """Check or apply one table. Returns the exit code."""
    df = pd.read_csv(src, dtype=str, keep_default_na=False)
    table, now = src.stem, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    specs = ((cfg.get("tables") or {}).get(table) or {}).get("names") or stop(f"the config lists no name columns for table '{table}'")
    if "_row" not in df.columns: df.insert(0, "_row", [f"{table}:{i}" for i in range(2, len(df) + 2)])
    personal = set(cfg.get("personal", [])) | dictionary_personal(a.config)
    mask = lambda c, v: "[changed]" if c in personal else v
    changes, issues, drafts, blockers = [], [], [], 0
    for spec in specs:
        c, mapping = spec["column"], spec.get("mapping") or {}
        if c not in df.columns: stop(f"column {c} is not in {table}")
        names = reference_names(spec["reference"])
        wrong = [k for k, v in mapping.items() if v not in names]
        if wrong: stop(f"{len(wrong)} mapping targets for {c} are not reference names")
        df = df.drop(columns=[x for x in (c + "__clean", c + "__flag") if x in df.columns])     # a re-run replaces its own columns
        clean, flags = [], []
        for row, raw in zip(df["_row"], df[c]):
            if raw.strip().lower() in MISSING: new, flag = "", "missing"
            elif raw in names: new, flag = raw, ""
            elif raw in mapping: new, flag = mapping[raw], "mapped"
            else: new, flag = "", "unmatched"
            clean.append(new); flags.append(flag)
            if new != raw:
                changes.append(dict(when=now, skill=SKILL, table=table, _row=row, column=c, old=mask(c, raw), new=mask(c, new), rule=flag))
            if flag == "unmatched":
                issues.append(dict(when=now, skill=SKILL, table=table, _row=row, column=c, issue="unmatched", severity="major",
                                   suggestion="not a reference name and not in the confirmed mapping", status="open"))
        tally = {f or "matched": flags.count(f) for f in sorted(set(flags))}
        todo = df[c][[f == "unmatched" for f in flags]].value_counts().sort_index()
        for v, k in todo.items():                       # distinct values and counts, never row keys
            drafts.append(dict(column=c, value=mask(c, v), rows=k, suggested=suggest(v, names)[0], why=suggest(v, names)[1]))
        filled = len(df) - tally.get("missing", 0)
        if filled and 100 * tally.get("unmatched", 0) / filled > 5:
            blockers += 1
            issues.append(dict(when=now, skill=SKILL, table=table, _row="*", column=c, severity="blocker", status="open",
                               issue=f"unmatched_share: {tally['unmatched']} of {filled} filled values are not reference names",
                               suggestion="extend the mapping, or check that this is the right reference list"))
        at = df.columns.get_loc(c) + 1
        df.insert(at, c + "__clean", clean); df.insert(at + 1, c + "__flag", flags)
        print(f"names {c}: {len(names)} reference names; " + ", ".join(f"{k} {v}" for k, v in tally.items())
              + f"; {len(todo)} distinct unmatched values")
    if a.check:
        rep = pathlib.Path(a.reports); rep.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(drafts, columns=["column", "value", "rows", "suggested", "why"]).to_csv(rep / f"{table}.name-suggestions.csv", index=False)
    else:
        part = {s["column"] for s in specs}
        out.mkdir(parents=True, exist_ok=True)
        df.to_csv(out / f"{table}.csv", index=False)
        merge_log(pathlib.Path(a.logs) / "changes.csv", CHANGES, changes, ("_row", "column", "old", "new", "rule"), table, part)
        merge_log(pathlib.Path(a.logs) / "issues.csv", ISSUES, issues, ("_row", "column", "issue"), table, part)
    print(("CHECK ONLY, nothing changed: " if a.check else "DONE: ")
          + f"{len(changes)} cells {'would differ' if a.check else 'differ'} from raw in __clean, {len(issues)} issues, {blockers} blockers")
    return 1 if blockers else 0


if __name__ == "__main__":
    main()
