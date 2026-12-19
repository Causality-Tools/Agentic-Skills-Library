#!/usr/bin/env python3
"""Tidies non-date values by confirmed rules, writing <col>__clean beside each untouched original.

  python scripts/clean_values.py --in data/work/schema-map --out data/work/clean-values \
      --config config/clean-values.json [--check] [--reports outputs/clean-values] [--logs logs]

Per column kind: text (placeholders, whitespace, optional case), category (confirmed map, or an allowed value
that differs only by case or spacing), number and integer (confirmed units and symbols, decimal comma, thousands
separators), id (spacing, a trailing .0, optional case). A value with no single clear answer is left as it is
and listed. Tables the config does not name are copied through unchanged. A blank is filled only from agreeing rows of the same entity, and marked in <col>__filled.
--check writes value-summary.csv only: no table, no log. A real run needs "confirmed": true, and writes no
table if a stop limit is passed. Exit 0 done, 1 a stop limit was passed (see the lines printed), 2 could not run.
"""
import argparse, difflib, json, re, shutil, sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("STOP: this script needs pandas. Ask before installing it (python -m pip install pandas).")
    sys.exit(2)

SKILL = "clean-values"
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
SUMMARY = ["table", "column", "status", "rule", "old", "new", "rows", "suggestion"]
MISSING = ["", "n/a", "na", "null", "none", "unknown", "-", "?"]
STOPS = {"unresolved_pct": 5, "to_blank_pct": 20, "filled_pct": 5}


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


def pass_through(src, out, named):
    """Tables the config does not name are copied unchanged, so the next step finds every table in one folder."""
    others = [f for f in (sorted(Path(src).glob("*.csv")) if Path(src).is_dir() else []) if f.stem not in named]
    for f in others:
        shutil.copyfile(f, out / f.name)
    return len(others)


def number(s, spec):
    """Returns (text, rules, problem). Only shapes with one reading are converted; the rest come back as a problem."""
    units = {str(k).casefold(): Decimal(str(v)) for k, v in spec.get("units", {}).items()}
    m = re.fullmatch(r"([^\d+\-.,]*?)\s*([+-]?[\d.,]*\d)\s*([^\d.,]*)", s)
    if not m:
        return s, [], "not readable as a number"
    pre, body, post = m.group(1).strip().casefold(), m.group(2), m.group(3).strip().casefold()
    if (pre and pre not in units) or (post and post not in units) or (pre and post and units[pre] != units[post]):
        return s, [], "unit or symbol is not in the confirmed list"
    factor, rules = units.get(pre or post, Decimal(1)), (["unit-removed"] if pre or post else [])
    dec, commas, dots = spec.get("decimal", "auto"), body.count(","), body.count(".")
    grouped = lambda sep: re.fullmatch(rf"[+-]?\d{{1,3}}({re.escape(sep)}\d{{3}})+", body) is not None
    if commas and dots:  # the mark that comes last is the decimal mark
        last = "," if body.rfind(",") > body.rfind(".") else "."
        body, rules = body.replace("." if last == "," else ",", "").replace(",", "."), rules + ["thousands-separator"]
    elif commas:
        if grouped(",") and (commas > 1 or dec == "."):
            body, rules = body.replace(",", ""), rules + ["thousands-separator"]
        elif commas == 1 and dec == "auto" and grouped(","):
            return s, [], "the comma could be a thousands separator or a decimal comma: say which in the config"
        elif commas == 1 and dec in ("auto", ","):
            body, rules = body.replace(",", "."), rules + ["decimal-comma"]
        else:
            return s, [], "not readable as a number"
    elif dots and (dec == "," or dots > 1):
        if not grouped("."):
            return s, [], "not readable as a number"
        body, rules = body.replace(".", ""), rules + ["thousands-separator"]
    try:
        d = Decimal(body) * factor
    except InvalidOperation:
        return s, [], "not readable as a number"
    if factor != 1:
        rules[0] = "unit-converted"
    if spec.get("kind") == "integer" and d != d.to_integral_value():
        return s, [], "not a whole number"
    text = str(int(d)) if spec.get("kind") == "integer" else format(d.normalize() if factor != 1 else d, "f")
    return text, rules + (["number-format"] if not rules and text != s else []), ""


