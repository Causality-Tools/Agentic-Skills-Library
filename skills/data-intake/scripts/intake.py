#!/usr/bin/env python3
"""Receives data files: copies them unchanged into data/raw/ and writes every table as a UTF-8 CSV with a row key.

    python scripts/intake.py --in <file or folder> --out <project folder> [--config <file>] [--check]

--check   change nothing: print what was found and what would be written
--config  the plan a person confirmed (default: <out>/config/data-intake.json). With no config a real run only
          writes a draft of it and stops; with "confirmed" not true it stops. Both exit 2.

Each table goes to data/work/data-intake/<table>.csv with a first column _row = <table>:<source row number>, the row a
person sees when they open the source (the header counts, so data under a header on row 1 starts at 2).
Values are written as stored: nothing is trimmed, converted or dropped. The only writes into data/raw/ are
copies of files that are not there yet; a file already there is never replaced.
Exit 0 done, 1 done with blockers, 2 could not run. Running it twice gives the same result.
"""
import argparse, csv, datetime as dt, hashlib, io, json, re, shutil, sys, zipfile
from pathlib import Path

SKILL = "data-intake"
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
PARAMS = {"purpose": None, "source": None, "as_of": None, "period_start": None, "period_end": None, "day_first": None,
          "missing_words": ["", "NA", "N/A", "null", "none", "unknown", "-", "?"], "sharing": "internal", "inferred": []}
UNREADABLE = {"empty": "the file is empty", "damaged": "the file is damaged", "zip": "an archive, not a workbook: unpack it first",
              "xls": "an old or password-protected Excel file: save it as .xlsx", "markup": "a web page or XML saved as data: export it again",
              "binary": "not a format this script reads", "parquet": "Parquet: read it with pandas and write the table to the same contract"}
DOCS = (".md", ".pdf", ".docx", ".doc", ".rtf", ".pptx", ".png", ".jpg", ".jpeg")     # drafted as reference files: a dictionary, a briefing, a picture
EXT = {"xlsx": (".xlsx", ".xlsm"), "csv": (".csv", ".txt"), "tsv": (".tsv", ".tab", ".txt"), "geojson": (".geojson", ".json"), "json": (".json",)}


csv.field_size_limit(2**31 - 1)


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def now(): return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_") or "table"
def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def cell_text(c):
    v = c.value
    if v is None or c.data_type == "e": return ""                     # an error cell (#N/A, #REF!) holds no value
    if isinstance(v, bool): return "TRUE" if v else "FALSE"
    if isinstance(v, dt.datetime): return v.date().isoformat() if v.time() == dt.time(0) else v.isoformat(timespec="seconds")
    if isinstance(v, (dt.date, dt.time)): return v.isoformat()
    if isinstance(v, float): return "0" if v == 0 else "%.15g" % v     # 29.0 is written 29, 0.1 + 0.2 is written 0.3
    return str(v)


