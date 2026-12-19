"""Exports tables as CSV, Excel and Parquet, reads every file back, and proves nothing changed on the way.

Run: python scripts/export_dataset.py --in <table.csv or folder of CSVs> --out <folder> [--config <file>] [--check]

Every cell is read as text, so the source is compared exactly as written. With no config every column is
exported as text, which is always safe. A config that a person confirmed ("confirmed": true) may give types:
  {"formats": ["csv", "xlsx", "parquet"], "confirmed": true,
   "types": {"<table>": {"<column>": "text|integer|decimal|date|datetime|boolean"}},
   "personal": ["<column>", ...], "personal_ok": false,
   "dictionary": "config/dictionary.json (as schema-map writes it; its descriptions and personal flags are used,
                  for <col>__clean and <col>__flag too) or a CSV with columns table,column,description",
   "leave_out": ["_row"]   (columns not to export: the row key, when the files leave the team),
   "made_by": "<which step made these tables>",
   "name": "<workbook name, default: the input file's name, or 'tables' for a folder>",
   "csv_bom": false   (true only for a recipient whose spreadsheet needs the mark to read UTF-8)}
A typed column whose values do not all fit the type is exported as text and counted as a blocker: this
script changes the format, never the content. A typed number keeps its value, not its spelling: 2.50 is
stored as 2.5 in Excel and Parquet, and those cells are counted. --check writes nothing.

Writes: <table>.csv / <name>.xlsx (one sheet per table) / <table>.parquet, data_dictionary.csv,
manifest.json and checksums.sha256 (which also covers a README.md already in the folder).
Exit 0 done, 1 done with blockers, 2 could not run.
"""
import argparse, csv, datetime as dt, hashlib, io, json, pathlib, re, sys, zipfile

FITS = {"integer": r"-?(0|[1-9]\d*)", "decimal": r"-?(0|[1-9]\d*)(\.\d+)?", "date": r"\d{4}-\d{2}-\d{2}",
        "datetime": r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}", "boolean": r"TRUE|FALSE|true|false|True|False"}
# Text a spreadsheet would silently change if the file were opened by double-click.
RISKS = {"leading zero": r"0\d+", "over 15 digits": r"-?\d{16,}", "reads as a date": r"\d{1,4}[-/]\d{1,2}([-/]\d{1,4})?|[A-Za-z]{3,9}[- ]?\d{1,2}|\d{1,2}[- ][A-Za-z]{3,9}([- ]\d{2,4})?",
         "reads as a formula": r"[=+@].*|-\D.*", "reads as scientific": r"\d+[Ee]\d+", "decimal comma": r"-?\d+,\d+"}
