#!/usr/bin/env python3
"""Applies a confirmed source-to-target column mapping and writes new tables shaped like the data dictionary.

  python scripts/apply_schema_map.py --in data/work/data-intake --out data/work/schema-map \
      --config config/schema-map.json [--check] [--logs logs]

It renames, selects and orders columns. A source column that a person confirmed as personal at the profile
(config/data-profile.json, or the path under "profile" in the config) must be marked personal in the dictionary
under its new name: if not, that is a blocker, so the mark reaches every later skill through the dictionary. It never changes a value, a type or a row: values are cleaned by the
cleaning skills and tested by data-validate. Tables go to --out; column-map.csv and dictionary.csv go to
--reports (default outputs/schema-map). --check writes the two reports only: no table, no log. A real run needs "confirmed": true in the config and stops, writing nothing, if any blocker
is found (for example a source column nobody has decided about). Exit 0 done, 1 blockers found, 2 could not run.
"""
import argparse, json, re, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("STOP: this script needs pandas. Ask before installing it (python -m pip install pandas).")
    sys.exit(2)

SKILL = "schema-map"
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
TYPES = ["text", "integer", "number", "date", "datetime", "boolean", "category", "id"]
NAME = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")
FIT = {"integer": r"[+-]?\d+", "number": r"[+-]?(\d+\.?\d*|\.\d+)", "date": r"\d{4}-\d{2}-\d{2}",
       "datetime": r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}.*", "boolean": r"(?i)true|false"}


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def stop(msg):
    print(f"STOP: {msg}")
    sys.exit(2)


def load_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        stop(f"cannot read the {what} at {path}: {e}")


def read_tables(path):
    """Every CSV in a folder, or the one file, read as text so nothing is converted on the way in."""
    p = Path(path)
    files = sorted(p.glob("*.csv")) if p.is_dir() else [p]
    if not files or not all(f.is_file() for f in files):
        stop(f"no CSV found at {path}")
    out = {}
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8")
        if "_row" not in df.columns:  # no intake step ran: number the rows here, first data row = 1
            df.insert(0, "_row", [f"{f.stem}:{i}" for i in range(2, len(df) + 2)])
        out[f.stem] = df
    return out


def safe_out(path, make=True):
    p = Path(path).resolve()
    if any(a == "data" and b == "raw" for a, b in zip(p.parts, p.parts[1:])):
        stop("refusing to write inside data/raw/")
    if make:
        p.mkdir(parents=True, exist_ok=True)
    return p


def write_log(path, fields, rows, tables):
    """Replace this skill's rows for these tables. A row that is unchanged keeps its date and an accepted status."""
    keys = [f for f in fields if f not in ("when", "status", "suggestion", "severity")]
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).is_file() else pd.DataFrame(columns=fields)
    mine = (old["skill"] == SKILL) & old["table"].isin(tables)
    seen = {tuple(r[k] for k in keys): r for r in old[mine].to_dict("records")}
    now, new = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), []
    for r in rows:
        r = {**{f: "" for f in fields}, **r, "skill": SKILL}
        was = seen.get(tuple(str(r[k]) for k in keys), {})
        r["when"] = was.get("when", now)
        if "status" in fields:
            r["status"] = "accepted" if was.get("status") == "accepted" else "open"
        new.append(r)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.concat([old[~mine], pd.DataFrame(new, columns=fields)]).to_csv(path, index=False)


