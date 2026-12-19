#!/usr/bin/env python3
"""The mechanical part of a bid review: the matrix against the answers, the evidence and the attachments.

    python scripts/check_answers.py --in bids/<bid> [--evidence evidence] [--on YYYY-MM-DD] [--names <file>] [--out bids/<bid>/review]

--evidence  the answer library (default: evidence/ in the project folder, two levels above the bid)
--on        the date to judge evidence at (default: today). Give the submission deadline: proof must hold then.
--names     a text file of names that must not appear in the answers, one a line: other buyers, earlier bids
--out       also write the findings to <out>/check.csv (id,severity,issue,detail). Never inside received/.

It reads only. For each row of matrix.csv that is not withdrawn it checks answers/<id>.md: there is an answer, and
the row is not still open or a gap;
the words or characters under "## Answer" are within the limit (markers such as [E-004] are not counted, headings
and tables are); a requirement or pass-fail row states comply, partly or do-not; every [E-...] marker is an item
that exists, is approved, names its approver (never a test or stand-in) and is inside its review date; every [S-...] marker is in
supplied/index.csv; the matrix's evidence column matches the markers; a paragraph with a figure has a marker;
no placeholder text or listed name is left in; each file under attach is there and is not a buyer's file
unchanged; a declaration or form is signed, and not by a test or stand-in.
It also checks received/ against received.csv and lists answer files that have no row.
It cannot count pages, read an attachment or judge an answer: those are the reviewer's.
Standard library only. Exit 0 no blockers, 1 blockers found, 2 could not run. Running twice gives the same result.
"""
import argparse, csv, datetime as dt, hashlib, re, sys
from pathlib import Path

COLUMNS = ["id", "section", "ref", "text", "kind", "mandatory", "weight", "limit", "owner", "status", "answer_file", "evidence", "notes"]
MARKER = re.compile(r"\[([ES]-[0-9]+)\]")
STANDIN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
PLACEHOLDER = re.compile(r"\bTBC\b|\bTBD\b|\bTODO\b|\bXX+\b|\?\?\?|\{\{|lorem ipsum|to be confirmed|\[insert[^\]]*\]|\[[^\]]*\b(?:name|date|client|customer|buyer|number)\b[^\]]*\]|<[^<>\n]{1,40}>", re.I)
COMPLIANCE = ["comply", "partly", "do-not"]
NEEDS_FILE, NEEDS_SIGNATURE = ("attachment", "form", "pricing"), ("declaration", "form")


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def table(path, columns=None):
    with open(path, newline="", encoding="utf-8-sig") as f: rows = list(csv.reader(f))
    head = [c.strip() for c in rows[0]] if rows else []
    if columns and head != columns: stop(f"{path.name} must have exactly these columns, in this order: {','.join(columns)}")
    return [dict(zip(head, [c.strip() for c in r] + [""] * len(head))) for r in rows[1:] if any(c.strip() for c in r)]