def clean(v, spec, missing):
    """One value in, (clean value, rule, problem, suggestion) out. A problem means the value was left as tidied."""
    s = re.sub(r"[ \t\u00a0]+", " ", v.strip())
    if s.casefold() in missing:
        return "", "placeholder" if v != "" else "", "", ""
    rules, problem, hint, kind = ["whitespace"] if s != v else [], "", "", spec.get("kind", "text")
    if kind == "category":
        table = {str(k).casefold().rstrip("."): str(c) for k, c in spec.get("map", {}).items()}
        allowed = {str(c).casefold(): str(c) for c in spec.get("allowed", [])}
        key = s.casefold().rstrip(".")
        if key in table or key in allowed:
            new = table.get(key, allowed.get(key))
            rules, s = rules + ([("mapped" if key in table else "case")] if new != s else []), new
        elif allowed:
            near = difflib.get_close_matches(key, list(allowed) + list(table), n=1, cutoff=0.6)
            problem, hint = "not in the confirmed list", f'add it to the map as {table.get(near[0], allowed.get(near[0]))}?' if near else "add it to the map or to allowed"
    elif kind in ("number", "integer"):
        s, more, problem = number(s, spec)
        rules += more
    elif kind == "id":
        new = re.sub(r"^(\d+)\.0+$", r"\1", s.replace(" ", "") if spec.get("strip_spaces") else s)
        new = {"upper": new.upper(), "lower": new.lower()}.get(spec.get("case"), new)
        rules, s = rules + (["id-format"] if new != s else []), new
        if spec.get("pattern") and not re.fullmatch(spec["pattern"], s):
            problem, hint = "does not match the confirmed pattern", "correct at source; an identifier is never guessed"
    elif spec.get("case") in ("upper", "lower", "title"):
        new = getattr(s, spec["case"])()
        rules, s = rules + (["case"] if new != s else []), new
    return s, "+".join(rules), problem, hint


def shape(v, kind):
    """What value-summary.csv shows for a number, id or text: the pattern, so a person confirms rules, not a thousand values."""
    v = re.sub(r"\d", "9", v)
    return v if kind in ("number", "integer") else re.sub(r"[^\W\d_]", lambda m: "A" if m.group().isupper() else "a", v)


