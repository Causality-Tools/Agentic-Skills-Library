#!/usr/bin/env python3
"""Sets up the project folders, fingerprints the inputs, and checks that nothing has changed since.

    python scripts/project_layout.py --out <project folder> [--in <inputs folder>] [--check]

--out    the project folder (created if missing)
--in     where the inputs are, inside the project (default: <out>/data/raw)
--check  change nothing: say what is missing, and whether inputs, recorded stage outputs and the tables promoted
         to data/ready/ are unchanged

It creates what is missing and never changes, moves or deletes a file that is already there. An input that
is already recorded is compared with its record, never re-recorded. Running it twice gives the same result.
Exit 0 done, 1 done with blockers (an input, a recorded output or a promoted table changed or is gone), 2 could not run.
"""
import argparse, csv, hashlib, io, json, os, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path

FOLDERS = ["data/raw", "data/work", "data/ready", "outputs", "config", "logs", "private"]
IGNORE = ["private/", "data/", "__pycache__/"]          # the data/ line may be removed once a person clears the data for the repository
LOGS = {"logs/changes.csv": "when,skill,table,_row,column,old,new,rule\n",
        "logs/issues.csv": "when,skill,table,_row,column,issue,severity,suggestion,status\n",
        "logs/decisions.md": "# Decisions and caveats\n\nOne dated line each: `- YYYY-MM-DD | decision or caveat | what | decided by whom`\n\n"}
KNOWN = {"data", "outputs", "config", "logs", "private", "scripts", "notebooks", "docs", "tests", "readme.md", "readme",
         "license", "notice", "claude.md", "agents.md", "requirements.txt", "pyproject.toml"}
