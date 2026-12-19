#!/usr/bin/env python3
"""Checks the approved answer library: the index against the item files, approvals, review dates and repeats.

    python scripts/check_library.py --in evidence [--on YYYY-MM-DD] [--by YYYY-MM-DD] [--mark-expired]

--on            the date to judge review dates at (default: today)
--by            also list approved items that pass their review date before this date: give a bid's deadline
--mark-expired  the only write: sets status to expired, in index.csv and in the item's file, for each approved
                item whose review_by is before --on. Nothing is deleted and nothing else is changed.

It reads index.csv (id,title,kind,claim,source,owner,approved_on,review_by,status,file) and the header of each
item file, which repeats those fields and adds approved_by and permission. It reports: a file or an index line
without the other; fields that disagree; an approved item with no source, owner, approver or dates; a case study
or profile approved without a recorded permission; an approved item past its review date; two live items making
the same claim, or the same claim with different figures. It prints ids and field names, never a person's name.
Standard library only. Exit 0 no blockers, 1 blockers found, 2 could not run. Running twice gives the same result.
"""
import argparse, csv, datetime as dt, re, sys
from pathlib import Path

INDEX = ["id", "title", "kind", "claim", "source", "owner", "approved_on", "review_by", "status", "file"]
KINDS = ["answer", "case-study", "credential", "policy", "figure", "profile"]
STATUSES = ["draft", "approved", "expired", "withdrawn"]
SHARED = ["id", "title", "kind", "claim", "source", "owner", "approved_on", "review_by", "status"]
NEEDS_PERMISSION = ("case-study", "profile")
ID = re.compile(r"^E-[0-9]{3,}$")


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def day(text):
    try: return dt.date.fromisoformat(text)
    except ValueError: return None


def header(path):
    """The key: value lines between the first two --- lines of an item file."""
    lines = path.read_text(encoding="utf-8").split("\n")
    if not lines or lines[0].strip() != "---": return None
    out = {}
    for line in lines[1:]:
        if line.strip() == "---": return out
        key, sep, value = line.partition(":")
        if sep: out[key.strip()] = value.strip()
    return None


def words(claim): return re.findall(r"[a-z]+|[0-9]+(?:[.,:][0-9]+)*", claim.lower())