def fill(t, df, f, personal, limits, note):
    """Fills a blank only where the other rows of the same entity hold one agreeing value. Returns the change lines."""
    ver = lambda c: df[c + "__clean"] if c + "__clean" in df.columns else df[c].str.strip()
    parts = [ver(c).str.casefold() for c in f["same"]]
    ent = parts[0].str.cat(parts[1:], sep="\x1f").where(pd.concat([p != "" for p in parts], axis=1).all(axis=1))  # no entity without every part
    changes = []
    for c in f["columns"]:
        val = df[c + "__clean"].where(df[c + "__clean"] != "")
        g = val.str.casefold().groupby(ent)
        agree, n, first = g.transform("nunique"), g.transform("count"), val.groupby(ent).transform("first")
        blank = val.isna() & ent.notna()
        do, clash = blank & (agree == 1) & (n >= int(f.get("min_sources", 1))), blank & (agree > 1)
        df.loc[do, c + "__clean"] = first[do]
        df.insert(df.columns.get_loc(c + "__clean") + 1, c + "__filled", do.map({True: "true", False: "false"}))
        changes += [dict(table=t, _row=r, column=c, old="", new="[changed]" if c in personal else v, rule="fill-same-entity") for r, v in zip(df["_row"][do], first[do])]
        for r in df["_row"][clash]:
            note(t, r, c, "blank, and the other rows of the same entity disagree", "minor", "left blank: a person checks the source")
        if 100 * do.sum() > limits["filled_pct"] * len(df):
            note(t, "", c, f"{int(do.sum())} of {len(df)} rows would be filled (limit {limits['filled_pct']}%)", "blocker", "a person looks before this is used")
        print(f"{t}.{c}: filled {int(do.sum())} of {int(blank.sum())} blanks that have an entity; sources disagree on {int(clash.sum())}")
    return changes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of CSV tables, or one CSV")
    ap.add_argument("--out", required=True, help="folder for the tables with their __clean columns")
    ap.add_argument("--config", default="config/clean-values.json")
    ap.add_argument("--reports", default="outputs/clean-values")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true", help="value-summary.csv only: no table, no log")
    a = ap.parse_args()
    cfg = load_json(a.config, "config")
    if not a.check and not confirmed(cfg):
        stop('the config is not confirmed. Run with --check, show the result, and let a person set "confirmed": true and their name in confirmed_by.')
    data, out, rep = read_tables(a.src), safe_out(a.out, make=False), safe_out(a.reports)
    missing = {str(m).strip().casefold() for m in cfg.get("missing", MISSING)}
    limits = {**STOPS, **cfg.get("stop", {})}
    personal = set(cfg.get("personal", []))
    dic = Path(a.config).parent / "dictionary.json"
    if dic.is_file():
        personal |= {c["name"] for t in load_json(dic, "dictionary").get("tables", {}).values() for c in t.get("columns", []) if c.get("personal")}
    changes, issues, summary, made = [], [], {}, {}

    def note(table, row, column, issue, severity, suggestion):
        issues.append(dict(table=table, _row=row, column=column, issue=issue, severity=severity, suggestion=suggestion))

    print(f"mode: {'check (value-summary.csv only)' if a.check else 'apply'}")
    for t, spec in cfg.get("tables", {}).items():
        if t not in data:
            stop(f"table '{t}' is in the config but not in {a.src}")
        df, cols = data[t].copy(), dict(spec.get("columns", {}))
        for f in spec.get("fill", []):
            cols.update({c: {"kind": "text"} for c in f["columns"] if c not in cols})
        for c, cs in cols.items():
            if c not in df.columns or c + "__clean" in df.columns:
                stop(f"{t}.{c}: " + ("column not found" if c not in df.columns else "already has a __clean column: point --in at the stage before"))
            kind, own = cs.get("kind", "text"), {str(m).strip().casefold() for m in cs.get("missing", [])}
            done = {v: clean(v, cs, missing | own) for v in df[c].unique()}
            new = df[c].map(lambda v: done[v][0])
            df.insert(df.columns.get_loc(c) + 1, c + "__clean", new)
            for v, rows in df[c].value_counts().items():
                n, rule, problem, hint = done[v]
                show = (lambda x: "[changed]") if c in personal else (lambda x: x) if kind == "category" or rule == "placeholder" else (lambda x: shape(x, kind))
                for line in ([(t, c, "change", rule, show(v), show(n), "")] if n != v else []) + ([(t, c, "flag", problem, show(v), "", hint)] if problem else []):
                    summary[line] = summary.get(line, 0) + rows
            changed, flagged = new != df[c], df[c].map(lambda v: bool(done[v][2]))
            changes += [dict(table=t, _row=r, column=c, old="[changed]" if c in personal else o, new="[changed]" if c in personal else n, rule=done[o][1])
                        for r, o, n in zip(df["_row"][changed], df[c][changed], new[changed])]
            for r, o in zip(df["_row"][flagged], df[c][flagged]):  # the value itself is shown for categories only
                seen = "" if c in personal else f": '{o.strip() if kind == 'category' else shape(o.strip(), kind)}'"
                note(t, r, c, done[o][2] + seen, "major", done[o][3])
            filled = int((df[c].str.strip() != "").sum())
            to_blank = int(((new == "") & (df[c].str.strip() != "")).sum())
            for count, limit, what in [(int(flagged.sum()), "unresolved_pct", "have no clear answer"), (to_blank, "to_blank_pct", "would become blank")]:
                if filled and 100 * count > limits[limit] * filled:
                    note(t, "", c, f"{count} of {filled} filled values {what} (limit {limits[limit]}%)", "blocker", "a person looks before this is used")
            if kind == "id":  # two raw spellings that become one identifier may be one thing or two
                spellings = pd.DataFrame({"raw": df[c].str.strip(), "new": new})[new != ""].drop_duplicates().groupby("new")["raw"].nunique()
                if (spellings > 1).any():
                    note(t, "", c, f"{int((spellings > 1).sum())} cleaned identifiers each stand for 2 or more raw spellings", "minor",
                         "confirm they are the same thing; then run find-duplicates")
            print(f"{t}.{c} ({kind}): changed {int(changed.sum())}, of which to blank {to_blank}; no clear answer {int(flagged.sum())}; of {filled} filled")
        for f in spec.get("fill", []):
            changes += fill(t, df, f, personal, limits, note)
        made[t] = df
    table = pd.DataFrame([dict(zip(SUMMARY, k[:6] + (n, k[6]))) for k, n in summary.items()], columns=SUMMARY)
    table.sort_values(["table", "column", "status", "rows"], ascending=[True, True, True, False], kind="stable").to_csv(rep / "value-summary.csv", index=False)
    stops = [i for i in issues if i["severity"] == "blocker"]
    for i in stops:
        print(f"LIMIT: {i['table']}.{i['column']}: {i['issue']}")
    if not a.check:
        write_log(Path(a.logs) / "issues.csv", ISSUES, issues, list(cfg.get("tables", {})))
    if not a.check and stops:
        print(f"no table written, and any table already in {a.out} is from an earlier run: correct the config, or raise the limit under \"stop\", and run again")
    elif not a.check:
        out.mkdir(parents=True, exist_ok=True)
        for t, df in made.items():
            df.to_csv(out / f"{t}.csv", index=False)
            back = pd.read_csv(out / f"{t}.csv", dtype=str, keep_default_na=False)
            if len(back) != len(data[t]) or not back[list(data[t].columns)].equals(data[t]):
                stop(f"{t}: the table read back does not hold the original columns unchanged")
        write_log(Path(a.logs) / "changes.csv", CHANGES, changes, list(cfg.get("tables", {})))
        print(f"tables written: {len(made)}; copied through unchanged: {pass_through(a.src, out, cfg.get('tables', {}))}")
    print(f"cells {'changed' if not a.check and not stops else 'that would change'}: {len(changes)}; cells with no clear answer: {sum(i['severity'] == 'major' for i in issues)}; limits passed: {len(stops)}")
    sys.exit(1 if stops else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        stop(f"a config or table is not in the expected form ({type(e).__name__}: {e})")
