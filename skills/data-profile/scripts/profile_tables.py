#!/usr/bin/env python3
"""A read-only first look at every table and column, and a ranked list of what looks wrong.

    python scripts/profile_tables.py --in <folder of CSV tables, or one CSV> --out <folder> [--config <file>] [--check]

--check   write nothing: print the summary only
--config  optional JSON: {"confirmed": false, "personal": ["column", "table.column"], "not_personal": [...], "missing_words": [...]}
          (a bare column name covers that column in every table)

Writes columns.csv, findings.csv, links.csv and profile.md to --out (for example outputs/data-profile). Rows of
<out>/extra-findings.csv (table,column,finding,rows_affected,share,severity,route_to,example_rows), if it is there,
are merged into the ranked findings.
Until a person has set "confirmed": true on the list of personal columns, no value from any column is written:
only counts and value shapes. After that, values and ranges are shown for category, flag, number and date
columns, and still never for a personal column, free text or an identifier.
It never changes a table. Exit 0 done, 1 done with blockers found, 2 could not run.
"""
import argparse, difflib, json, re, sys
from datetime import date
from pathlib import Path

try: import pandas as pd
except ImportError: print("could not run: the package pandas is missing", file=sys.stderr); sys.exit(2)

MISSING = ["na", "n/a", "nan", "null", "none", "nil", "unknown", "unk", "not known", "not available", "missing", "tbc", "tbd", "-", "--", "?", "."]
ISO = r"\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?)?"
DATE = rf"({ISO}|\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{2,4}}|\d{{4}}/\d{{1,2}}/\d{{1,2}}|\d{{1,2}} [A-Za-z]{{3,9}} \d{{4}}|[A-Za-z]{{3,9}} \d{{1,2}},? \d{{4}})"
NUM = r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?"
DRESSED = r"[£$€¥]? ?[+-]?\d[\d,. ]*( ?[A-Za-z%]{1,5})?"                # a number with a symbol, a unit, separators or a decimal comma
EMAIL, PHONE = r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", r"\+?\(?\d[\d ()./-]{7,}\d"
PERSON = r"[A-Z][a-z'’-]+( [A-Z][a-z'’-]+){1,3}"
WHO = r"person|people|patient|customer|client|requester|employee|staff|contact|user|owner|applicant|member|student|resident|guardian|parent|author|driver|manager|agent|assignee|assigned|handler|created_by|updated_by"
SURE = [("email", r"e_?mail"), ("phone", r"phone|mobile|telephone|(^|_)(tel|fax)(_|$)"), ("address", r"address|street|postcode|post_code|(^|_)zip"),
        ("birth date", r"(^|_)dob(_|$)|birth"), ("id number", r"passport|national_?id|(^|_)ssn(_|$)|iban|ip_address"),
        ("name", rf"(first|last|sur|full|given|family|middle|maiden)_?name|({WHO})_?name")]     # a column name that settles it
IDNAME = r"(^|_)(id|code|ref|key|no|number|uuid|guid)$"
ROUTE = "clean-dates clean-values clean-locations find-duplicates protect-personal-data schema-map data-model data-validate".split()
RANK = {"blocker": 0, "major": 1, "minor": 2}


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def shape(v):
    """The pattern of a value: digits become 9, runs of capitals A, runs of small letters a (05/08/2026 is 99/99/9999)."""
    s = "".join("9" if c.isdigit() else ("A" if c.isupper() else "a") if c.isalpha() else c for c in v)
    return re.sub(r"a+", "a", re.sub(r"A+", "A", s))


def real_date(v):
    """False when a value is written like a date but no such day exists (month 13, 31 February) in either reading."""
    iso, dmy = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2}).*", v), re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", v)
    for y, m, d in ([(iso[1], iso[2], iso[3])] if iso else [(dmy[3], dmy[2], dmy[1]), (dmy[3], dmy[1], dmy[2])] if dmy else []):
        try: date(int(y), int(m), int(d)); return True
        except ValueError: pass
    return not (iso or dmy)


def top(counts, n, quote=False):
    return "; ".join((f"'{k}'" if quote else str(k)) + f" ({v})" for k, v in counts.head(n).items())


