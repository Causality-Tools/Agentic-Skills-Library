#!/usr/bin/env python3
"""Checks a bid's requirements matrix and proves the buyer's documents are unchanged.

    python scripts/check_matrix.py --in bids/<bid> [--record] [--on YYYY-MM-DD] [--evidence evidence]

--record  the only write: adds a line to <bid>/received.csv (file,bytes,sha256,recorded_on) for each file in
          received/ that is not listed yet. A line already there is never changed, and nothing is written
          inside received/. Run it once when documents arrive, and again when the buyer sends more.
--on      the date written by --record (default: today)
--evidence  the answer library (default: evidence/ in the project folder, two levels above the bid). If its
          index.csv is there, an E- id in the matrix that is not in it is reported.

Without --record it reads only. With it, it records and then checks as usual. It checks matrix.csv: the 13 columns in order; ids present, unique and safe as
file names; every row has a ref, text and kind; ref is <file in received/>#<place>; mandatory is yes, no or
pass-fail; weight is a number; limit is "<number> words|pages|characters"; a mandatory row has an owner; status
and answer_file are well formed. And received/: every file is recorded and still has the size and SHA-256 it
was recorded with, none is missing, and each is referred to by at least one row.
Standard library only. Exit 0 no blockers, 1 blockers found, 2 could not run. Running twice gives the same result.
"""
import argparse, csv, datetime as dt, hashlib, re, sys
from pathlib import Path

COLUMNS = ["id", "section", "ref", "text", "kind", "mandatory", "weight", "limit", "owner", "status", "answer_file", "evidence", "notes"]
KINDS = ["question", "requirement", "form", "attachment", "pricing", "declaration"]
MANDATORY = ["yes", "no", "pass-fail"]
STATUSES = ["open", "drafted", "gap", "approved", "withdrawn"]
RECEIVED = ["file", "bytes", "sha256", "recorded_on"]
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
LIMIT = re.compile(r"^[1-9][0-9]* (words|pages|characters)$")
EVIDENCE = re.compile(r"^[ES]-[0-9]+(;[ES]-[0-9]+)*$")


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def read_csv(path, columns):
    with open(path, newline="", encoding="utf-8-sig") as f: rows = list(csv.reader(f))
    if not rows or [c.strip() for c in rows[0]] != columns: stop(f"{path.name} must have exactly these columns, in this order: {','.join(columns)}")
    return [dict(zip(columns, [c.strip() for c in r] + [""] * len(columns)), _line=i) for i, r in enumerate(rows[1:], 2) if any(c.strip() for c in r)]