SYNCED = ("dropbox", "onedrive", "google drive", "googledrive", "icloud", "mobile documents")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def data_rows(rows):
    """Rows below the header. The header is the first of the first 20 rows filled across half the table's width."""
    rows = [["" if c is None else str(c) for c in r] for r in rows]
    while rows and not any(c.strip() for c in rows[-1]): rows.pop()
    width = max((sum(c != "" for c in r) for r in rows[:200]), default=0)
    head = next((i for i, r in enumerate(rows[:20]) if width and sum(c != "" for c in r) >= max(1, (width + 1) // 2)), 0)
    return max(0, len(rows) - head - 1)


def describe(path):
    """(format, data rows) from the file's content, never from its extension. Rows are None where they cannot be counted."""
    with open(path, "rb") as f: head = f.read(65536)
    if not head: return "empty", 0
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        try:
            with zipfile.ZipFile(path) as z: names = z.namelist()
        except zipfile.BadZipFile: return "damaged", None
        if "xl/workbook.xml" not in names: return "zip", None
        try: from openpyxl import load_workbook
        except ImportError: return "xlsx", None             # counted when data-intake reads the workbook
        try: book = load_workbook(open(path, "rb"), read_only=True, data_only=True)   # a handle: the name's ending is not trusted
        except Exception: return "damaged", None
        return "xlsx", sum(data_rows(list(ws.iter_rows(values_only=True))) for ws in book.worksheets)
    if head[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1": return "xls", None
    if head[:4] == b"PAR1": return "parquet", None
    start = head.lstrip(b"\xef\xbb\xbf \t\r\n")[:1]
    if start in (b"{", b"["):
        try: doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except ValueError: return "json", None
        feats = doc.get("features") if isinstance(doc, dict) else None
        return ("geojson", len(feats)) if isinstance(feats, list) else ("json", len(doc) if isinstance(doc, list) else None)
    if start == b"<": return "markup", None
    utf16 = head[:2] in (b"\xff\xfe", b"\xfe\xff")
    if b"\x00" in head and not utf16: return "binary", None
    raw = Path(path).read_bytes()
    try: text = raw.decode("utf-16" if utf16 else "utf-8-sig")
    except UnicodeDecodeError: text = raw.decode("latin-1")
    first = next((line for line in text.splitlines() if line.strip()), "")
    sep = max(",;\t|", key=first.count)
    return ("tsv" if sep == "\t" else "csv"), data_rows(list(csv.reader(io.StringIO(text, newline=""), delimiter=sep)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--in", dest="src")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    src = Path(a.src).resolve() if a.src else out / "data/raw"
    if "/data/raw/" in out.as_posix() + "/": _stop("--out is the project folder, never a folder inside data/raw/")
    if out != src and out not in src.parents: _stop("--in must be inside the project folder. Use data-intake to bring files in from elsewhere.")
    if a.check and not out.is_dir(): _stop(f"no folder at {out}")
    rel = lambda p: Path(p).resolve().relative_to(out).as_posix()

    # 1. the layout
    missing = [d for d in FOLDERS if not (out / d).is_dir()] + [f for f in LOGS if not (out / f).is_file()]
    gi = out / ".gitignore"
    have = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    lines = [l for l in IGNORE if l not in [h.strip() for h in have]]
    if "private/" in lines: missing.append(".gitignore line private/")
    if not (out / "logs/run.json").is_file(): missing.append("logs/run.json")
    if not a.check:
        for d in FOLDERS: (out / d).mkdir(parents=True, exist_ok=True)
        os.chmod(out / "private", 0o700)                     # keys and lookups: the owner only
        for f, text in LOGS.items():
            if not (out / f).is_file(): (out / f).write_text(text, encoding="utf-8")
        if lines and not gi.is_file(): gi.write_text("\n".join(IGNORE) + "\n", encoding="utf-8")
        elif "private/" in lines: gi.write_text("\n".join(have + ["", "# added by data-project-layout"] + lines) + "\n", encoding="utf-8")
        if not (out / "logs/run.json").is_file():
            (out / "logs/run.json").write_text(json.dumps({"version": 1, "started": now(), "params": {}, "plan": [], "stages": []}, indent=1) + "\n", encoding="utf-8")

    # 2. the inputs: record new ones, compare recorded ones
    ipath = out / "logs/inputs.json"
    book = json.loads(ipath.read_text(encoding="utf-8")) if ipath.is_file() else {"version": 1, "inputs": []}
    known = {r["path"]: r for r in book["inputs"]}
    found = sorted(p for p in src.rglob("*") if p.is_file() and not p.name.startswith((".", "~$"))) if src.is_dir() else []
    new, changed, gone = [], [], [p for p in known if not (out / p).is_file()]
    for p in found:
        r, digest = known.get(rel(p)), sha256(p)
        if r is None:
            fmt, rows = describe(p)
            new.append({"path": rel(p), "bytes": p.stat().st_size, "sha256": digest, "rows": rows, "format": fmt, "recorded": now(), "by": "data-project-layout"})
        elif r["sha256"] != digest: changed.append(r["path"])
    if new and not a.check:
        book["inputs"] = sorted(book["inputs"] + new, key=lambda r: r["path"])
        ipath.write_text(json.dumps(book, indent=1) + "\n", encoding="utf-8")

    # 3. stage outputs recorded in logs/run.json: unchanged since the stage was recorded?
    rpath, moved, checked = out / "logs/run.json", [], 0
    run = json.loads(rpath.read_text(encoding="utf-8")) if rpath.is_file() else {}
    for st in run.get("stages", []):
        for p, digest in (st.get("outputs") or {}).items():
            checked += 1
            if not (out / p).is_file() or sha256(out / p) != digest: moved.append(f"{st.get('skill')}: {p}" + (" (its approval no longer holds)" if st.get("status") == "approved" else ""))
    ready = (run.get("ready") or {}).get("tables") or {}    # the tables data-pipeline promoted to data/ready/, as fingerprinted then
    stale = [p for p, digest in ready.items() if not (out / p).is_file() or sha256(out / p) != digest]

    # 4. what sits outside the layout
    stray = sorted(p.name for p in out.iterdir() if not p.name.startswith(".") and p.name.lower() not in KNOWN) if out.is_dir() else []
    synced = any(s in out.as_posix().lower() for s in SYNCED)

    for label, items in (("missing", missing if a.check else []), ("input changed since it was recorded", changed), ("input recorded but gone", gone),
                         ("stage output changed or gone", moved), ("promoted table changed or gone", stale), ("outside the layout", stray)):
        for x in items: print(f"{label}: {x}")
    if synced: print("warning: the project is inside a folder that syncs to a cloud service; copies of the data leave this machine")
    blockers = len(changed) + len(gone) + len(moved) + len(stale)
    print(f"\nlayout: {len(missing)} item(s) {'missing' if a.check else 'created'}")
    print(f"inputs: {len(found)} file(s) in {rel(src) if src != out else '.'}, {len(new)} {'not yet recorded' if a.check else 'newly recorded'}, {len(changed)} changed, {len(gone)} gone")
    print(f"stage outputs: {checked} checked, {len(moved)} changed or gone")
    print(f"ready tables: {len(ready)} fingerprinted, {len(stale)} changed or gone")
    print(f"outside the layout: {len(stray)} top-level item(s)")
    print(f"blockers: {blockers}" + (" (check only, nothing written)" if a.check else ""))
    sys.exit(1 if blockers else 0)


def _stop(message):
    print(f"could not run: {message}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