def profile(table, df, cfg, finds):
    rows, n = [], len(df)
    def find(col, what, hit, sev, skill):
        k = int(hit.sum()) if hasattr(hit, "sum") else int(hit)
        if k: finds.append(dict(table=table, column=col, finding=what, rows_affected=k, share=round(k / max(n, 1), 4), severity=sev, route_to=skill,
                                example_rows="; ".join(df["_row"][hit].head(5)) if hasattr(hit, "sum") else ""))
    for col in [c for c in df.columns if c != "_row"]:
        raw, key = df[col], f"{table}.{col}"
        s = raw.str.strip()
        blank, placeholder = s == "", s.str.lower().isin(cfg["missing_words"]) & (s != "")
        v = s[~blank & ~placeholder]
        m, distinct, lname = len(v), v.nunique(), re.sub(r"[^a-z0-9]+", "_", col.lower())
        is_date, is_iso, is_num = v.str.fullmatch(DATE), v.str.fullmatch(ISO), v.str.fullmatch(NUM)
        serial = is_num & v.str.fullmatch(r"[2-6]\d{4}") & (is_date.mean() >= 0.3 if m else False)
        dressed = v.str.fullmatch(DRESSED) & ~is_num & ~is_date
        share = lambda mask: float(mask.mean()) if m else 0.0
        # personal: by the column's name, or by what most values look like
        email, phone, person = share(v.str.fullmatch(EMAIL)), share(v.str.fullmatch(PHONE) & ~is_date & ~is_num), share(v.str.fullmatch(PERSON))
        hinted = bool(re.search(WHO, lname)) or lname == "name"
        personal = (next((label for label, pattern in SURE if re.search(pattern, lname)), "") or ("email" if email >= 0.5 else "phone" if phone >= 0.5
                    else "name" if (hinted and person >= 0.5) or (person >= 0.8 and distinct >= 20 and distinct >= 0.3 * m) else ""))
        if key in cfg["personal"] or col in cfg["personal"]: personal = personal or "confirmed"   # "table.column", or the bare column name the other skills' configs use
        if key in cfg["not_personal"] or col in cfg["not_personal"]: personal = ""
        if m == 0: kind = "empty"
        elif personal and personal != "birth date": kind = "text"
        elif share(is_date | serial) >= 0.6: kind = "date"
        elif share(is_num | dressed) >= 0.8: kind = "number"
        elif distinct <= 3 and v.str.lower().isin("yes no y n true false t f 0 1".split()).all(): kind = "flag"
        elif distinct >= 0.9 * m and (re.search(IDNAME, lname) or (m >= 10 and v.str.contains(r"\d").mean() >= 0.9)) and v.str.len().mean() <= 40: kind = "identifier"
        elif distinct <= max(20, 0.05 * m): kind = "category"
        else: kind = "text"
        shapes = v.map(shape).value_counts()
        show = confirmed(cfg) and not personal and kind in ("date", "number", "category", "flag")
        nums = pd.to_numeric(v[is_num], errors="coerce")
        unreal = is_date & ~v.map(real_date) if kind == "date" else is_date & False
        good = v[is_iso & ~unreal].str[:10]
        lo, hi = (nums.min(), nums.max()) if kind == "number" and len(nums) else (good.min(), good.max()) if kind == "date" and len(good) else ("", "")
        unique = m == n and distinct == n and n > 1 and kind != "date" and not v.str.contains(r"\d\.\d").any() and (n >= 10 or bool(re.search(IDNAME, lname)))
        rows.append(dict(table=table, column=col, type=kind, personal=personal, rows=n, blank=int(blank.sum()), placeholder=int(placeholder.sum()),
                         missing_share=round(float((blank | placeholder).mean()) if n else 0, 4), distinct=distinct, key="candidate" if unique else "",
                         min=lo if show else "", max=hi if show else "", n_formats=len(shapes), top_formats=top(shapes, 5) if not personal and kind != "text" else "",
                         top_values=top(raw[~blank & ~placeholder].value_counts(), 12, quote=True) if show and kind in ("category", "flag") else ""))
        # what looks wrong, each routed to the skill that deals with it
        on = lambda mask: mask.reindex(df.index, fill_value=False)
        find(col, f"personal data ({personal}): values withheld from this profile", ~blank if personal else 0, "major", "protect-personal-data")
        free = on(v.str.contains(EMAIL) | v.str.contains(PHONE)) if kind == "text" and not personal else 0
        find(col, "free text that holds something shaped like a phone number or an email address", free, "major", "protect-personal-data")
        if kind == "text" and not personal: find(col, "free text: may describe people; values withheld from this profile", ~blank, "minor", "protect-personal-data")
        find(col, "placeholder words used for missing (" + top(s[placeholder].str.lower().value_counts(), 6) + ")", placeholder, "minor", "clean-values")
        if n and (blank | placeholder).mean() >= 0.05: find(col, "missing in 5% of rows or more: say whether that is expected", blank | placeholder, "major" if (blank | placeholder).mean() >= 0.5 else "minor", "clean-values")
        if kind == "empty": find(col, "the column is empty", n, "minor", "schema-map")
        if m and distinct == 1 and n >= 10: find(col, "the same value in every filled row", m, "minor", "schema-map")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", col): find(col, "the column name has capitals, spaces or symbols", n, "minor", "schema-map")
        find(col, "leading or trailing spaces", (raw != s) & ~blank, "minor", "clean-values")
        if kind == "date":
            find(col, f"{len(shapes)} date formats in one column", on(~is_iso) if len(shapes) > 1 else 0, "major", "clean-dates")
            find(col, "day and month could be read either way (both 12 or under)", on(v.str.fullmatch(r"(0?[1-9]|1[0-2])[/.-](0?[1-9]|1[0-2])[/.-]\d{2,4}")), "major", "clean-dates")
            find(col, "numbers that look like spreadsheet day counts", on(serial), "major", "clean-dates")
            find(col, "values that are not dates", on(~is_date & ~serial), "major", "clean-dates")
            find(col, "written like a date, but no such day exists", on(unreal), "major", "clean-dates")
        if kind == "number":
            find(col, "numbers written with a symbol, a unit, separators or a decimal comma", on(dressed), "major", "clean-values")
            find(col, "values that are not numbers", on(~is_num & ~dressed), "major", "clean-values")
            if len(nums) >= 20:
                q1, q3 = nums.quantile(0.25), nums.quantile(0.75)
                far = (nums < q1 - 3 * (q3 - q1)) | (nums > q3 + 3 * (q3 - q1))
                find(col, f"far outside the usual range ({q1 - 3 * (q3 - q1):g} to {q3 + 3 * (q3 - q1):g}): unusual, not proven wrong", on(far), "minor", "data-validate")
                find(col, "99, 999 or the like among much smaller values: possibly a code for missing", on(far & nums.isin([99, 999, 9999, -9, -99, -999])), "major", "clean-values")
            limit = 90 if re.fullmatch(r"lat(itude)?", lname) else 180 if re.fullmatch(r"lon(g|gitude)?|lng", lname) else None
            if limit: find(col, f"coordinate outside -{limit} to {limit}", on(nums.abs() > limit), "major", "clean-locations")
        if kind == "category" and not personal:
            norm = v.str.lower().str.replace(r"[^a-z0-9]+", "", regex=True)
            spellings = v.groupby(norm).nunique()
            find(col, f"{int((spellings > 1).sum())} label(s) written more than one way (case, spacing, punctuation)", on(norm.isin(spellings[spellings > 1].index) & (v != v.groupby(norm).transform(lambda g: g.mode().iloc[0]))), "major", "clean-values")
            freq = norm[~norm.str.contains(r"\d") & (norm.str.len() >= 4)].value_counts()
            near = [b for i, a in enumerate(freq.index[:60]) for b in freq.index[i + 1:60] if difflib.SequenceMatcher(None, a, b).ratio() >= 0.85]
            find(col, f"{len(set(near))} label(s) a letter or two away from a commoner one: possible typos", on(norm.isin(near)), "major", "clean-values")
        if kind == "identifier" or re.search(IDNAME, lname):
            find(col, "identifier used on more than one row", on(v.duplicated(keep=False)), "major", "find-duplicates")
            find(col, "identifier missing", blank | placeholder, "blocker" if (blank | placeholder).mean() >= 0.5 else "major", "data-validate")
            if not personal: find(col, f"{len(shapes)} identifier formats in one column", on(v.map(shape) != shapes.index[0]) if len(shapes) > 1 else 0, "minor", "clean-values")
    same = df.drop(columns="_row").duplicated(keep="first")
    find("", "rows identical in every column to an earlier row", same, "major", "find-duplicates")
    if n < 10: find("", "fewer than 10 rows: shares and types in this profile are unreliable", n, "minor", "data-validate")
    if n == 0: find("", "the table has no rows", 1, "blocker", "data-intake")
    if n > 1 and not any(r["key"] for r in rows): find("", "no single column identifies a row", n, "major", "data-model")
    return rows, int(same.sum())


