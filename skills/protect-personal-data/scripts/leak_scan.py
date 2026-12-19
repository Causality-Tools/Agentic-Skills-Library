#!/usr/bin/env python3
"""protect-personal-data: prove that nothing personal is left in the files that are about to be used or shared.

  python scripts/leak_scan.py --in data/work/protect-personal-data outputs logs --source data/work/find-duplicates \
      --config config/protect-personal-data.json --out logs

--in      files or folders to scan (every file under a folder; private/ and data/raw/ are skipped)
--source  the tables that still hold the personal values, as files or as the stage folder they are in; the config
          says which of their columns to search for. Give every table of the plan: a value that one table drops
          and another keeps is allowed only if the scan has seen both
--out     folder for the report, leak-scan.csv: one line per file scanned and one per place something was found

It searches every file for (1) each value of every column classed direct or pseudonymised, as whole words
anywhere, (2) each value of every other dropped or generalised column that is not classed safe, as a whole table
cell, (3) email and phone shapes and any extra patterns in the config, (4) under a column header that has the name
of a dropped column, the values that column held and its table keeps nowhere else, (5) the pseudonym key.
A header that only shares a dropped column's name, with none of its values under it, is written as a note
(same_name_as_dropped) and is not a hit. It reports counts, places and row keys, never the values. A file it cannot
read as text or as a table is a blocker until a person has looked at it and listed it under
leak_scan.checked_by_eye in the config.
--check prints the result and writes no report. Exit 0 nothing found, 1 something found or not scanned, 2 could not run.
"""
import argparse, json, pathlib, re, sys, unicodedata

try:
    import pandas as pd
except ImportError:
    print("leak scan could not run: pandas is not installed"); sys.exit(2)

TEXT = {".csv", ".tsv", ".txt", ".md", ".json", ".geojson", ".html", ".htm", ".js", ".css", ".svg", ".xml", ".yaml", ".yml",
        ".py", ".r", ".sql", ".log", ".ipynb", ".tex", ".rst", ".sha256"}       # .sha256: the checksum list export-dataset writes
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.])(?:(?:\+|00)[1-9][\d ().-]{6,16}\d"          # international
                   r"|0\d{2,5}[ -]?\d{3,4}[ -]?\d{3,4}"                        # national, leading 0
                   r"|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4})(?!\w)")                 # 3-3-4
NUMBER = re.compile(r"[-+]?[\d.,]+")                                         # a bare number cannot be told from a coincidence
NOTE = "same_name_as_dropped"                                              # a line of the report that is not a hit
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?")      # dates and times are not phone numbers


def stop(msg):
    print(f"leak scan could not run: {msg}"); sys.exit(2)


def norm(v):
    v = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", v).strip().casefold()


