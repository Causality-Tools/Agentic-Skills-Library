#!/usr/bin/env python3
"""Checks tables against the data dictionary and the agreed rules, and gives a ready or not-ready verdict.

  python scripts/validate.py --in data/work/find-duplicates --out outputs/data-validate \
      --config config/data-validate.json [--check] [--logs logs]

Read-only: it never writes a table, and it proves the inputs are unchanged by their SHA-256.
Every column gets every check that applies to its type, or a recorded reason, or it is reported as a gap:
  all columns: present, required, placeholder     integer, number, date, datetime, boolean: type
  category: allowed     integer, number, date, datetime: range     id: pattern     each table: unique
Rules in the config supply range, pattern and unique, and add order, when_then, in_table and rows.
A column with a <col>__clean version is checked on that version. A date that protect-personal-data made coarser is
declared under "coarsened" in the config and is then checked as a month or a year, with its limits and its order
compared period with period. checks.csv lists every check, passing
ones included; logs/issues.csv gets the failing rows only. --check writes the reports but no log.
Exit 0 ready, 1 not ready, 2 could not run.
"""
import argparse, hashlib, json, re, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("STOP: this script needs pandas. Ask before installing it (python -m pip install pandas).")
    sys.exit(2)

SKILL = "data-validate"
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
CHECKS = ["table", "column", "check", "rule", "expected", "rows_checked", "rows_failed", "result", "severity", "note"]
MISSING = ["", "n/a", "na", "null", "none", "unknown", "-", "?"]
SEVERITY = {"present": "blocker", "unique": "blocker", "rows": "blocker", "required": "major", "type": "major", "allowed": "major",
            "range": "major", "order": "major", "when_then": "major", "in_table": "major", "documented": "major",
            "pattern": "minor", "placeholder": "minor"}
SHAPE = {"integer": r"[+-]?\d+", "number": r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", "boolean": r"(?i)true|false",
         "date": r"\d{4}-\d{2}-\d{2}", "datetime": r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?"}
PERIOD = {"month": (r"\d{4}-\d{2}", "%Y-%m", "M", "YYYY-MM"), "year": (r"\d{4}", "%Y", "Y", "YYYY")}   # a date made coarser, as declared
NEEDS_RULE = {"range": ["integer", "number", "date", "datetime"], "pattern": ["id"]}
FIX = {"type": "clean-values or clean-dates", "allowed": "clean-values", "placeholder": "clean-values",
       "unique": "find-duplicates: its --check with these columns as the key lists the rows (outputs/find-duplicates/review.csv)", "in_table": "clean-values or data-model", "order": "clean-dates"}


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


def merge_log(path, rows, tables, write):
    """This skill's findings for these tables, with the date and an accepted status carried over from the last run."""
    keys = ["skill", "table", "_row", "column", "issue"]
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).is_file() else pd.DataFrame(columns=ISSUES)
    mine = (old["skill"] == SKILL) & old["table"].isin(tables)
    seen = {tuple(r[k] for k in keys): r for r in old[mine].to_dict("records")}
    now, new = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), []
    for r in rows:
        r = {**{f: "" for f in ISSUES}, **r, "skill": SKILL}
        was = seen.get(tuple(str(r[k]) for k in keys), {})
        new.append({**r, "when": was.get("when", now), "status": "accepted" if was.get("status") == "accepted" else "open"})
    if write:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        pd.concat([old[~mine], pd.DataFrame(new, columns=ISSUES)]).to_csv(path, index=False)
    return new


def parsed(s, typ, grain=None):
    """Values as numbers or dates for comparing; missing where the text is not a real one. A date made coarser
    (grain month or year) is read as the first day of its period."""
    if grain:
        return pd.to_datetime(s.where(s.str.fullmatch(PERIOD[grain][0])), errors="coerce", format=PERIOD[grain][1])
    if typ not in ("date", "datetime"):
        return pd.to_numeric(s.where(s.str.fullmatch(SHAPE["number"])), errors="coerce")
    return pd.to_datetime(s.where(s.str.fullmatch(SHAPE[typ])), errors="coerce", format="ISO8601", utc=typ == "datetime")