def links(tables, cols):
    """Columns in different tables that share values: the share of one column's distinct values found in the other."""
    use = [(c["table"], c["column"]) for c in cols if c["type"] in ("identifier", "category") and not c["personal"] and c["distinct"] >= 3]
    sets = {tc: set(tables[tc[0]][tc[1]].str.strip()) - {""} for tc in use}
    whole = {tc: len(sets[tc]) == len(tables[tc[0]]) for tc in use}      # one row per value: it could be the list the other column points at
    out = []
    for a in use:
        for b in use:
            if a[0] == b[0]: continue
            hit = len(sets[a] & sets[b])
            if hit / len(sets[a]) >= 0.5: out.append(dict(from_table=a[0], from_column=a[1], to_table=b[0], to_column=b[1], distinct_from=len(sets[a]), found_in_to=hit, share=round(hit / len(sets[a]), 4), to_is_unique="yes" if whole[b] else "no"))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    src, out = Path(a.src).resolve(), Path(a.out).resolve()
    if "/data/raw/" in out.as_posix() + "/":
        print("could not run: --out must not be inside data/raw/", file=sys.stderr)
        sys.exit(2)
    files = sorted(src.glob("*.csv")) if src.is_dir() else [src] if src.is_file() else []
    if not files: print(f"could not run: no CSV table at {src}", file=sys.stderr); sys.exit(2)
    cfg = dict(missing_words=MISSING, personal=[], not_personal=[]) | (json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else {})
    cfg["missing_words"] = [w.lower() for w in cfg["missing_words"] if w]
    tables, cols, finds, summary = {}, [], [], []
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        if "_row" not in df.columns: df.insert(0, "_row", [f"{f.stem}:{i}" for i in range(2, len(df) + 2)])   # no intake ran: the header is row 1
        tables[f.stem] = df
        rows, same = profile(f.stem, df, cfg, finds)
        cols += rows
        summary.append(dict(table=f.stem, rows=len(df), columns=len(rows), keys=", ".join(r["column"] for r in rows if r["key"]) or "none", identical_rows=same,
                            personal=sum(bool(r["personal"]) for r in rows)))
    found = links(tables, cols)
    for l in found:
        if l["share"] < 1 and l["to_is_unique"] == "yes": finds.append(dict(table=l["from_table"], column=l["from_column"], finding=f"{l['distinct_from'] - l['found_in_to']} distinct value(s) not found in {l['to_table']}.{l['to_column']}",
                                              rows_affected=l["distinct_from"] - l["found_in_to"], share="", severity="major", route_to="data-model", example_rows=""))
    extra = out / "extra-findings.csv"                                   # findings from checks written by hand: merged, never overwritten
    if extra.is_file(): finds += [dict(r, rows_affected=int(r["rows_affected"] or 0)) for r in pd.read_csv(extra, dtype=str, keep_default_na=False).to_dict("records") if r.get("severity") in RANK]
    finds.sort(key=lambda f: (RANK[f["severity"]], -f["rows_affected"], f["table"], f["column"]))
    for i, f in enumerate(finds, 1): f["rank"] = i
    blockers = sum(f["severity"] == "blocker" for f in finds)
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        frame = lambda rows, names: pd.DataFrame(rows, columns=names)
        fcols = ["rank", "table", "column", "finding", "rows_affected", "share", "severity", "route_to", "example_rows"]
        frame(cols, list(cols[0])).to_csv(out / "columns.csv", index=False)
        frame(finds, fcols).to_csv(out / "findings.csv", index=False)
        frame(found, ["from_table", "from_column", "to_table", "to_column", "distinct_from", "found_in_to", "share", "to_is_unique"]).to_csv(out / "links.csv", index=False)
        table = lambda rows, names: ["| " + " | ".join(names) + " |", "|" + "---|" * len(names)] + ["| " + " | ".join(str(r[k]).replace("|", "/") for k in names) + " |" for r in rows] + [""]
        md = ["# Data profile", "", "Read-only: no table was changed. Counts, column names and row keys only; no value from a personal column, free text or an identifier.", "",
              "" if confirmed(cfg) else "Values and ranges are withheld from every column until a person confirms the list of personal columns.", "",
              "## Tables", ""] + table(summary, list(summary[0])) + ["## What looks wrong, most serious first", ""] + table(finds, fcols[:8])
        md += ["## Skills needed", ""] + [f"- `{k}`: {sum(f['route_to'] == k for f in finds)} finding(s)" for k in ROUTE + ["data-intake"] if any(f["route_to"] == k for f in finds)] + [""]
        md += ["## Personal columns: a person confirms this list", ""] + [f"- `{c['table']}.{c['column']}` ({c['personal']})" for c in cols if c["personal"]] + ["", "## Links between tables", ""] + (table(found, list(found[0])) if found else ["None found.", ""])
        for t in tables: md += [f"## Columns of {t}", ""] + table([c for c in cols if c["table"] == t], ["column", "type", "personal", "blank", "placeholder", "distinct", "key", "min", "max", "n_formats", "top_formats", "top_values"])
        (out / "profile.md").write_text("\n".join(md), encoding="utf-8")
    print(f"tables: {len(tables)}, columns: {len(cols)}, rows: {sum(s['rows'] for s in summary)}")
    print(f"personal columns: {sum(bool(c['personal']) for c in cols)} ({'confirmed by a person: values shown for other columns' if cfg.get('confirmed') is True else 'not yet confirmed: no values shown'}), links between tables: {len(found)}")
    print("findings: " + ", ".join(f"{sum(f['severity'] == k for f in finds)} {k}" for k in RANK) + "; by skill: " + ", ".join(f"{k} {sum(f['route_to'] == k for f in finds)}" for k in ROUTE if any(f["route_to"] == k for f in finds)))
    print(f"blockers: {blockers}" + (" (check only, nothing written)" if a.check else ""))
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