def mark_expired(folder, rows, on):
    marked = [r for r in rows if r["status"] == "approved" and day(r["review_by"]) and day(r["review_by"]) < on]
    for r in marked:
        r["status"] = "expired"
        path = folder / r["file"]
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            top, rule, rest = text.partition("\n---")
            path.write_text(re.sub(r"(?m)^status:.*$", "status: expired", top, count=1) + rule + rest, encoding="utf-8")
    if marked:
        with open(folder / "index.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(INDEX); w.writerows([r[k] for k in INDEX] for r in rows)
    print(f"marked expired: {len(marked)}" + (f" ({', '.join(r['id'] for r in marked)})" if marked else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--on"); ap.add_argument("--by"); ap.add_argument("--mark-expired", action="store_true")
    a = ap.parse_args()
    folder = Path(a.folder)
    if not (folder / "index.csv").is_file(): stop(f"{folder / 'index.csv'} is not there")
    on, by = (day(a.on) if a.on else dt.date.today()), (day(a.by) if a.by else None)
    if on is None or (a.by and by is None): stop("--on and --by must be dates, YYYY-MM-DD")
    with open(folder / "index.csv", newline="", encoding="utf-8-sig") as f: table = list(csv.reader(f))
    if not table or [c.strip() for c in table[0]] != INDEX: stop(f"index.csv must have exactly these columns, in this order: {','.join(INDEX)}")
    rows = [dict(zip(INDEX, [c.strip() for c in r] + [""] * len(INDEX))) for r in table[1:] if any(c.strip() for c in r)]
    if a.mark_expired: mark_expired(folder, rows, on)
    found = []
    add = lambda severity, where, what: found.append((severity, where, what))
    seen, live, clash = set(), [], set()
    for n, r in enumerate(rows, 2):
        at = r["id"] or f"index line {n}"
        if not ID.match(r["id"]): add("blocker", at, "id must look like E-001")
        elif r["id"] in seen: add("blocker", at, "id is used twice in the index")
        seen.add(r["id"])
        if r["kind"] not in KINDS: add("blocker", at, f"kind must be one of: {', '.join(KINDS)}")
        if r["status"] not in STATUSES: add("blocker", at, f"status must be one of: {', '.join(STATUSES)}")
        for k in ("title", "claim"):
            if not r[k]: add("blocker", at, f"no {k}")
        for k in ("approved_on", "review_by"):
            if r[k] and not day(r[k]): add("blocker", at, f"{k} is not a date, YYYY-MM-DD")
        path = folder / r["file"] if r["file"] else None
        head = header(path) if path and path.is_file() else None
        if not r["file"] or not path.is_file(): add("blocker", at, "its file is not there")
        elif head is None: add("blocker", at, "its file has no header between --- lines")
        else:
            differ = [k for k in SHARED if head.get(k, "") != r[k]]
            if differ: add("blocker", at, f"index and file disagree on: {', '.join(differ)}")
        if r["status"] == "approved":
            lacks = [k for k in ("source", "owner", "approved_on", "review_by") if not r[k]] + ([] if (head or {}).get("approved_by") else ["approved_by"])
            if lacks: add("blocker", at, f"approved without: {', '.join(lacks)}")
            if re.search(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", (head or {}).get("approved_by", ""), re.I):
                add("blocker", at, "approved_by is a test or stand-in, never a real approval")
            if r["kind"] in NEEDS_PERMISSION and (head or {}).get("permission", "").lower() in ("", "none", "no", "not needed"):
                add("blocker", at, f"a {r['kind']} approved without a recorded permission")
            review = day(r["review_by"])
            if review and review < on: add("blocker", at, f"past its review date ({r['review_by']}) and still marked approved: run --mark-expired")
            elif review and by and review < by: add("major", at, f"passes its review date ({r['review_by']}) before {by.isoformat()}")
            if day(r["approved_on"]) and day(r["approved_on"]) > on: add("major", at, "approved_on is in the future")
        if r["status"] in ("approved", "draft"): live.append(r)
    listed = {r["file"] for r in rows}
    for p in sorted(folder.glob("*.md")):
        if p.name not in listed and header(p) is not None: add("major", p.name, "an item file with no line in the index")
    for i, r in enumerate(live):
        for other in live[i + 1:]:
            a_words, b_words = words(r["claim"]), words(other["claim"])
            shape = lambda ws: [w if w[0].isalpha() else "#" for w in ws]
            if a_words and a_words == b_words: add("major", r["id"], f"makes the same claim as {other['id']}: keep one")
            elif len(a_words) >= 4 and "#" in shape(a_words) and shape(a_words) == shape(b_words):
                add("blocker", r["id"], f"makes the same claim as {other['id']} with different figures: a person settles which is right")
                clash.add(other["id"])
            elif r["title"] and r["title"].lower() == other["title"].lower(): add("major", r["id"], f"has the same title as {other['id']}")
    order = {"blocker": 0, "major": 1, "note": 2}
    for severity, where, what in sorted(found, key=lambda f: (order[f[0]], f[1])): print(f"{severity}: {where}: {what}")
    count = lambda s: sum(f[0] == s for f in found)
    print(f"\nitems: {len(rows)}; " + ", ".join(f"{s} {sum(r['status'] == s for r in rows)}" for s in STATUSES))
    blocked = {where for severity, where, _ in found if severity == "blocker"} | clash
    usable = sum(r["status"] == "approved" and r["id"] not in blocked for r in rows)
    print(f"judged at {on.isoformat()}" + (f", and against {by.isoformat()}" if by else "") + f"; approved with no blocker: {usable}")
    print(f"blockers: {count('blocker')}, major: {count('major')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