def read(path):
    """(format, {sheet or '': rows of text}, notes, records in a reference file) from the content, never the extension."""
    with open(path, "rb") as f: head = f.read(65536)
    if not head: return "empty", {}, [], None
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        try:
            with zipfile.ZipFile(path) as z: names = z.namelist()
        except zipfile.BadZipFile: return "damaged", {}, [], None
        if "xl/workbook.xml" not in names: return "zip", {}, [], None
        try: from openpyxl import load_workbook
        except ImportError: stop("reading a workbook needs the package openpyxl. Ask before installing it.")
        sheets, notes = {}, []
        for ws in load_workbook(open(path, "rb"), read_only=True, data_only=True).worksheets:   # a handle: the name's ending is not trusted
            ws.reset_dimensions()                                       # some writers record the wrong size
            cells = [list(r) for r in ws.iter_rows()]
            width = max((len(r) for r in cells), default=0)
            sheets[ws.title] = [[cell_text(c) for c in r] + [""] * (width - len(r)) for r in cells]
            errors = sum(c.data_type == "e" for r in cells for c in r)
            if errors: notes.append((ws.title, f"{errors} error cell(s) written as empty", "major", "ask the sender for the values"))
            if ws.sheet_state != "visible": notes.append((ws.title, "the sheet is hidden in the workbook", "major", "confirm it is meant to be data"))
        return "xlsx", sheets, notes, None
    if head[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1": return "xls", {}, [], None
    if head[:4] == b"PAR1": return "parquet", {}, [], None
    start = head.lstrip(b"\xef\xbb\xbf \t\r\n")[:1]
    if start in (b"{", b"["):
        try: doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except ValueError: return "damaged", {}, [], None
        feats = doc.get("features") if isinstance(doc, dict) else None
        return ("geojson", {}, [], len(feats)) if isinstance(feats, list) else ("json", {}, [], len(doc) if isinstance(doc, list) else None)
    if start == b"<": return "markup", {}, [], None
    utf16 = head[:2] in (b"\xff\xfe", b"\xfe\xff")
    if b"\x00" in head and not utf16: return "binary", {}, [], None
    raw, notes = Path(path).read_bytes(), []
    try: text = raw.decode("utf-16" if utf16 else "utf-8-sig")
    except UnicodeDecodeError:
        try: text = raw.decode("cp1252")
        except UnicodeDecodeError: text = raw.decode("latin-1")         # never fails, so no byte is lost
        notes.append(("", "not UTF-8: read as Windows-1252", "major", "check accented letters; ask the sender for the encoding"))
    first = next((line for line in text.splitlines() if line.strip()), "")
    sep = max(",;\t|", key=first.count)
    return ("tsv" if sep == "\t" else "csv"), {"": list(csv.reader(io.StringIO(text, newline=""), delimiter=sep))}, notes, None


def header_row(rows):
    """1-based row of the header: the first of the first 20 rows filled across at least half the table's width."""
    width = max((sum(c != "" for c in r) for r in rows[:200]), default=0)
    return next((i + 1 for i, r in enumerate(rows[:20]) if width and sum(c != "" for c in r) >= max(1, (width + 1) // 2)), 1)


def examine(path):
    """The plan entry for one file, and its tables in memory."""
    try: fmt, sheets, notes, records = read(path)
    except Exception as err:                                            # one unreadable file never stops the others
        fmt, sheets, notes, records = "damaged", {}, [("", f"could not be read ({type(err).__name__})", "minor", "")], None
    entry = {"file": path.name, "format": fmt, "sha256": sha256(path), "reference": fmt in ("geojson", "json") or path.suffix.lower() in DOCS, "tables": []}
    if path.suffix.lower() not in EXT.get(fmt, (path.suffix.lower(),)):
        notes.append(("", f"the name ends {path.suffix or '(nothing)'} but the content is {fmt}", "major", "confirm with the sender that this is the right file"))
    if fmt in UNREADABLE: notes.append(("", UNREADABLE[fmt], "blocker", "ask for the file again in a readable form"))
    kept = {}
    for sheet, rows in sheets.items():
        while rows and not any(c.strip() for c in rows[-1]): rows.pop()
        if not rows:
            notes.append(("", f"sheet '{sheet}' is empty: no table written", "minor", "")); continue
        kept[sheet] = rows
    for sheet, rows in kept.items():
        name = slug(path.stem) if len(kept) == 1 else slug(f"{path.stem}_{sheet}")
        entry["tables"].append({"sheet": sheet, "table": name, "header_row": header_row(rows), "rows": len(rows) - header_row(rows), "expect_rows": None})
    return entry, kept, notes, records


def build(table, rows, head):
    """Header and keyed data rows, and notes on anything that had to be named or padded. Cell values are untouched."""
    notes, width = [], max(len(r) for r in rows)
    names, seen = [], set()
    for i in range(width):
        n = rows[head - 1][i] if i < len(rows[head - 1]) else ""
        fixed = n if n.strip() and n not in seen and n != "_row" else f"{n.strip() or 'column'}__{i + 1}"
        if fixed != n: notes.append((table, f"column {i + 1} had a blank or repeated name: written as {fixed}", "major", "name it in schema-map"))
        names.append(fixed); seen.add(fixed)
    body = [(n, r) for n, r in enumerate(rows[head:], head + 1)]
    empty = sum(not any(c.strip() for c in r) for _, r in body)
    ragged = sum(len(r) != len(rows[head - 1]) and any(c.strip() for c in r) for _, r in body)
    if head > 1: notes.append((table, f"header found on row {head}: {head - 1} row(s) above it left out", "minor", "check those rows hold no data"))
    if ragged: notes.append((table, f"{ragged} row(s) with more or fewer cells than the header: padded, nothing dropped", "major", "check the export's quoting"))
    if empty: notes.append((table, f"{empty} fully empty row(s) inside the table, kept", "minor", "remove with find-duplicates or clean-values if confirmed"))
    return ["_row"] + names, [[f"{table}:{n}"] + r + [""] * (width - len(r)) for n, r in body], notes


def csv_bytes(header, body):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n"); w.writerow(header); w.writerows(body)
    return buf.getvalue().encode("utf-8")


def put(path, data, check):
    if not check and not (path.is_file() and path.read_bytes() == data):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    src, out = Path(a.src).resolve(), Path(a.out).resolve()
    if "/data/raw/" in out.as_posix() + "/": stop("--out is the project folder, never a folder inside data/raw/")
    if not src.exists(): stop(f"nothing at {src}")
    raw, work, cpath = out / "data/raw", out / "data/work/data-intake", Path(a.config) if a.config else out / "config/data-intake.json"
    listed = [p for p in ([src] if src.is_file() else src.iterdir()) if p.is_file()]
    files = sorted(p for p in listed if not p.name.startswith((".", "~$")))       # lock files and hidden files are not data
    found = {p.name: examine(p) for p in files}
    drafted = not cpath.is_file()
    if drafted:                                                         # no plan yet: draft one for a person to check
        dates = {d for p in files for d in re.findall(r"(?<!\d)(20\d\d-\d\d-\d\d)(?!\d)", p.name)}
        cfg = {"confirmed": False, "params": dict(PARAMS, as_of=min(dates) if len(dates) == 1 else None, inferred=["as_of"] if len(dates) == 1 else []),
               "inputs": [v[0] for v in found.values()]}
        if not a.check:
            cpath.parent.mkdir(parents=True, exist_ok=True)
            cpath.write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
    else:
        cfg = json.loads(cpath.read_text(encoding="utf-8"))
        if not confirmed(cfg) and not a.check: stop(f'{cpath} is not confirmed. A person sets "confirmed": true and their name in confirmed_by; Claude never does.')
    write = not a.check and not drafted                                 # a draft run and a check run write no data

    plan = {e["file"]: e for e in cfg.get("inputs", [])}
    ipath = out / "logs/inputs.json"
    book = json.loads(ipath.read_text(encoding="utf-8")) if ipath.is_file() else {"version": 1, "inputs": []}
    known, issues, taken, written, rows_out = {r["path"]: r for r in book["inputs"]}, [], 0, 0, 0
    note = lambda where, what, sev, hint="": issues.append((where, "", what, sev, hint))
    for name in plan:
        if name not in found and not (raw / name).is_file(): note(name, "in the confirmed plan but not delivered", "blocker", "ask for the file")
    all_tables = [t["table"] for e in plan.values() for t in e.get("tables", []) if t.get("take", True) and e.get("take", True) and not e.get("reference")]
    for name, (e, kept, notes, records) in found.items():
        want, path, rec = plan.get(name), src if src.is_file() else src / name, known.get(f"data/raw/{name}")
        tables_of = {t["sheet"]: t for t in (want or e).get("tables", [])}
        if want is not None and want.get("take", True) is False:
            note(name, "left out by the confirmed plan", "minor"); continue
        ref = bool((want or e).get("reference"))                         # a reference file is kept and fingerprinted; no table is made
        if ref: kept, tables_of = {}, {}
        else:
            for sheet, what, sev, hint in notes: note(tables_of[sheet]["table"] if sheet in tables_of else name, what, sev, hint)
        clash = e["sha256"] != (rec or e)["sha256"] or ((raw / name).is_file() and sha256(raw / name) != e["sha256"])
        if want is None: bad = "not in the confirmed plan: left where it is"
        elif want.get("sha256") and want["sha256"] != e["sha256"]: bad = "the file changed after the plan was drafted"
        elif clash: bad = "a different file with this name is already in data/raw/: rename the new delivery, never overwrite"
        elif ref: bad = None
        elif e["format"] in UNREADABLE: continue                         # already noted as a blocker
        elif want["format"] != e["format"]: bad = f"the plan says {want['format']} but the content is {e['format']}"
        elif set(tables_of) != set(kept): bad = "its sheets differ from the confirmed plan"
        elif any(all_tables.count(t["table"]) > 1 for t in tables_of.values()): bad = "two tables in the plan share a name: rename one in the config"
        else: bad = None
        if bad:
            note(name, bad, "blocker", "put it right, or draft and confirm the plan again"); continue
        if write and not (raw / name).is_file():
            raw.mkdir(parents=True, exist_ok=True); shutil.copy2(path, raw / name)
        taken, tables = taken + 1, []
        for t in tables_of.values():
            if not t.get("take", True):
                note(t["table"], "sheet left out by the confirmed plan", "minor"); continue
            header, body, more = build(t["table"], kept[t["sheet"]], int(t["header_row"]))
            issues += [(tb, "", what, sev, hint) for tb, what, sev, hint in more]
            if t.get("expect_rows") is not None and t["expect_rows"] != len(body):
                note(t["table"], f"{len(body)} rows, but {t['expect_rows']} were expected", "blocker", "ask the sender which is right; change no data to match")
            put(work / f"{t['table']}.csv", csv_bytes(header, body), not write)
            written, rows_out = written + 1, rows_out + len(body)
            tables.append({"table": t["table"], "sheet": t["sheet"] or None, "header_row": int(t["header_row"]), "rows": len(body), "columns": len(header) - 1})
            print(f"{name}: table {t['table']}: header on row {t['header_row']}, {len(body)} rows, {len(header) - 1} columns")
        if not tables: print(f"{name}: kept as a reference file, no table")
        known[f"data/raw/{name}"] = {"path": f"data/raw/{name}", "bytes": path.stat().st_size, "sha256": e["sha256"], "rows": sum(t["rows"] for t in tables) if tables else records,
                                     "format": "document" if ref and e["format"] not in ("geojson", "json") else e["format"],
                                     "recorded": (rec or {}).get("recorded") or now(), "by": SKILL, "tables": tables}
    if write:
        put(ipath, (json.dumps({"version": 1, "inputs": sorted(known.values(), key=lambda r: r["path"])}, indent=1) + "\n").encode(), False)
        rpath = out / "logs/run.json"
        run = json.loads(rpath.read_text(encoding="utf-8")) if rpath.is_file() else {"version": 1, "started": now(), "params": {}, "plan": [], "stages": []}
        run["params"] = cfg.get("params", {})
        put(rpath, (json.dumps(run, indent=1) + "\n").encode(), False)
        # logs/issues.csv: this skill's open rows about these files are replaced; a row a person answered, or about another delivery, stays
        lpath = out / "logs/issues.csv"
        old = list(csv.DictReader(io.StringIO(lpath.read_text(encoding="utf-8"), newline=""))) if lpath.is_file() else []
        mine = {(r["table"], r["column"], r["issue"]): r for r in old if r["skill"] == SKILL}
        here = set(plan) | set(found) | {t["table"] for name in found for t in (plan.get(name) or found[name][0]).get("tables", [])}
        fresh = [mine.get((t, c, what)) or dict(zip(ISSUES, [now(), SKILL, t, "", c, what, sev, hint, "open"])) for t, c, what, sev, hint in issues]
        fresh += [r for r in mine.values() if (r["status"] != "open" or r["table"] not in here) and r not in fresh]
        put(lpath, csv_bytes(ISSUES, [[r[k] for k in ISSUES] for r in [r for r in old if r["skill"] != SKILL] + fresh]), False)
    for where, _, what, sev, _ in issues: print(f"{sev}: {where}: {what}")
    blockers = sum(i[3] == "blocker" for i in issues)
    print(f"\nfiles: {len(found)} found, {taken} {'taken in' if write else 'to take in'}, {len(found) - taken} refused or left out, {len(listed) - len(files)} lock or hidden file(s) ignored")
    print(f"tables: {written}, rows: {rows_out}")
    print(f"blockers: {blockers}, other notes: {len(issues) - blockers}" + ("" if write else " (nothing taken in yet)"))
    if drafted and not a.check: stop(f'no confirmed plan yet. A draft is in {cpath}: a person checks it and sets "confirmed": true and their name in confirmed_by, then run this again.')
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