def parts(path):
    """(header fields, the text under '## Answer') of an answer or item file."""
    text = path.read_text(encoding="utf-8")
    head, body = {}, text
    if text.startswith("---"):
        top, _, body = text[3:].partition("\n---")
        for line in top.split("\n"):
            key, sep, value = line.partition(":")
            if sep: head[key.strip()] = value.strip()
    m = re.search(r"(?ms)^## Answer[^\n]*\n(.*?)(?=^## |\Z)", body)
    return head, (m.group(1).strip() if m else "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="bid", required=True); ap.add_argument("--evidence"); ap.add_argument("--on"); ap.add_argument("--names"); ap.add_argument("--out")
    a = ap.parse_args()
    bid = Path(a.bid).resolve()
    if not (bid / "matrix.csv").is_file(): stop(f"{bid / 'matrix.csv'} is not there")
    library = Path(a.evidence).resolve() if a.evidence else bid.parent.parent / "evidence"
    if not (library / "index.csv").is_file(): stop(f"{library / 'index.csv'} is not there: give --evidence")
    try: on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    except ValueError: stop("--on must be a date, YYYY-MM-DD")
    out = Path(a.out).resolve() if a.out else None
    if out and (bid / "received" == out or bid / "received" in out.parents): stop("refusing to write inside received/")
    names = []
    if a.names:
        if not Path(a.names).is_file(): stop(f"{a.names} is not there")
        names = [n.strip() for n in Path(a.names).read_text(encoding="utf-8").split("\n") if n.strip()]
    rows = [r for r in table(bid / "matrix.csv", COLUMNS) if r["status"] != "withdrawn"]
    items = {r["id"]: r for r in table(library / "index.csv")}
    supplied = {r["id"]: r for r in table(bid / "supplied/index.csv")} if (bid / "supplied/index.csv").is_file() else {}
    found = []
    add = lambda severity, where, issue, detail="": found.append((severity, where, issue, detail))

    def check_marker(row_id, m):
        if m.startswith("S-"):
            if m not in supplied: add("blocker", row_id, "cites a supplied document that is not in supplied/index.csv", m)
            elif not (bid / "supplied" / supplied[m].get("file", "")).is_file(): add("blocker", row_id, "cites a supplied document whose file is not there", m)
            return
        item = items.get(m)
        if item is None: return add("blocker", row_id, "cites evidence that is not in the library", m)
        if item["status"] != "approved": return add("blocker", row_id, f"cites evidence that is {item['status'] or 'without a status'}", m)
        try: late = dt.date.fromisoformat(item["review_by"]) < on
        except ValueError: late = True
        if late: add("blocker", row_id, f"cites evidence past its review date at {on.isoformat()}", f"{m} review_by {item['review_by'] or 'blank'}")
        path = library / item.get("file", "")
        who = parts(path)[0].get("approved_by", "") if path.is_file() else ""
        if not who: add("blocker", row_id, "cites evidence with no approver recorded", m)
        elif STANDIN.search(who): add("blocker", row_id, "cites evidence approved by a test or stand-in, never a real approval", f"{m} {who}")

    received = bid / "received"
    blank = {sha256(p) for p in received.rglob("*") if p.is_file()} if received.is_dir() else set()
    answered = 0
    for r in rows:
        i, must = r["id"], r["mandatory"] in ("yes", "pass-fail")
        path = bid / "answers" / f"{i}.md"
        head, answer = parts(path) if path.is_file() else ({}, "")
        attach = [x.strip() for x in head.get("attach", "").split(";") if x.strip()]
        for x in attach:
            if not (bid / x).is_file() or (bid / x).stat().st_size == 0: add("blocker", i, "an attachment is not there or is empty", x)
            elif sha256(bid / x) in blank: add("blocker", i, "an attachment is the buyer's own file, unchanged: not filled in", x)
        waiting = {"open": "not drafted yet", "gap": "a gap is still open"}.get(r["status"], "")
        if not answer and not attach:
            add("blocker" if must else "major", i, "no answer" if path.is_file() else "no answer file", waiting); continue
        answered += 1
        if waiting: add("blocker" if must else "major", i, waiting)
        if r["kind"] in NEEDS_FILE and not attach: add("blocker" if must else "major", i, f"nothing is attached to this {r['kind']} row")
        if head.get("id", i) != i: add("major", i, "the answer file's id is not this row's", head.get("id", ""))
        plain = MARKER.sub("", answer)
        unit = r["limit"].split(" ")[-1] if r["limit"] else ""
        if unit in ("words", "characters"):
            size, limit = (len(plain.split()) if unit == "words" else len(" ".join(plain.split()))), int(r["limit"].split(" ")[0])
            if size > limit: add("blocker", i, f"over the limit by {size - limit} {unit}", f"{size} of {limit}")
            elif size > 0.95 * limit: add("note", i, "within 5% of the limit: the buyer's own count decides", f"{size} of {limit}")
        elif unit == "pages": add("note", i, "page limit not measured: check the file by eye", r["limit"])
        state = head.get("compliance", "")
        if r["kind"] == "requirement" or r["mandatory"] == "pass-fail":
            if state not in COMPLIANCE: add("blocker", i, "no clear compliance statement: comply, partly or do-not", state)
            elif state == "do-not" and must: add("blocker", i, "mandatory, and the answer does not comply")
            elif state == "partly" and must: add("blocker" if r["mandatory"] == "pass-fail" else "major", i, "mandatory, and the answer complies only in part")
        markers = sorted(set(MARKER.findall(answer)))
        for m in markers: check_marker(i, m)
        listed = sorted(set(x for x in r["evidence"].replace(" ", "").split(";") if x))
        if listed != markers: add("major", i, "the matrix's evidence column and the answer's markers differ", f"matrix {';'.join(listed) or 'none'} / answer {';'.join(markers) or 'none'}")
        if r["kind"] in ("question", "requirement") and answer:
            bare = [p for p in re.split(r"\n\s*\n", answer) if re.search(r"[0-9]", MARKER.sub("", p)) and not MARKER.search(p)]
            if not markers: add("major", i, "no evidence is cited at all")
            elif bare: add("major", i, "a paragraph holds a figure and no evidence marker", f"{len(bare)} paragraph(s)")
        for m in sorted(set(x.group(0).lower() for x in PLACEHOLDER.finditer(plain))): add("blocker", i, "placeholder text left in", m)
        for n in names:
            if n.lower() in plain.lower(): add("blocker", i, "a listed name is in the answer", n)
        if r["kind"] in NEEDS_SIGNATURE and not head.get("signed_by"): add("blocker", i, "awaits a person's signature")
        elif r["kind"] in NEEDS_SIGNATURE and STANDIN.search(head["signed_by"]): add("blocker", i, "signed by a test or stand-in, never a real signature", head["signed_by"])
    known = {r["id"] for r in table(bid / "matrix.csv", COLUMNS)}
    for p in sorted((bid / "answers").glob("*.md")) if (bid / "answers").is_dir() else []:
        if p.stem not in known: add("major", p.stem, "an answer file with no row in the matrix")
    recorded = table(bid / "received.csv") if (bid / "received.csv").is_file() else []
    if not recorded: add("major", "received", "no fingerprints in received.csv: the buyer's documents cannot be shown unchanged")
    for r in recorded:
        p = bid / "received" / r["file"]
        if not p.is_file() or sha256(p) != r["sha256"]: add("blocker", "received", "a buyer's document changed or is gone", r["file"])

    order, place = {"blocker": 0, "major": 1, "note": 2}, {r["id"]: n for n, r in enumerate(rows)}
    found.sort(key=lambda f: (order[f[0]], place.get(f[1], len(rows)), f[1], f[2], f[3]))
    for severity, where, issue, detail in found: print(f"{severity}: {where}: {issue}" + (f" ({detail})" if detail else ""))
    if out:
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "check.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "severity", "issue", "detail"]); w.writerows([where, severity, issue, detail] for severity, where, issue, detail in found)
    count = lambda s: sum(f[0] == s for f in found)
    has = lambda word: len({f[1] for f in found if word in f[2]})
    print(f"\nrows: {len(rows)}, answered: {answered}, approved by their owner: {sum(r['status'] == 'approved' for r in rows)}; judged at {on.isoformat()}")
    print(f"rows over a limit: {has('over the limit')}, with an evidence problem: {has('cites')}, with placeholder text: {has('placeholder')}, awaiting a signature: {has('signature')}")
    print(f"names searched for: {len(names)}" + ("" if names else " (no --names list: other buyers' names were not looked for)"))
    print(f"blockers: {count('blocker')}, major: {count('major')}, notes: {count('note')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
