#!/usr/bin/env python3
"""Tests a declared data model against the tables: keys, links between tables, and the cardinality really found.

  python scripts/check_model.py --in data/work/schema-map --out outputs/data-model \
      --config config/data-model.json [--check] [--logs logs]

Read-only: it never writes a table. It writes model-check.csv (one line per test, with counts) and model.md
(the model in words, with a Mermaid diagram); a full run also lists the failing rows in logs/issues.csv by
their row key. --check writes the two reports only. Exit 0 done, 1 blockers found, 2 could not run.
"""
import argparse, json, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("STOP: this script needs pandas. Ask before installing it (python -m pip install pandas).")
    sys.exit(2)

SKILL = "data-model"
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
CHECKS = ["test", "table", "columns", "intended", "found", "rows", "failed", "result", "note"]


def stop(msg):
    print(f"STOP: {msg}")
    sys.exit(2)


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
        r["status"] = "accepted" if was.get("status") == "accepted" else "open"
        new.append(r)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.concat([old[~mine], pd.DataFrame(new, columns=fields)]).to_csv(path, index=False)


def key_of(df, cols, loose=False):
    """One text key per row from one or more columns; blank where any part is blank. loose ignores case and spacing."""
    parts = [(df[c + "__clean"] if c + "__clean" in df.columns else df[c]).str.strip() for c in cols]   # the cleaned version where a later stage made one
    if loose:
        parts = [p.str.casefold().str.replace(r"\s+", " ", regex=True) for p in parts]
    key = parts[0] if len(parts) == 1 else parts[0].str.cat(parts[1:], sep="\x1f")
    return key.where(~pd.concat([p == "" for p in parts], axis=1).any(axis=1), "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of CSV tables, or one CSV")
    ap.add_argument("--out", required=True, help="folder for model-check.csv and model.md")
    ap.add_argument("--config", default="config/data-model.json")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true", help="reports only: no log")
    a = ap.parse_args()
    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        stop(f"cannot read the model at {a.config}: {e}")
    data, out = read_tables(a.src), safe_out(a.out)
    checks, issues = [], []

    def test(name, table, cols, intended, found, rows, failed, severity, note="", bad=None, issue="", suggestion=""):
        """One line in model-check.csv; when it fails, one issue per failing row (or one for the table)."""
        ok = failed == 0
        checks.append(dict(test=name, table=table, columns="+".join(cols), intended=intended, found=found, rows=rows, failed=failed,
                           result="pass" if ok else severity, note=note))
        for r in ([] if ok else [""] if bad is None else bad):
            issues.append(dict(table=table, _row=r, column="+".join(cols), issue=issue or f"{name}: {found}", severity=severity, suggestion=suggestion))

    def have(table, cols, what):
        df = data.get(table)
        missing = [c for c in cols if df is None or (c not in df.columns and c + "__clean" not in df.columns)]
        if df is None or missing or not cols:
            test(what, table, cols, "present", "table not found" if df is None else "column not found: " + ", ".join(missing) if missing else "no columns named",
                 0, 1, "blocker", suggestion="fix the model, or map the column with schema-map")
            return None
        return df

    for t, spec in cfg.get("tables", {}).items():
        grain = str(spec.get("grain", "")).strip()
        test("grain stated", t, [], "one sentence", "stated" if grain else "missing", 0, 0 if grain else 1, "blocker", grain,
             suggestion="say what one row is, in one sentence")
        for label, cols in [("key", spec.get("key", []))] + [("also", u) for u in spec.get("unique", [])]:
            df = have(t, cols, f"{label} columns")
            if df is None:
                continue
            key = key_of(df, cols)
            blank, filled = key == "", key[key != ""]
            repeated = filled[filled.duplicated(keep=False)]
            if label == "key":
                test("key not blank", t, cols, "0 blank", f"{int(blank.sum())} blank", len(df), int(blank.sum()), "blocker",
                     bad=list(df["_row"][blank]), issue="key is blank", suggestion="a row without a key cannot be linked or counted once")
            test(f"{label} unique", t, cols, "1 row per value", f"{filled.nunique()} values in {len(filled)} rows", len(filled), len(repeated),
                 "blocker" if label == "key" else "major", f"{repeated.nunique()} values repeated, on {len(repeated)} rows" if len(repeated) else "",
                 issue=f"{label} is not unique: {repeated.nunique()} values are on {len(repeated)} rows",   # one line: find-duplicates lists the rows
                 suggestion="run find-duplicates, which lists the rows; or the stated grain is wrong")
    for t in sorted(set(data) - set(cfg.get("tables", {}))):
        test("table in model", t, [], "described", "not in the model", len(data[t]), 1, "minor", suggestion="add it to the model or leave it out of --in")

    links = []
    for rel in cfg.get("relationships", []):
        ct, cc, pt, pc, want = rel.get("child", ""), rel.get("child_columns", []), rel.get("parent", ""), rel.get("parent_columns", []), rel.get("cardinality", "many-to-one")
        child, parent = have(ct, cc, "link columns"), have(pt, pc, "link columns")
        if child is None or parent is None or len(cc) != len(pc):
            if child is not None and parent is not None:
                test("link columns", ct, cc, f"{len(pc)} columns", f"{len(cc)} columns", 0, 1, "blocker", "child and parent name different numbers of columns")
            continue
        ck, pk = key_of(child, cc), key_of(parent, pc)
        pfilled = pk[pk != ""]
        pdup = pfilled[pfilled.duplicated(keep=False)]
        test("parent key unique", pt, pc, "1 row per value", f"{pfilled.nunique()} values in {len(pfilled)} rows", len(pfilled), len(pdup), "blocker",
             f"{pdup.nunique()} values repeated, on {len(pdup)} rows: a repeated parent multiplies child rows in a join" if len(pdup) else "",
             issue=f"value that {ct} links to is not unique: {pdup.nunique()} values are on {len(pdup)} rows",   # one line, as for a key
             suggestion="run find-duplicates --check with these columns as the key, which lists the rows; or the parent's grain is wrong")
        blank, orphan = ck == "", (ck != "") & ~ck.isin(set(pfilled))
        loose = orphan & key_of(child, cc, loose=True).isin(set(key_of(parent, pc, loose=True)))
        found = f"{int(orphan.sum())} rows, {ck[orphan].nunique()} values without a parent"
        note = f"{int(loose.sum())} of the rows match when case and spacing are ignored" if orphan.any() else ""
        test("no orphans", ct, cc, f"every value in {pt}", found, int((~blank).sum()), int((orphan & ~loose).sum()), "major", note, bad=list(child["_row"][orphan & ~loose]),
             issue=f"no matching row in {pt}", suggestion=f"check the spelling (clean-values, clean-locations) or add the missing row to {pt}")
        test("no orphans but for case or spacing", ct, cc, f"every value in {pt}", f"{int(loose.sum())} rows", int((~blank).sum()), int(loose.sum()), "major",
             bad=list(child["_row"][loose]), issue=f"matches a row in {pt} only when case and spacing are ignored", suggestion="tidy with clean-values, then test again")
        if not rel.get("optional", False):
            test("link not blank", ct, cc, "0 blank", f"{int(blank.sum())} blank", len(child), int(blank.sum()), "major", bad=list(child["_row"][blank]),
                 issue="link is blank", suggestion="fill at source, or mark the link optional in the model")
        many = ck[~blank & ~orphan].value_counts()
        found = f"{'many' if len(many) and many.max() > 1 else 'one'}-to-{'many' if len(pdup) else 'one'}"
        fits = not len(pdup) and (want == "many-to-one" or found == "one-to-one")
        joined = len(child.assign(_k=ck).merge(parent.assign(_k=pk)[pk != ""][["_k"]], on="_k", how="left"))
        test("cardinality", ct, cc, want, found, len(child), 0 if fits else 1, "blocker", f"join gives {joined} rows from {len(child)}",
             issue=f"link to {pt} is {found}, the model says {want}", suggestion="correct the model, or add a bridge table for a many-to-many link")
        unused = int((~pfilled.isin(set(ck))).sum())
        test("parents in use", pt, pc, "noted only", f"{unused} of {len(pfilled)} never referred to", len(pfilled), 0, "minor")
        links.append((rel, found, int(orphan.sum())))

    pd.DataFrame(checks, columns=CHECKS).to_csv(out / "model-check.csv", index=False)
    md = ["# Data model", "", f"Shape: {cfg.get('shape', 'not stated')}. Confirmed by a person: {'yes' if cfg.get('confirmed') is True else 'no'}.", "",
          "## Tables", "", "| Table | Role | One row is | Key | Rows |", "|---|---|---|---|---|"]
    md += [f"| {t} | {s.get('role', '')} | {s.get('grain', '')} | {' + '.join(s.get('key', []))} | {len(data[t]) if t in data else 'not found'} |" for t, s in cfg.get("tables", {}).items()]
    md += ["", "## Links", "", "| Child | Parent | Intended | Found | Rows without a parent |", "|---|---|---|---|---|"]
    md += [f"| {r['child']}.{'+'.join(r['child_columns'])} | {r['parent']}.{'+'.join(r['parent_columns'])} | {r.get('cardinality', 'many-to-one')} | {f} | {o} |" for r, f, o in links]
    md += ["", "## Diagram", "", "```mermaid", "erDiagram"]
    for r, f, o in links:
        ends = "||--||" if r.get("cardinality") == "one-to-one" else "|o--o{" if r.get("optional") else "||--o{"
        md.append(f'    {r["parent"]} {ends} {r["child"]} : "{"+".join(r["child_columns"])}"')
    for t, s in cfg.get("tables", {}).items():
        fks = {c for r, _, _ in links if r["child"] == t for c in r["child_columns"]}
        md += [f"    {t} {{"] + [f"        text {c} {'PK' if c in s.get('key', []) else 'FK'}" for c in list(s.get("key", [])) + sorted(fks - set(s.get("key", [])))] + ["    }"]
    (out / "model.md").write_text("\n".join(md + ["```", ""]), encoding="utf-8")
    if not a.check:
        write_log(Path(a.logs) / "issues.csv", ISSUES, issues, list(set(data) | set(cfg.get("tables", {}))))
    for c in checks:
        if c["result"] != "pass":
            print(f"{c['result']:8} {c['table']} [{c['columns']}] {c['test']}: {c['found']}" + (f" ({c['note']})" if c["note"] else ""))
    n = lambda r: sum(c["result"] == r for c in checks)
    print(f"mode: {'check (reports only)' if a.check else 'full'}; tables {len(cfg.get('tables', {}))}; links {len(cfg.get('relationships', []))}; tests {len(checks)}")
    print(f"tests: pass {n('pass')}, blocker {n('blocker')}, major {n('major')}, minor {n('minor')}; rows listed in issues: {len(issues)}")
    sys.exit(1 if n("blocker") else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        stop(f"a config or table is not in the expected form ({type(e).__name__}: {e})")