def check_received(bid, record, on, add):
    """Returns the names in received/. Adds findings through add(severity, where, what)."""
    folder, listing = bid / "received", bid / "received.csv"
    if not folder.is_dir(): stop(f"{folder} is not there: put the buyer's documents in it first")
    here = {p.relative_to(folder).as_posix(): p for p in sorted(folder.rglob("*")) if p.is_file() and not p.name.startswith((".", "~$"))}
    known = {r["file"]: r for r in read_csv(listing, RECEIVED)} if listing.is_file() else {}
    new = [n for n in here if n not in known]
    if record and new:
        fresh = not listing.is_file()
        with open(listing, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            if fresh: w.writerow(RECEIVED)
            for n in new:
                known[n] = dict(file=n, bytes=str(here[n].stat().st_size), sha256=sha256(here[n]), recorded_on=on)
                w.writerow([known[n][k] for k in RECEIVED])
        print(f"recorded {len(new)} new file(s) in {listing.name}")
    if not known: add("blocker", "received.csv", "no fingerprints recorded: run with --record when the documents arrive")
    for n in here:
        if n not in known: add("blocker", f"received/{n}", "not recorded: record it with --record, or take it out if it is not the buyer's")
        elif str(here[n].stat().st_size) != known[n]["bytes"] or sha256(here[n]) != known[n]["sha256"]:
            add("blocker", f"received/{n}", "changed since it was recorded: restore the buyer's original")
    for n in known:
        if n not in here: add("blocker", f"received/{n}", "recorded but no longer there")
    return list(here)


def check_rows(rows, files, items, add):
    seen, cited = {}, set()
    for r in rows:
        at = f"row {r['_line']}" + (f" ({r['id']})" if r["id"] else "")
        live = r["status"] != "withdrawn"
        if not r["id"]: add("blocker", at, "no id")
        elif not ID.match(r["id"]): add("blocker", at, "id is not safe as a file name: letters, digits, dot, hyphen, underscore")
        elif r["id"].lower() in seen: add("blocker", at, f"id is also on row {seen[r['id'].lower()]}")
        else: seen[r["id"].lower()] = r["_line"]
        if not r["text"]: add("blocker", at, "no text: copy the buyer's words")
        if not r["ref"]: add("blocker", at, "no ref: where in the buyer's documents this comes from")
        else:
            name = r["ref"].split("#")[0].strip()
            cited.add(name)
            if "#" not in r["ref"] or not r["ref"].split("#", 1)[1].strip(): add("major", at, "ref has no place after #: give the clause, page, sheet or cell")
            if name not in files: add("major", at, "ref does not start with the name of a file in received/")
        if r["kind"] not in KINDS: add("blocker", at, f"kind must be one of: {', '.join(KINDS)}")
        if r["mandatory"] not in MANDATORY: add("blocker", at, f"mandatory must be one of: {', '.join(MANDATORY)}")
        if r["weight"]:
            try: bad = float(r["weight"]) < 0
            except ValueError: bad = True
            if bad: add("blocker", at, "weight is not a number: put the buyer's figure only, and the unit in notes")
        if r["limit"] and not LIMIT.match(r["limit"]): add("blocker", at, 'limit must be a number and a unit, such as "300 words", "2 pages" or "2000 characters"')
        if live and r["mandatory"] in ("yes", "pass-fail") and not r["owner"]: add("blocker", at, "mandatory, and no owner")
        if r["status"] not in STATUSES: add("blocker", at, f"status must be one of: {', '.join(STATUSES)}")
        if r["answer_file"] and r["answer_file"] != f"answers/{r['id']}.md": add("major", at, "answer_file should be answers/<id>.md")
        if r["evidence"] and not EVIDENCE.match(r["evidence"].replace(" ", "")): add("major", at, "evidence should be ids such as E-004;S-01, separated by ;")
        elif items is not None:
            for e in r["evidence"].replace(" ", "").split(";"):
                if e.startswith("E-") and e not in items: add("major", at, f"evidence {e} is not in the library's index")
    for name in files:
        if name not in cited: add("note", f"received/{name}", "no row comes from this document: was it read in full?")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="bid", required=True); ap.add_argument("--record", action="store_true"); ap.add_argument("--on", default=None); ap.add_argument("--evidence")
    a = ap.parse_args()
    bid = Path(a.bid)
    if not bid.is_dir(): stop(f"{bid} is not a folder")
    try: on = (dt.date.fromisoformat(a.on) if a.on else dt.date.today()).isoformat()
    except ValueError: stop("--on must be a date, YYYY-MM-DD")
    found = []
    add = lambda severity, where, what: found.append((severity, where, what))
    files = check_received(bid, a.record, on, add)
    matrix = bid / "matrix.csv"
    rows = None
    if matrix.is_file():
        rows = read_csv(matrix, COLUMNS)
        index = (Path(a.evidence) if a.evidence else bid.resolve().parent.parent / "evidence") / "index.csv"
        items = None
        if index.is_file():
            with open(index, newline="", encoding="utf-8-sig") as f: items = {r[0].strip() for r in csv.reader(f) if r}
        check_rows(rows, files, items, add)
    elif not a.record: stop(f"{matrix} is not there")
    order = {"blocker": 0, "major": 1, "note": 2}
    for severity, where, what in sorted(found, key=lambda f: order[f[0]]): print(f"{severity}: {where}: {what}")
    count = lambda s: sum(f[0] == s for f in found)
    print(f"\nreceived: {len(files)} file(s)")
    if rows is None: print("matrix: not written yet")
    else:
        live = [r for r in rows if r["status"] != "withdrawn"]
        kinds = ", ".join(f"{k} {sum(r['kind'] == k for r in live)}" for k in KINDS if any(r["kind"] == k for r in live))
        print(f"matrix: {len(rows)} row(s), {len(rows) - len(live)} withdrawn; {kinds or 'no kinds'}")
        print(f"mandatory: {sum(r['mandatory'] == 'pass-fail' for r in live)} pass-fail, {sum(r['mandatory'] == 'yes' for r in live)} yes; "
              f"with a limit: {sum(bool(r['limit']) for r in live)}; with a weight: {sum(bool(r['weight']) for r in live)}; no owner: {sum(not r['owner'] for r in live)}")
    print(f"blockers: {count('blocker')}, major: {count('major')}, notes: {count('note')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