MARK = {"clean": " (cleaned value)", "flag": " (what was wrong with the raw value; blank if nothing)", "filled": " (true where the value was filled from other rows)"}


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def read_text_table(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError(f"{path} is empty")
    head, body = rows[0], rows[1:]
    if len(set(head)) != len(head):
        raise ValueError(f"{path} has two columns with the same name")
    if any(len(r) != len(head) for r in body):
        raise ValueError(f"{path} has rows with a different number of cells from the header")
    return head, body


CAST = {"text": str, "integer": int, "decimal": float, "date": dt.date.fromisoformat, "boolean": lambda s: s.lower() == "true",
        "datetime": lambda s: dt.datetime.fromisoformat(s.replace("T", " "))}


def to_value(s, kind):
    """The typed value of source text s. A blank is always None."""
    return None if s == "" else CAST[kind](s)


def settle_types(head, body, wanted):
    """Per column: the type used, the number of values that do not fit the wanted type, and spreadsheet risks."""
    kinds, misfits, risks, zeros = [], {}, {}, {}
    for j, col in enumerate(head):
        kind = wanted.get(col, "text")
        vals = [r[j] for r in body if r[j] != ""]
        if kind != "text":
            bad = 0
            for v in vals:
                try:
                    ok = re.fullmatch(FITS[kind], v) is not None and to_value(v, kind) is not None
                    if kind in ("integer", "decimal") and len(re.sub(r"\D", "", v).lstrip("0")) > 15:
                        ok = False                        # beyond what a spreadsheet or a float holds exactly: an identifier, keep as text
                except ValueError:
                    ok = False
                bad += not ok
            if bad:
                misfits[col], kind = bad, "text"
        if kind == "text":
            hit = {name: sum(re.fullmatch(rx, v) is not None for v in vals) for name, rx in RISKS.items()}
            if any(hit.values()):
                risks[col] = {k: n for k, n in hit.items() if n}
        if kind == "decimal" and any(re.fullmatch(r".*\.\d*0", v) for v in vals):
            zeros[col] = sum(re.fullmatch(r".*\.\d*0", v) is not None for v in vals)
        kinds.append(kind)
    return kinds, misfits, risks, zeros


def write_csv(path, head, body, bom):
    with open(path, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(body)


def write_xlsx(path, tables):
    from openpyxl import Workbook
    wb = Workbook()
    wb.remove(wb.active)
    for name, (head, body, kinds) in tables.items():
        ws = wb.create_sheet(name[:31])
        ws.append(head)
        for i, r in enumerate(body, 2):
            for j, (s, kind) in enumerate(zip(r, kinds), 1):
                if s == "":
                    continue
                c = ws.cell(i, j)
                if kind == "text":
                    c.value = s
                    c.data_type = "s"                     # a text cell, even when it looks like a number, a formula or an error
                    c.number_format = "@"
                else:
                    c.value = to_value(s, kind)
                    if kind in ("date", "datetime"):
                        c.number_format = "yyyy-mm-dd" if kind == "date" else "yyyy-mm-dd hh:mm:ss"
    buf = io.BytesIO()
    wb.save(buf)
    with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in sorted(zin.namelist()):                  # fixed entry order and times, so the same data gives the same file
            part = zin.read(n)
            if n == "docProps/core.xml":                  # the library stamps the time of saving
                part = re.sub(rb"(<dcterms:(created|modified)[^>]*>)[^<]*", rb"\g<1>2000-01-01T00:00:00Z", part)
            zout.writestr(zipfile.ZipInfo(n, (2000, 1, 1, 0, 0, 0)), part, zipfile.ZIP_DEFLATED)


def write_parquet(path, head, body, kinds):
    import pyarrow as pa, pyarrow.parquet as pq
    arrow = {"text": pa.string(), "integer": pa.int64(), "decimal": pa.float64(), "date": pa.date32(), "datetime": pa.timestamp("s"), "boolean": pa.bool_()}
    cols = [pa.array([to_value(r[j], k) for r in body], type=arrow[k]) for j, k in enumerate(kinds)]
    pq.write_table(pa.table(cols, names=head), path)


def back_to_text(v, kind, source):
    """What a value read back from a file is worth, in the source's own terms: equal means nothing changed."""
    if v is None:
        return ""
    if kind == "text":
        return v if isinstance(v, str) else f"[not text: {v!r}]"
    if isinstance(v, str):
        return f"[text, not {kind}: {v}]"
    if kind == "decimal":
        return source if isinstance(v, (int, float)) and float(v) == float(source) else repr(v)
    if kind == "integer":
        return str(v) if isinstance(v, int) and not isinstance(v, bool) else repr(v)
    if kind == "boolean":
        return source if isinstance(v, bool) and v == (source.lower() == "true") else repr(v)
    if kind == "date":
        v = v.date() if isinstance(v, dt.datetime) else v
        return v.isoformat() if isinstance(v, dt.date) else repr(v)
    return source if isinstance(v, dt.datetime) and v == to_value(source, kind) else repr(v)


def read_back(path, fmt, sheet, kinds, body):
    if fmt == "csv":
        return read_text_table(path)
    if fmt == "xlsx":
        from openpyxl import load_workbook
        rows = list(load_workbook(path, read_only=True)[sheet].iter_rows(values_only=True))
        head, raw = list(rows[0]), [list(r) + [None] * (len(rows[0]) - len(r)) for r in rows[1:]]
    else:
        import pyarrow.parquet as pq
        t = pq.read_table(path)
        head, raw = t.column_names, [list(r) for r in zip(*[c.to_pylist() for c in t.columns])] if t.num_columns else []
    raw += [[None] * len(head)] * (len(body) - len(raw))  # trailing all-blank rows are not stored by a workbook
    return head, [[back_to_text(v, k, s) for v, k, s in zip(r, kinds, src)] for r, src in zip(raw, body)] + raw[len(body):]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        files = sorted(src.glob("*.csv")) if src.is_dir() else [src]
        tables = {f.stem: read_text_table(f) for f in files}
        if not tables:
            raise ValueError(f"no CSV tables in {src}")
        out_of = set(cfg.get("leave_out", []))             # columns a person said not to export, such as the row key
        tables = {n: ([c for c in h if c not in out_of], [[v for c, v in zip(h, r) if c not in out_of] for r in b]) for n, (h, b) in tables.items()}
        if len({n[:31] for n in tables}) < len(tables):
            raise ValueError("two table names are the same in their first 31 characters, the limit for a sheet name")
        formats = cfg.get("formats", ["csv"])
        known, flagged = {}, set()
        if str(cfg.get("dictionary", "")).endswith(".json"):   # config/dictionary.json, as schema-map writes it
            for t, spec in json.loads(pathlib.Path(cfg["dictionary"]).read_text(encoding="utf-8")).get("tables", {}).items():
                for c in spec.get("columns", []):
                    known[(t, c.get("name"))] = c.get("description", "")
                    if c.get("personal"): flagged.add((t, c.get("name")))
        elif cfg.get("dictionary"):
            dh, db = read_text_table(cfg["dictionary"])
            if not {"table", "column", "description"} <= set(dh):
                raise ValueError(f"{cfg['dictionary']} needs the columns table, column, description")
            known = {(r[dh.index("table")], r[dh.index("column")]): r[dh.index("description")] for r in db}
        if "xlsx" in formats: import openpyxl  # noqa: F401,E401
        if "parquet" in formats: import pyarrow  # noqa: F401,E401
    except ImportError as e:
        print(f"missing package: {e.name}. Ask before installing it, or leave that format out.")
        sys.exit(2)
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    parts = out.resolve().parts
    if any(x == "data" and y == "raw" for x, y in zip(parts, parts[1:])):
        print("refusing to write inside data/raw/")
        sys.exit(2)
    typed = cfg.get("types", {}) if confirmed(cfg) else {}
    if cfg.get("types") and not typed:
        print('config types are not confirmed by a person ("confirmed": true and their name in confirmed_by): every column stays text')
    blockers, manifest, done = 0, {"made_by": cfg.get("made_by", ""), "config": a.config or "", "tool": "export_dataset.py 0.1", "typed": bool(typed), "left_out": sorted(out_of),
                                   "inputs": [], "files": [], "tables": {}}, {}
    for f, (name, (head, body)) in zip(files, tables.items()):
        kinds, misfits, risks, zeros = settle_types(head, body, typed.get(name, {}))
        personal = [c for c in head if c in cfg.get("personal", []) or (name, c.partition("__")[0]) in flagged]
        blanks = {c: sum(r[j] == "" for r in body) for j, c in enumerate(head)}
        manifest["inputs"].append({"file": str(f), "rows": len(body), "sha256": sha(f)})
        manifest["tables"][name] = {"rows": len(body), "columns": dict(zip(head, kinds)), "blanks": blanks, "kept_as_text": misfits, "spreadsheet_risk": risks, "trailing_zeros_dropped": zeros, "personal": personal}
        blockers += len(misfits) + (bool(personal) and cfg.get("personal_ok") is not True) + (len(body) > 1048575 and "xlsx" in formats)
        done[name] = (head, body, kinds)
        print(f"{name}: {len(body)} rows, {len(head)} columns; {len(misfits)} typed columns kept as text; {len(risks)} text columns a spreadsheet would change; {len(personal)} personal")
        for c, n in misfits.items():
            print(f"  {c}: {n} values do not fit {typed[name][c]}, kept as text")
        for c, hit in risks.items():
            print(f"  {c}: as text, a spreadsheet would change " + ", ".join(f"{n} ({k})" for k, n in hit.items()))
        for c, n in zeros.items():
            print(f"  {c}: {n} decimals end in a zero that a number cell does not keep (same value; the CSV keeps the spelling)")
    refused = any(t["personal"] for t in manifest["tables"].values()) and cfg.get("personal_ok") is not True
    if a.check or refused:
        print(("check only: " if a.check else "refused, personal columns without personal_ok: ") + f"{len(done)} tables, {blockers} blockers, nothing written")
        sys.exit(1 if blockers else 0)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for fmt in formats:
        if fmt == "xlsx":
            path = out / f"{cfg.get('name', src.stem if src.is_file() else 'tables')}.xlsx"
            write_xlsx(path, done)
            written += [(path, fmt, n) for n in done]
        for name, (head, body, kinds) in done.items():
            if fmt == "csv":
                write_csv(out / f"{name}.csv", head, body, cfg.get("csv_bom", False))
            elif fmt == "parquet":
                write_parquet(out / f"{name}.parquet", head, body, kinds)
            if fmt != "xlsx":
                written.append((out / f"{name}.{fmt}", fmt, name))
    for path, fmt, name in written:
        head, body, kinds = done[name]
        got_head, got = read_back(path, fmt, name[:31], ["text"] * len(head) if fmt == "csv" else kinds, body)
        diff = sum(x != y for r, g in zip(body, got) for x, y in zip(r, g)) + abs(len(body) - len(got)) * len(head)
        ok = got_head == head and len(got) == len(body) and diff == 0
        blockers += not ok
        manifest["files"].append({"file": path.name, "table": name, "format": fmt, "rows": len(got), "columns": len(got_head), "bytes": path.stat().st_size,
                                  "sha256": sha(path), "read_back": "same" if ok else "DIFFERENT", "cells_different": diff})
    with open(out / "data_dictionary.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["table", "column", "type", "rows", "blank", "personal", "description"])
        for name, t in manifest["tables"].items():
            for c, k in t["columns"].items():
                base, _, mark = c.partition("__")           # a marker column takes its column's description, with what it holds
                text = known.get((name, c)) or (known[(name, base)] + MARK.get(mark, "") if mark and known.get((name, base)) else "")
                w.writerow([name, c, k, t["rows"], t["blanks"][c], "yes" if c in t["personal"] else "no", text])
    for extra in ["data_dictionary.csv"] + ["README.md"] * (out / "README.md").is_file():
        manifest["files"].append({"file": extra, "table": "", "format": extra.rsplit(".", 1)[1], "bytes": (out / extra).stat().st_size, "sha256": sha(out / extra)})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "checksums.sha256").write_text("".join(f"{x['sha256']}  {x['file']}\n" for x in manifest["files"]) + f"{sha(out / 'manifest.json')}  manifest.json\n", encoding="utf-8")
    same = sum(x.get("read_back") == "same" for x in manifest["files"])
    print(f"{len(done)} tables, {len(written)} files written, {same} read back the same, {len(written) - same} different, {blockers} blockers")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