class Run:
    def __init__(self, cfg, dic, data):
        self.cfg, self.dic, self.data, self.checks, self.issues = cfg, dic, data, [], []
        self.missing = [str(m).strip().casefold() for m in cfg.get("missing", MISSING)]
        self.sev = {**SEVERITY, **cfg.get("severity", {})}
        self.rules, self.skips, self.limit = cfg.get("rules", []), cfg.get("skip", []), int(cfg.get("list_limit", 1000))
        self.coarse = {(c["table"], c["column"]): c for c in cfg.get("coarsened", [])}   # a dictionary date that now stands as a month or a year
        for c in self.coarse.values():
            if c.get("to") not in PERIOD or not c.get("as"):
                stop(f'coarsened {c.get("table")}.{c.get("column")}: give "as" (the column that holds it now) and "to": "month" or "year"')

    def best(self, t, c):
        """The cleaned version of a column where there is one, trimmed."""
        df = self.data[t]
        if (t, c) in self.coarse:
            return df[self.coarse[t, c]["as"]].str.strip()
        return (df[c + "__clean"] if c + "__clean" in df.columns else df[c]).str.strip()

    def has(self, t, c):
        """A column is there under its own name, as its cleaned version (a later stage may drop the raw one),
        or as the coarser column the config declares for it."""
        if (t, c) in self.coarse:
            return self.coarse[t, c]["as"] in self.data[t].columns
        return c in self.data[t].columns or c + "__clean" in self.data[t].columns

    def grain(self, t, c):
        """month or year for a date the config declares as made coarser; otherwise nothing."""
        return self.coarse[t, c]["to"] if (t, c) in self.coarse else None

    def reason(self, t, column, check):
        """The recorded reason for leaving this check out, or nothing."""
        return next((s.get("reason", "") for s in self.skips if s.get("table") == t and s.get("column", "*") in (column, "*")
                     and s.get("check", "*") in (check, "*")), "")

    def blank(self, s):
        return s.str.casefold().isin(self.missing)

    def key(self, t, cols):
        """One text key per row, and which rows have every part filled."""
        parts = [self.best(t, c) for c in cols]
        return parts[0].str.cat(parts[1:], sep="\x1f"), ~pd.concat([self.blank(p) for p in parts], axis=1).any(axis=1)

    def type_of(self, t, c):
        return next((x.get("type", "text") for x in self.dic.get(t, {}).get("columns", []) if x.get("name") == c), "text")

    def record(self, t, column, check, expected, checked, bad, rule=None, note="", issue="", one_line=False):
        """One line in checks.csv. bad is the failing _row values, or 0 or 1 for a check of the table as a whole.
        one_line: the finding is one line of the log, with its counts; another skill owns the list of rows."""
        rows = [""] * bad if isinstance(bad, int) else list(bad)
        severity = (rule or {}).get("severity") or self.sev.get(check, "major")
        self.checks.append(dict(table=t, column=column, check=check, rule=(rule or {}).get("id", ""), expected=expected, rows_checked=checked,
                                rows_failed=len(rows), result="fail" if rows else "pass", severity=severity if rows else "", note=note))
        text = issue or f"{check}: expected {expected}"
        if one_line:
            self.issues += [dict(table=t, _row="", column=column, issue=text, severity=severity, suggestion=FIX.get(check, ""))] if rows else []
            return
        self.issues += [dict(table=t, _row=r, column=column, issue=text, severity=severity, suggestion=FIX.get(check, "")) for r in rows[:self.limit]]
        if len(rows) > self.limit:
            self.issues.append(dict(table=t, _row="", column=column, issue=f"{text}: {len(rows) - self.limit} more rows not listed", severity=severity))

    def unrun(self, t, column, check):
        """A check that applies but has no rule: skipped with its recorded reason, or reported as a gap."""
        why = self.reason(t, column, check)
        self.checks.append(dict(table=t, column=column, check=check, rule="", expected="", rows_checked=0, rows_failed=0,
                                result="skipped" if why else "gap", severity="", note=why or "no rule and no recorded reason"))

    def column(self, t, c):
        """The checks every column gets from its dictionary entry, then its range and pattern rules."""
        df, n, typ = self.data[t], c["name"], c.get("type", "text")
        if not self.has(t, n) and self.reason(t, n, "present"):   # left out on purpose, for example dropped by protect-personal-data
            return self.unrun(t, n, "present")
        if not self.has(t, n):
            return self.record(t, n, "present", "column present", 0, 1, {"severity": self.sev["present"] if c.get("required") else "major"},
                               issue="column in the dictionary was not found")
        s, rows, grain = self.best(t, n), df["_row"], self.grain(t, n)
        empty = self.blank(s)
        v = s[~empty]
        self.record(t, n, "present", "column present", len(df), 0, note=f"checked on {self.coarse[t, n]['as']}, to the {grain}" if grain
                    else "checked on " + (n + "__clean" if n + "__clean" in df.columns else n))
        self.record(t, n, "required", "no blank" if c.get("required") else "optional", len(df), rows[empty] if c.get("required") else [],
                    note=f"{int(empty.sum())} blank or placeholder ({100 * empty.mean():.1f}%)" if len(df) else "", issue="required value is blank")
        self.record(t, n, "placeholder", "no placeholder text", len(df), rows[empty & (s != "")], issue="placeholder text stands for a missing value")
        if grain:
            ok = parsed(v, typ, grain).notna()
            self.record(t, n, "type", f"{typ}, as a {grain}", len(v), rows[ok[~ok].index], issue=f"not a valid {grain} ({PERIOD[grain][3]})")
        elif typ in SHAPE:
            ok = v.str.fullmatch(SHAPE[typ]) & (parsed(v, typ).notna() if typ != "boolean" else True)
            self.record(t, n, "type", typ, len(v), rows[ok[~ok].index], issue=f"not a valid {typ}" + (" (YYYY-MM-DD)" if typ == "date" else ""))
        if typ == "category":
            allowed = c.get("allowed")
            ref = allowed.split(".") if isinstance(allowed, str) else []
            if len(ref) == 2 and ref[0] in self.data and self.has(*ref):
                self.record(t, n, "allowed", f"a value of {allowed}", len(v), rows[v[~v.isin(set(self.best(*ref)))].index], issue=f"not a value of {allowed}")
            elif isinstance(allowed, list) and allowed:
                self.record(t, n, "allowed", f"one of {len(allowed)} values", len(v), rows[v[~v.isin([str(x) for x in allowed])].index], issue="not an allowed value")
            else:
                self.unrun(t, n, "allowed")
        mine = [r for r in self.rules if r.get("table") == t and r.get("column") == n]
        for r in [r for r in mine if r.get("check") == "range"]:
            lo, hi = [self.cfg.get("as_of") if r.get(k) == "as_of" else r.get(k) for k in ("min", "max")]
            x = parsed(v, typ, grain)
            cast = (lambda b: pd.Timestamp(b, tz="UTC" if typ == "datetime" else None)) if typ in ("date", "datetime") else float
            if grain:                                           # compare period with period: the limits are made coarser too
                cast = lambda b: pd.Timestamp(str(b)).to_period(PERIOD[grain][2]).to_timestamp()
            try:
                bad = x.notna() & ((x < cast(lo) if lo is not None else False) | (x > cast(hi) if hi is not None else False))
            except (ValueError, TypeError):
                stop(f"rule {r.get('id', '')}: min or max is not a valid {typ} (is as_of set in the config?)")
            want = f"{lo} to {hi}" if None not in (lo, hi) else f"at least {lo}" if hi is None else f"at most {hi}"
            note = "; ".join(([f"checked to the {grain}"] if grain else []) + ([f"{int(x.isna().sum())} not checked: not a valid {grain or typ}"] if x.isna().any() else []))
            self.record(t, n, "range", want, int(x.notna().sum()), rows[bad[bad].index], r, note, f"outside the agreed range ({want})")
        for r in [r for r in mine if r.get("check") == "pattern" and "regex" in r]:
            self.record(t, n, "pattern", r["regex"], len(v), rows[v[~v.str.fullmatch(r["regex"])].index], r, issue="does not match the agreed pattern")
        for check, types in NEEDS_RULE.items():
            if typ in types and not any(r.get("check") == check for r in mine):
                self.unrun(t, n, check)

    def test(self, t, c):
        """A when_then condition: {"column": c, "in": [...]}, or "not_in": [...], or "blank": true or false."""
        s = self.best(t, c["column"])
        return s.isin(c["in"]) if "in" in c else ~s.isin(c["not_in"]) & ~self.blank(s) if "not_in" in c else self.blank(s) == bool(c.get("blank"))

    def rule(self, r):
        """Rules over several columns or tables: unique, order, when_then, in_table, rows."""
        t, check, rid = r.get("table"), r.get("check"), r.get("id", "")
        if t not in self.data:
            return self.record(t, "*", "present", "table present", 0, 1, {"id": rid}, issue=f"rule {rid} names a table that was not found")
        if check in ("range", "pattern"):  # run with the column's other checks; here only prove the column is described
            if r.get("column") not in [c.get("name") for c in self.dic.get(t, {}).get("columns", [])] or (check == "pattern" and "regex" not in r):
                self.record(t, str(r.get("column", "*")), check, "a dictionary column" + (" and a regex" if check == "pattern" else ""), 0, 1,
                            {"id": rid, "severity": "blocker"}, issue=f"rule {rid} was not run: it needs a \"column\" the dictionary has" + (" and a \"regex\"" if check == "pattern" else ""))
            return
        df = self.data[t]
        rows = df["_row"]
        need = r.get("columns", []) + [r[k] for k in ("earlier", "later") if k in r] + [r[k]["column"] for k in ("when", "then") if k in r]
        if [c for c in need if not self.has(t, c)]:
            return self.record(t, " ".join(need), check, "columns present", 0, 1, {"id": rid, "severity": "blocker"}, issue=f"rule {rid} names a column that was not found")
        if check == "unique":
            key, full = self.key(t, need)
            again = full & key.duplicated(keep=False)        # one line with the counts: find-duplicates owns the list of rows
            self.record(t, "+".join(need), check, "1 row per value", int(full.sum()), rows[again], r, one_line=True,
                        note=f"{key[again].nunique()} values repeated, on {int(again.sum())} rows" if again.any() else "",
                        issue=f"key is not unique: {key[again].nunique()} values are on {int(again.sum())} rows")
        elif check == "order":
            typ = self.type_of(t, r["earlier"])
            grains = [self.grain(t, r[k]) for k in ("earlier", "later")]
            x, y = (parsed(self.best(t, r[k]), typ, g) for k, g in zip(("earlier", "later"), grains))
            coarse = "year" if "year" in grains else "month" if "month" in grains else None
            if coarse:                                          # both sides to the coarser period; inside one period the order cannot be seen
                x, y = (d.dt.tz_localize(None).dt.to_period(PERIOD[coarse][2]).dt.to_timestamp() for d in (x, y))
            both, bad = x.notna() & y.notna(), (x >= y) if r.get("strict") and not coarse else (x > y)
            self.record(t, f"{r['earlier']} {r['later']}", check, f"{r['earlier']} {'before' if r.get('strict') else 'not after'} {r['later']}", int(both.sum()),
                        rows[both & bad], r, f"{int((~both).sum())} not checked: a value is blank or not valid"
                        + (f"; checked to the {coarse}: an order inside one {coarse} is not seen" if coarse else ""), f"{r['earlier']} is after {r['later']}")
        elif check == "when_then":
            when, then = self.test(t, r["when"]), self.test(t, r["then"])
            self.record(t, f"{r['when']['column']} {r['then']['column']}", check, r.get("why", "the rule holds"), int(when.sum()), rows[when & ~then], r,
                        issue=f"rule {rid} does not hold" + (f": {r['why']}" if r.get("why") else ""))
        elif check == "in_table":
            ref, rc = r.get("ref"), r.get("ref_columns", need)
            if ref not in self.data or [c for c in rc if not self.has(ref, c)]:
                return self.record(t, "+".join(need), check, f"a row of {ref}", 0, 1, {"id": rid, "severity": "blocker"}, issue=f"rule {rid}: the table or column referred to was not found")
            key, full = self.key(t, need)
            self.record(t, "+".join(need), check, f"a row of {ref}", int(full.sum()), rows[full & ~key.isin(set(self.key(ref, rc)[0]))], r, issue=f"no matching row in {ref}")
        elif check == "rows":
            lo, hi = r.get("min", 0), r.get("max")
            outside = len(df) < lo or (hi is not None and len(df) > hi)
            self.record(t, "*", check, f"{lo} to {hi if hi is not None else 'any'} rows", len(df), int(outside), r, f"{len(df)} rows", "row count is outside the agreed range")
        else:
            self.record(t, "*", str(check), "a known check", 0, 1, {"id": rid, "severity": "blocker"}, issue=f"rule {rid} has an unknown check")

    def all(self):
        for t in sorted(set(self.dic) | set(self.data)):
            if t not in self.dic:
                self.unrun(t, "*", "present")  # a table nobody described: a gap unless a reason is recorded
            elif t not in self.data:
                self.record(t, "*", "present", "table present", 0, 1, issue="table in the dictionary was not found")
            else:
                cols = self.dic[t].get("columns", [])
                known = [x["name"] for x in cols] + [v["as"] for (table, _), v in self.coarse.items() if table == t]
                extra = [c for c in self.data[t].columns if not c.startswith("_") and "__" not in c and c not in known
                         and not self.reason(t, c, "documented")]
                self.record(t, "*", "documented", "every column in the dictionary", len(self.data[t].columns), int(bool(extra)), note=" ".join(extra),
                            issue="columns not in the dictionary: " + " ".join(extra))
                for c in cols:
                    self.column(t, c)
                if not any(r.get("table") == t and r.get("check") == "unique" for r in self.rules):
                    self.unrun(t, "*", "unique")
        for r in self.rules:
            self.rule(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of CSV tables, or one CSV")
    ap.add_argument("--out", required=True, help="folder for checks.csv and validation.json")
    ap.add_argument("--config", default="config/data-validate.json")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true", help="reports only: no log")
    a = ap.parse_args()
    cfg = load_json(a.config, "rules")
    dic = load_json(cfg.get("dictionary", "config/dictionary.json"), "dictionary").get("tables", {})
    files = sorted(Path(a.src).glob("*.csv")) if Path(a.src).is_dir() else [Path(a.src)]
    if not files or not all(f.is_file() for f in files):
        stop(f"no CSV found at {a.src}")
    out = Path(a.out).resolve()
    if any(x == "data" and y == "raw" for x, y in zip(out.parts, out.parts[1:])):
        stop("refusing to write inside data/raw/")
    sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    before, data = {f.stem: sha(f) for f in files}, {}
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8")  # as text: nothing is converted on the way in
        data[f.stem] = df if "_row" in df.columns else df.assign(_row=[f"{f.stem}:{i}" for i in range(2, len(df) + 2)])
    run = Run(cfg, dic, data)
    run.all()
    done = merge_log(Path(a.logs) / "issues.csv", run.issues, list(set(data) | set(dic)), write=not a.check)
    count = lambda rows, k, v: sum(r[k] == v for r in rows)
    live = [i for i in done if i["status"] != "accepted"]
    gaps, block_on = count(run.checks, "result", "gap"), cfg.get("not_ready_on", ["blocker"])
    unchanged = all(sha(f) == before[f.stem] for f in files)
    reasons = ([] if confirmed(cfg) else ["the rules are not confirmed by a person"]) \
        + ([f"{gaps} checks have no rule and no recorded reason"] if gaps else []) \
        + [f"{count(live, 'severity', s)} open {s} findings" for s in block_on if count(live, "severity", s)] \
        + ([] if unchanged else ["an input file changed during the run"])
    result = {"verdict": "not ready" if reasons else "ready", "reasons": reasons,
              "decided_by": "ready when the rules are confirmed, every check ran or has a recorded reason, and no open finding is one of: " + ", ".join(block_on),
              "rules_confirmed": confirmed(cfg), "as_of": cfg.get("as_of"),
              "checks": {k: count(run.checks, "result", k) for k in ("pass", "fail", "skipped", "gap")},
              "findings_open": {s: count(live, "severity", s) for s in ("blocker", "major", "minor")}, "findings_accepted": len(done) - len(live),
              "rows_with_open_findings": {t: {"rows": len(d), "with_findings": len({i["_row"] for i in live if i["table"] == t and i["_row"]})} for t, d in data.items()},
              "inputs": [{"table": f.stem, "rows": len(data[f.stem]), "sha256": before[f.stem]} for f in files], "inputs_unchanged": unchanged}
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(run.checks, columns=CHECKS).to_csv(out / "checks.csv", index=False)
    (out / "validation.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for c in run.checks:
        if c["result"] in ("fail", "gap"):
            print(f"{c['severity'] or 'gap':8} {c['table']}.{c['column']} {c['check']}: {c['rows_failed']} of {c['rows_checked']} rows" + (f" ({c['note']})" if c["note"] else ""))
    print(f"mode: {'check (no log written)' if a.check else 'full'}; inputs unchanged: {'yes' if unchanged else 'NO'}")
    print(f"checks: pass {result['checks']['pass']}, fail {result['checks']['fail']}, skipped with a reason {result['checks']['skipped']}, gap {gaps}")
    print("open findings: " + ", ".join(f"{k} {v}" for k, v in result["findings_open"].items()) + f"; accepted by a person: {result['findings_accepted']}")
    print(f"verdict: {result['verdict']}" + (" (" + "; ".join(reasons) + ")" if reasons else ""))
    sys.exit(1 if reasons else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        stop(f"a config or table is not in the expected form ({type(e).__name__}: {e})")