def check_dictionary(tables, note):
    """Every column says what it is: a name, one type, required, personal, a description; a category its values."""
    for t, spec in tables.items():
        names = [c.get("name", "") for c in spec.get("columns", [])]
        for c in spec.get("columns", []):
            n = c.get("name", "")
            if not NAME.fullmatch(n):
                note(t, n, "dictionary: name is not lowercase snake_case", "blocker", "letters, digits and single underscores")
            if names.count(n) > 1:
                note(t, n, "dictionary: name is used twice", "blocker", "one entry per column")
            if c.get("type") not in TYPES:
                note(t, n, "dictionary: type is missing or unknown", "blocker", "one of " + ", ".join(TYPES))
            if not isinstance(c.get("required"), bool) or not isinstance(c.get("personal"), bool):
                note(t, n, "dictionary: required and personal must each be true or false", "blocker", "a person decides both")
            if len(str(c.get("description", "")).strip()) < 3:
                note(t, n, "dictionary: no description", "major", "one plain sentence, with the unit if it has one")
            if c.get("type") == "category" and not c.get("allowed"):
                note(t, n, "dictionary: category without allowed values", "major", "a list, or \"<table>.<column>\"")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of CSV tables, or one CSV")
    ap.add_argument("--out", required=True, help="folder for the new tables, one CSV each")
    ap.add_argument("--reports", default="outputs/schema-map")
    ap.add_argument("--config", default="config/schema-map.json")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true", help="report only: no table, no log")
    a = ap.parse_args()
    cfg = load_json(a.config, "mapping")
    if not a.check and not confirmed(cfg):
        stop('the mapping is not confirmed. Run with --check, show the result, and let a person set "confirmed": true and their name in confirmed_by.')
    dic = load_json(cfg.get("dictionary", "config/dictionary.json"), "dictionary").get("tables", {})
    source, out, rep = read_tables(a.src), safe_out(a.out, make=not a.check), safe_out(a.reports)
    issues, cmap, renames, made = [], [], [], {}

    def note(table, column, issue, severity, suggestion=""):
        issues.append(dict(table=table, _row="", column=column, issue=issue, severity=severity, suggestion=suggestion))

    check_dictionary(dic, note)
    profile = Path(cfg.get("profile", "config/data-profile.json"))   # the personal list a person confirmed at the profile, by source names
    marked = load_json(profile, "profile config") if profile.is_file() else {}
    agreed = confirmed(marked)
    personal, cleared = (set(marked.get(k, [])) if agreed else set() for k in ("personal", "not_personal"))
    was_personal = lambda table, column: bool({column, f"{table}.{column}"} & personal) and not {column, f"{table}.{column}"} & cleared
    for target, m in cfg.get("tables", {}).items():
        spec, src = dic.get(target), source.get(m.get("source", target))
        if spec is None or src is None:
            note(target, "", "target table is not in the dictionary" if spec is None else f"source table '{m.get('source', target)}' was not found",
                 "blocker", "fix the table name in the mapping")
            continue
        cols, keep, drop = m.get("columns", {}), m.get("keep", []), m.get("drop", {})
        new, used = pd.DataFrame({"_row": src["_row"]}), list(cols.values())

        def row(s, t, action, c=None, fit="", why=""):
            cmap.append(dict(table=target, source_table=m.get("source", target), source_column=s, target_column=t, action=action,
                             type=(c or {}).get("type", ""), personal=str((c or {}).get("personal", "")).lower(), fit_pct=fit, note=why))

        for c in spec.get("columns", []):
            n, s = c.get("name", ""), cols.get(c.get("name", ""))
            if s is None:
                row("", n, "absent", c)
                note(target, n, "target column has no source column", "blocker" if c.get("required") else "minor",
                     "map a source column to it" if c.get("required") else "optional: left out of the new table")
            elif s not in src.columns:
                note(target, n, f"mapped source column '{s}' is not in the source table", "blocker", "the source changed: redraft the mapping")
            else:
                new[n] = src[s]
                filled = src[s][src[s].str.strip() != ""]
                fit = ""  # share of filled values that already look like the declared type: a low share means look again
                if len(filled) and c.get("type") in FIT:
                    fit = round(100 * filled.str.fullmatch(FIT[c["type"]]).mean(), 1)
                elif len(filled) and isinstance(c.get("allowed"), list) and c["allowed"]:
                    fit = round(100 * filled.isin([str(v) for v in c["allowed"]]).mean(), 1)
                row(s, n, "mapped", c, fit)
                if was_personal(m.get("source", target), s) and c.get("personal") is not True:   # the mark must survive the rename
                    note(target, n, f"source column '{s}' was confirmed personal at the profile, but the dictionary says this column is not",
                         "blocker", 'a person decides: "personal": true in the dictionary, or not_personal in config/data-profile.json')
                if s != n:
                    renames.append(dict(table=target, _row="", column=n, old=s, new=n, rule="rename"))
        for n in cols:
            if n not in [c.get("name") for c in spec.get("columns", [])]:
                note(target, n, "mapping names a target column the dictionary does not have", "blocker", "add it to the dictionary or remove it")
        for s in sorted({s for s in used if used.count(s) > 1}):
            note(target, s, "source column is mapped to more than one target", "major", "say which one it is")
        for s in [s for s in src.columns if s != "_row" and s not in used]:
            if s in keep and s not in new.columns:
                new[s] = src[s]
                row(s, s, "kept", why="carried through unchanged; not in the dictionary")
                if was_personal(m.get("source", target), s):
                    note(target, s, "kept column was confirmed personal at the profile and has no dictionary entry to say so", "major",
                         "add it to the dictionary as personal, or list it under personal in every later config")
            elif s in drop:
                row(s, "", "dropped", why=str(drop[s]))
            else:
                row(s, "", "undecided")
                note(target, s, "unexpected source column: nobody has decided about it", "blocker", "map it, keep it, or drop it with a reason")
        for s in [s for s in list(keep) + list(drop) if s not in src.columns]:
            note(target, s, "mapping names a source column that is not there", "minor", "remove it from keep or drop")
        made[target] = (new, len(src))

    blockers = sum(i["severity"] == "blocker" for i in issues)
    pd.DataFrame(cmap, columns=["table", "source_table", "source_column", "target_column", "action", "type", "personal", "fit_pct", "note"]
                 ).to_csv(rep / "column-map.csv", index=False)
    flat = [dict(table=t, column=c.get("name", ""), type=c.get("type", ""), unit=c.get("unit", ""),
                 allowed=c["allowed"] if isinstance(c.get("allowed"), str) else "|".join(map(str, c.get("allowed") or [])),
                 required=str(c.get("required", "")).lower(), personal=str(c.get("personal", "")).lower(), description=c.get("description", ""))
            for t, spec in dic.items() for c in spec.get("columns", [])]
    pd.DataFrame(flat, columns=["table", "column", "type", "unit", "allowed", "required", "personal", "description"]).to_csv(rep / "dictionary.csv", index=False)
    for i in issues:
        print(f"{i['severity']:8} {i['table']}.{i['column']}: {i['issue']}")
    written = 0
    if not a.check:
        write_log(Path(a.logs) / "issues.csv", ISSUES, issues, list(cfg.get("tables", {})) + list(dic))
        if not blockers:
            for target, (new, n_in) in made.items():
                new.to_csv(out / f"{target}.csv", index=False)
                back = pd.read_csv(out / f"{target}.csv", dtype=str, keep_default_na=False)
                if len(back) != n_in or list(back["_row"]) != list(new["_row"]):
                    stop(f"{target}: the table read back does not have the rows that went in")
                written += 1
            write_log(Path(a.logs) / "changes.csv", CHANGES, renames, list(made))
    unused = sorted(set(source) - {m.get("source", t) for t, m in cfg.get("tables", {}).items()})
    count = lambda action: sum(r["action"] == action for r in cmap)
    print(f"mode: {'check (reports only)' if a.check else 'apply'}; tables mapped: {len(made)}; tables written: {written}; source tables not used: {len(unused)}")
    print(f"columns: mapped {count('mapped')} (renamed {len(renames)}), kept {count('kept')}, dropped {count('dropped')}, "
          f"absent {count('absent')}, undecided {count('undecided')}")
    print("personal columns of the profile: " + (f"{len(personal)} confirmed, compared with the dictionary through the mapping" if agreed
                                                  else f"not compared ({'no confirmed list' if profile.is_file() else 'no file'} at {profile})"))
    print(f"issues: blocker {blockers}, major {sum(i['severity'] == 'major' for i in issues)}, minor {sum(i['severity'] == 'minor' for i in issues)}")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        stop(f"a config or table is not in the expected form ({type(e).__name__}: {e})")