def main():
    ap = argparse.ArgumentParser(description="Search files for personal values that should be gone.")
    ap.add_argument("--in", dest="scan", nargs="+", required=True)
    ap.add_argument("--source", nargs="+", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    opt = cfg.get("leak_scan") or {}
    min_len, ignore, by_eye = int(opt.get("min_length", 4)), set(opt.get("ignore_columns", [])), set(opt.get("checked_by_eye", []))
    values, cells, kept, short, own = set(), set(), set(), 0, {}
    dropped = {}                                           # dropped column name -> its values that its table keeps nowhere else
    sources = [f for s in map(pathlib.Path, a.source) for f in (sorted(s.glob("*.csv")) if s.is_dir() else [s])]
    if not sources: stop("LEAK SCAN FAILED: no table under --source, so there is nothing to search for")
    for p in sources:                                      # collect what must not appear anywhere
        plan = (cfg.get("tables") or {}).get(p.stem)
        if not p.is_file() or plan is None: stop(f"{p} is not a file, or the config has no entry for table '{p.stem}'")
        df = pd.read_csv(p, dtype=str, keep_default_na=False)
        gone, stay, left = set(), set(), {}                # this table's own removed and kept values, and each dropped column's
        for c, spec in plan.items():
            if c not in df.columns: stop(f"column {c} of the config is not in {p}")
            act, cls, vals = spec.get("action"), spec.get("class"), {norm(v) for v in df[c]} - {""}
            if act == "drop": left[c] = vals
            if cls == "direct" or act == "pseudonymise":   # identifying alone: searched for anywhere, as whole words
                short += sum(len(v) < min_len for v in vals); values |= {v for v in vals if len(v) >= min_len}
            elif act == "keep": stay |= vals
            elif cls != "safe" and act in ("drop", "generalise"):   # removed or made coarser: searched for as whole cells
                gone |= {v for v in vals if len(v) >= min_len and not NUMBER.fullmatch(v)}
        cells |= gone
        kept |= stay
        own[p.stem] = gone - stay
        for c, vals in left.items(): dropped.setdefault(c, set()).update(vals - stay)
    cells -= kept | values                                 # a value the plan also keeps in another column is allowed
    own = {t: v - values for t, v in own.items()}          # but not in a line that is about the table it was removed from
    checks = {"email_shape": EMAIL, "phone_shape": PHONE}
    for name, pattern in (opt.get("extra_patterns") or {}).items(): checks[name] = re.compile(pattern)
    if values:
        longest_first = sorted(values, key=len, reverse=True)
        checks["value"] = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, longest_first)) + r")(?!\w)")
    kf = pathlib.Path(cfg.get("key_file", "private/pseudonym.key"))
    if kf.exists(): checks["key"] = re.compile(re.escape(kf.read_text(encoding="utf-8").strip()))

    def hits(text, cell=False, pool=None):
        """{check: number of matches} for one piece of text, or for one table cell. pool: that table's removed values."""
        plain = STAMP.sub(" ", text)
        view = {"value": norm(text), "phone_shape": plain}
        found = {n: len(rx.findall(view.get(n, text))) for n, rx in checks.items()}
        found["removed_value"] = int(cell and view["value"] in (cells if pool is None else pool))
        return {n: k for n, k in found.items() if k}

    here, files, skipped = pathlib.Path.cwd().resolve(), set(), 0
    for s in a.scan:
        p = pathlib.Path(s)
        if not p.exists(): stop(f"LEAK SCAN FAILED: {s} does not exist, so it was not scanned")
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
            full = f.resolve()                              # judged by its place in the project, not by where the project is
            parts = full.relative_to(here).parts if full.is_relative_to(here) else f.relative_to(p).parts if p.is_dir() else ()
            if "private" in parts[:-1] or ("data", "raw") in zip(parts, parts[1:]): skipped += 1
            elif f.name not in ("leak-scan.csv", ".DS_Store", ".gitkeep"): files.add(f)
    files = sorted(files)
    if not files: stop(f"LEAK SCAN FAILED: no file to scan under --in ({skipped} skipped in private/ and data/raw/)")
    report, found, unread = [], 0, 0
    for f in files:
        rows, name = [], f.as_posix()
        try:
            if f.suffix.lower() in (".csv", ".tsv", ".parquet", ".xlsx"):
                if f.suffix.lower() == ".parquet": tables = {"": pd.read_parquet(f).astype(str)}
                elif f.suffix.lower() == ".xlsx":
                    tables = {f"{k}!": v for k, v in pd.read_excel(f, sheet_name=None, dtype=str, header=None).items()}
                else:
                    tables = {"": pd.read_csv(f, dtype=str, keep_default_na=False, sep="\t" if f.suffix.lower() == ".tsv" else ",")}
                for sheet, df in tables.items():
                    df = df.fillna("")
                    about = [own.get(t) for t in df["table"]] if "table" in df.columns else [own.get(f.stem)] * len(df)   # a log line names its table
                    for c in df.columns:
                        skip = c in ignore                  # a person's decision covers the value and shape checks, not a dropped column
                        per = [hits(v, cell=True, pool=pool) if v and not skip else {} for v, pool in zip(df[c].astype(str), about)]
                        if c in dropped:                    # the name alone proves nothing: are the dropped column's values under it?
                            for h, v in zip(per, df[c].astype(str)):
                                if norm(v) in dropped[c]: h["dropped_column"] = 1
                            if not any("dropped_column" in h for h in per): rows.append((f"{sheet}{c}", NOTE, 0, ""))
                        for n in [*checks, "removed_value", "dropped_column"]:
                            at = [i for i, h in enumerate(per) if n in h]
                            if not at: continue
                            keys = df["_row"].iloc[at[:5]] if "_row" in df.columns else [f"line {i + 2}" for i in at[:5]]
                            rows.append((f"{sheet}{c}", n, len(at), " ".join(keys)))
            elif f.suffix.lower() in TEXT or f.name == ".gitignore":
                rows = [("(text)", n, k, "") for n, k in hits(f.read_text(encoding="utf-8", errors="replace")).items()]
            else: raise ValueError("not a text or table format")
            state = "scanned"
        except Exception as e:                              # fail closed: a file that was not read is not cleared
            state, rows = ("checked_by_eye" if name in by_eye else "not_scanned"), []
            unread += state == "not_scanned"
        total = sum(r[2] for r in rows); found += total
        report.append(dict(file=name, where="(file)", check=state, hits=total, rows=""))
        report += [dict(file=name, where=w, check=n, hits=k, rows=keys) for w, n, k, keys in rows]
    if not a.check:
        out = pathlib.Path(a.out)
        if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
        out.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(report, columns=["file", "where", "check", "hits", "rows"]).to_csv(out / "leak-scan.csv", index=False)
    notes = sum(r["check"] == NOTE for r in report)
    for r in report:
        if r["where"] != "(file)" or r["check"] == "not_scanned":
            print(f"  {r['file']}: {r['where']} {r['check']} {r['hits'] or ''} {r['rows']}".rstrip())
    print(f"searched for {len(values)} identifying values anywhere ({short} shorter than {min_len} characters left out), "
          f"{len(cells)} removed values as whole cells, {len(checks) - ('value' in checks)} patterns, "
          f"{len(dropped)} dropped column names ({notes} header(s) share a name only: noted, not counted)")
    print(("LEAK SCAN CLEAN: " if not found and not unread else "LEAK SCAN FAILED: ")
          + f"{len(files)} files, {found} hits, {unread} files not scanned, {skipped} skipped in private/ and data/raw/, "
          + f"{sum(r['check'] == 'checked_by_eye' for r in report)} checked by eye, {len(ignore)} columns ignored")
    sys.exit(1 if found or unread else 0)


if __name__ == "__main__":
    main()
