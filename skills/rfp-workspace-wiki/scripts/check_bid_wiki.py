#!/usr/bin/env python3
"""Checks an RFP Workspace's wiki against the buyer's documents and against itself. Reads only; writes nothing.

    python3 -I scripts/check_bid_wiki.py --in <wiki clone> [--workspace .] [--received <folder>]
                                         [--matrix <matrix.csv>] [--tz <IANA zone name>] [--limit-kb 30]

--workspace  the RFP Workspace folder (default: the current folder). A path in a code span is read from here.
--received   the buyer's documents as received (default: <workspace>/received). A ref is <file>#<place>.
--matrix     the bid's matrix.csv, where the workspace keeps one (rfp-intake): the register must agree with it.
--tz         the IANA name of the buyer's stated zone: each ISO time on Timeline must carry its offset that day.
--limit-kb   the page size limit (default 30).

Pages are found by name in any folder (Received-Documents, Requirements, Compliance-Matrix, Answers, Timeline,
Clarifications, Pricing-Notes, Team, Submission-Checklist) and their tables read by header, as the page set gives.
Checks: every page is in the index; sizes; links lead to pages; no email, phone number, home path or network
address (page and line only, never the text); no template text; every received document listed and unchanged;
register ids, refs and mandatory values; clauses with must, shall and the like that no page cites; one compliance
row per requirement; every answer pointed at exists; each Timeline wording is in its source and its ISO date and
time agree with it; a deadline on another page is on the Timeline; a clarification that changes a requirement is
named on its row; a figure on Pricing-Notes is approved, by a name, on a date.
Not checked: that a row says what its clause says, that an answer still meets a changed requirement, that an
approval was given. Those are read. Exit 0 no blockers, 1 blockers found, 2 could not run.
"""
import argparse, csv, datetime as dt, hashlib, re, sys
from pathlib import Path
from urllib.parse import unquote

ROLES = ["home", "received-documents", "requirements", "compliance-matrix", "answers", "timeline", "clarifications",
         "pricing-notes", "decisions", "team", "submission-checklist", "lessons"]
MANDATORY, STATUS, COMPLY = {"pass-fail", "yes", "no"}, {"open", "drafted", "gap", "approved", "withdrawn"}, {"", "comply", "partly", "do-not"}
BINDING = re.compile(r"\b(must|shall|is required to|are required to|will be rejected|pass/fail|pass-fail|at least|minimum|no later than)\b", re.I)
CLAUSE = re.compile(r"^\s*(?:[#>*-]+\s*)?\**(\d+(?:\.\d+)+)\**\.?\s+(\S.*)$")
LINK = re.compile(r"\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
CODE = re.compile(r"`([^`\n]+)`")
PRIVATE = [("an email address", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
           ("a phone number", re.compile(r"(?<![\w/:.+-])(?:\+\d{1,3}[ .-]?|\(0\d{1,5}\)[ .-]?|0)\d{1,5}(?:[ .-]?\d{2,6}){1,4}(?![\w/:-])")),
           ("a home folder path", re.compile("/" + "Users" + r"/\w|/home/\w|[A-Za-z]:\\" + "Users")),
           ("a network address", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"))]
LEFT = re.compile(r"<(?!/?(?:br|a|b|i|u|p|sup|sub|img|details|summary)\b)[A-Za-z][^<>\n]{0,80}>|\b(?:TODO|TBD|FIXME)\b")
MONTH = "january february march april may june july august september october november december".split()
DATE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTH) + r")\s+(\d{4})\b|\b(" + "|".join(MONTH)
                  + r")\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b|\b(\d{4})-(\d{2})-(\d{2})\b", re.I)
TIME = re.compile(r"\b(\d{1,2})[:.](\d{2})\b|\b(noon|midday)\b", re.I)
ISO = re.compile(r"(\d{4}-\d{2}-\d{2})(?:T(\d{2}:\d{2})(?::\d{2})?(Z|[+-]\d{2}:\d{2})?)?")
DEADLINE = re.compile(r"\b(deadline|due|closes?|no later than|submi(?:t|ssion))\b", re.I)
MONEY = re.compile(r"[£$€]\s?\d|\b\d[\d,.]*\s?(?:GBP|EUR|USD)\b")
FINAL = re.compile(r"\b(final|agreed|fixed|confirmed)\b", re.I)


def stop(why): print(f"could not run: {why}"); sys.exit(2)
def norm(s): return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", s.replace("\u2013", "-").replace("\u2014", "-"))).strip().lower()
def stem(name): return unquote(Path(name.split("#")[0]).name).removesuffix(".md").replace(" ", "-").lower()
def ids(cell): return [t.rstrip(".") for t in re.split(r"[;,\s]+", re.sub(r"[`*]", "", cell)) if re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", t) and re.search(r"\d", t)]


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def tables(text):
    """Every Markdown table on a page: (lower-case header, [(line, {column: cell})])."""
    lines, out, i = text.split("\n"), [], 0
    cells = lambda l: [c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head, rows, j = [c.lower() for c in cells(lines[i])], [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                c = cells(lines[j]); rows.append((j + 1, dict(zip(head, c + [""] * len(head))))); j += 1
            out.append((head, rows)); i = j
        else: i += 1
    return out


def table(text, *need):
    for head, rows in tables(text or ""):
        if all(n in head for n in need): return rows
    return None


def dates(text):
    out = []
    for m in DATE.finditer(text):
        g = m.groups()
        try:
            if g[0]: out.append(dt.date(int(g[2]), MONTH.index(g[1].lower()) + 1, int(g[0])))
            elif g[3]: out.append(dt.date(int(g[5]), MONTH.index(g[3].lower()) + 1, int(g[4])))
            else: out.append(dt.date(int(g[6]), int(g[7]), int(g[8])))
        except ValueError: pass
    return out


def first_time(text):
    m = TIME.search(re.sub(r"\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b", " ", text))
    return None if not m else "12:00" if m.group(3) else f"{int(m.group(1)):02d}:{m.group(2)}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="wiki", required=True); ap.add_argument("--workspace", default=".")
    ap.add_argument("--received"); ap.add_argument("--matrix"); ap.add_argument("--tz"); ap.add_argument("--limit-kb", type=float, default=30)
    a = ap.parse_args()
    root, ws = Path(a.wiki).resolve(), Path(a.workspace).resolve()
    rec = Path(a.received).resolve() if a.received else ws / "received"
    if not root.is_dir(): stop(f"{a.wiki} is not a folder")
    if not rec.is_dir(): stop(f"{rec} is not a folder: say where the buyer's documents are with --received")
    zone = None
    if a.tz:
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo(a.tz)
        except Exception: stop(f"the time zone {a.tz} is not known on this computer")
    every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
    content = [p for p in every if not p.name.startswith("_")]
    if not content: stop("no pages in the wiki folder")
    text = {p: p.read_text(encoding="utf-8", errors="replace") for p in every}
    pages = {stem(p.name): p for p in content}
    page = {r: text.get(pages.get(r)) for r in ROLES}
    found = []
    def add(sev, where, what): found.append((sev, where, what))
    rel = lambda p: p.relative_to(root).as_posix()
    at = lambda r, line: f"{rel(pages[r])}:{line}"
    received = {p.relative_to(rec).as_posix(): p for p in sorted(rec.rglob("*")) if p.is_file() and not p.name.startswith(".")}
    for r in ("received-documents", "requirements", "compliance-matrix", "answers", "timeline", "clarifications", "pricing-notes", "team"):
        if r not in pages: add("note", r, "no such page: its checks were skipped")

    # the index, sizes, links, privacy, template text
    orders = list(root.rglob(".order"))
    if orders:
        for folder in sorted({p.parent for p in content}):
            o = folder / ".order"
            listed = [x.strip() for x in o.read_text(encoding="utf-8").split("\n") if x.strip()] if o.is_file() else []
            for p in content:
                if p.parent == folder and p.stem not in listed: add("blocker", rel(p), f"not in {rel(o) if o.is_file() else 'a .order file'}")
            for n in listed:
                if not (folder / f"{n}.md").is_file(): add("blocker", rel(o), f"index entry with no page: {n}")
    else:
        side = text.get(root / "_Sidebar.md")
        if side is None: add("blocker", "_Sidebar.md", "the wiki has no index")
        else:
            listed = {stem(m.group(2)) for m in LINK.finditer(side)} | {stem(m.group(1)) for m in WIKILINK.finditer(side)}
            for p in content:
                if stem(p.name) not in listed and stem(p.name) != "home": add("blocker", rel(p), "not in _Sidebar.md")
            for s in listed - set(pages): add("blocker", "_Sidebar.md", f"index entry with no page: {s}")
    for p in every:
        t, plain = text[p], CODE.sub(lambda m: " " * len(m.group(0)), re.sub(r"(?ms)^```.*?^```", lambda m: "\n" * m.group(0).count("\n"), text[p]))
        if len(t.encode()) > a.limit_kb * 1024: add("blocker", rel(p), f"{len(t.encode()) / 1024:.1f} KB, over {a.limit_kb:g} KB")
        elif len(t.encode()) > a.limit_kb * 1024 * 0.8: add("note", rel(p), "within a fifth of the size limit")
        for n, line in enumerate(t.split("\n"), 1):
            for what, rx in PRIVATE:
                for m in rx.finditer(line):
                    if what != "a phone number" or 9 <= len(re.sub(r"\D", "", m.group(0))) <= 15: add("blocker", f"{rel(p)}:{n}", f"{what} (not repeated here)")
        for n, line in enumerate(plain.split("\n"), 1):
            if LEFT.search(line): add("major", f"{rel(p)}:{n}", "template text or TODO left in")
            for m in LINK.finditer(line):
                tg = m.group(2)
                if re.match(r"[a-z][a-z0-9+.-]*:", tg, re.I) or tg.startswith("#"): continue
                if Path(tg.split("#")[0]).suffix not in ("", ".md"):
                    if not any((b / unquote(tg.split("#")[0]).lstrip("/")).is_file() for b in (root, p.parent)): add("blocker", f"{rel(p)}:{n}", f"link to a file that is not there: {tg}")
                elif stem(tg) not in pages: add("blocker", f"{rel(p)}:{n}", f"link to a page that is not there: {tg}")

    # received documents
    rows = table(page["received-documents"], "file", "sha-256")
    if rows is not None:
        listed = set()
        for n, r in rows:
            f = re.sub(r"[`*]", "", r["file"]).strip(); listed.add(f)
            if f not in received: add("blocker", at("received-documents", n), f"{f} is not in the received folder")
            elif (r.get("bytes") and r["bytes"].replace(",", "") != str(received[f].stat().st_size)) or (r["sha-256"] and r["sha-256"].strip("`") != sha(received[f])):
                add("blocker", at("received-documents", n), f"{f} has changed since it was listed: stop and ask")
        for f, p in received.items():
            if f not in listed: add("blocker", "received-documents", f"{f} is not listed (bytes {p.stat().st_size}, sha-256 {sha(p)})")

    # the register, and clauses nothing cites
    reg = {}
    for n, r in table(page["requirements"], "id", "source", "mandatory") or []:
        i, w = r["id"].strip("`* "), at("requirements", n)
        if i in reg: add("blocker", w, f"{i} is listed twice")
        reg[i] = dict(r, _line=n)
        if r["mandatory"].strip("`* ").lower() not in MANDATORY: add("blocker", w, f"{i}: mandatory must be pass-fail, yes or no")
        refs = [x.strip(" `") for x in r["source"].split(";") if x.strip(" `")]
        if not refs: add("blocker", w, f"{i}: no source")
        for x in refs:
            if "#" not in x or x.split("#")[0] not in received: add("major", w, f"{i}: source {x} is not <received file>#<place>")
    cites = " ".join(page[r] or "" for r in ("requirements", "timeline", "submission-checklist"))
    for f, p in received.items():
        if p.suffix.lower() not in (".md", ".txt"): add("note", f"received/{f}", "not text: read it in full by eye for requirements"); continue
        cur, body = None, {}
        for line in p.read_text(encoding="utf-8", errors="replace").split("\n"):
            m = CLAUSE.match(line)
            if m: cur = m.group(1); body[cur] = m.group(2)
            elif not line.strip() or line.lstrip().startswith("#"): cur = None
            elif cur: body[cur] += " " + line.strip()
        places = {x.rstrip(".") for x in re.findall(re.escape(f) + r"#([\w.()-]+)", cites)}
        for c, words in body.items():
            if BINDING.search(words) and not any(x == c or x.startswith(c + "(") or x.startswith(c + ".") for x in places):
                add("major", f"received/{f}#{c}", "says must, shall or the like, and no register, timeline or checklist row cites it")

    # compliance matrix and answers
    def where(cell):
        """The places a cell points at: wiki pages by link, workspace files by code span or bare path."""
        out = [("page:" + stem(m.group(2)), stem(m.group(2)) in pages) for m in LINK.finditer(cell)]
        bare = LINK.sub("", cell)
        for s in CODE.findall(bare) + re.findall(r"(?<!`)\b[\w./-]+/[\w.-]+\.\w{1,5}\b(?!`)", CODE.sub("", bare)):
            out.append(("file:" + s.strip(), (ws / s.strip()).is_file()))
        return out
    known = set()
    for n, r in table(page["answers"], "answer", "covers") or []:
        for k, ok in where(r["answer"]):
            known.add(k)
            if not ok: add("blocker", at("answers", n), f"the answer {k[5:]} is not there")
        for i in ids(r["covers"]):
            if i not in reg: add("major", at("answers", n), f"covers {i}, which is not in the register")
    comp = {}
    for n, r in table(page["compliance-matrix"], "id", "answered in", "status") or []:
        i, w, st = r["id"].strip("`* "), at("compliance-matrix", n), r["status"].strip("`* ").lower()
        if i in comp: add("blocker", w, f"{i} has two rows")
        comp[i] = st
        if i not in reg: add("blocker", w, f"{i} is not in the register")
        if st not in STATUS: add("blocker", w, f"{i}: status must be one of {', '.join(sorted(STATUS))}")
        if r.get("compliance", "").strip("`* ").lower() not in COMPLY: add("major", w, f"{i}: compliance must be comply, partly, do-not or blank")
        places = where(r["answered in"])
        for k, ok in places:
            if not ok: add("blocker", w, f"{i} points at {k[5:]}, which is not there")
            elif k not in known: add("major", w, f"{i}: {k[5:]} is not on the Answers page")
        if st in ("drafted", "approved") and not places: add("blocker", w, f"{i} is {st} and points at no answer")
    if page["compliance-matrix"] is not None:
        for i in reg:
            if i not in comp: add("blocker", at("requirements", reg[i]["_line"]), f"{i} has no row on the Compliance-Matrix")

    # clarifications
    clar = {}
    for n, r in table(page["clarifications"], "id", "changes") or []:
        clar[r["id"].strip("`* ")] = (n, ids(r["changes"]))
    for c, (n, ch) in clar.items():
        for i in ch:
            if i in reg and c not in ids(reg[i].get("changed by", "")): add("blocker", at("clarifications", n), f"{c} changes {i}, and the register row does not say so")
    for i, r in reg.items():
        for c in ids(r.get("changed by", "")):
            if c not in clar: add("blocker", at("requirements", r["_line"]), f"{i} names {c}, which is not on the Clarifications page")

    # timeline: wording in its source, ISO agreeing with it
    def source_text(ref):
        m = LINK.search(ref)
        f = (m.group(2) if m else ref).split("#")[0].strip(" `")
        for p in (received.get(f), ws / f if f else None, pages.get(stem(f)) if f else None):
            if p is not None and p.is_file() and p.suffix.lower() in (".md", ".txt", ".csv"): return p.read_text(encoding="utf-8", errors="replace")
        return None
    known_dates = set()
    for n, r in table(page["timeline"], "what", "as written", "source") or []:
        w, said = at("timeline", n), r["as written"]
        iso = ISO.search(next((v for k, v in r.items() if k.startswith("iso")), ""))
        if iso: known_dates.add(dt.date.fromisoformat(iso.group(1)))
        if not said.strip(): add("blocker", w, "no wording copied from the source"); continue
        srcs = [s for s in (source_text(x) for x in r["source"].split(";")) if s is not None]
        if not srcs: add("major", w, "its source cannot be read here: compare it by eye")
        elif not any(norm(said) in norm(s) for s in srcs): add("blocker", w, "this wording is not in its source: copy the source's words")
        d, t = dates(said), first_time(said)
        if not iso: add("major", w, "no ISO date"); continue
        if d and d[0] != dt.date.fromisoformat(iso.group(1)): add("blocker", w, f"the ISO date {iso.group(1)} is not the date written")
        if t and iso.group(2) != t: add("blocker", w, f"the ISO time {iso.group(2) or 'none'} is not the time written ({t})")
        if iso.group(2) and not iso.group(3): add("major", w, "an ISO time with no offset")
        if zone and iso.group(2) and iso.group(3):
            off = dt.datetime.fromisoformat(f"{iso.group(1)}T{iso.group(2)}").replace(tzinfo=zone).strftime("%z")
            if iso.group(3).replace(":", "").replace("Z", "+0000") != off: add("blocker", w, f"offset {iso.group(3)} is not the buyer's zone on that day ({off[:3]}:{off[3:]})")
    for r in ("home", "requirements", "compliance-matrix", "answers", "pricing-notes", "team", "submission-checklist"):
        for n, line in enumerate((page[r] or "").split("\n"), 1):
            if DEADLINE.search(line) and page["timeline"] is not None:
                for d in dates(line):
                    if d not in known_dates: add("blocker", at(r, n), f"a deadline, {d.isoformat()}, that is not on the Timeline")

    # pricing: only approved figures, approved by a name on a date
    rows = table(page["pricing-notes"], "figure", "status")
    for n, r in rows or []:
        w = at("pricing-notes", n)
        if re.search(r"\d", r["figure"]) and r["status"].strip("`* ").lower() != "approved": add("blocker", w, "a figure shown that is not approved")
        if r["status"].strip("`* ").lower() == "approved" and not (r.get("approved by", "").strip(" -") and r.get("approved on", "").strip(" -")): add("blocker", w, "approved, with no name or no date")
    for n, line in enumerate((page["pricing-notes"] or "").split("\n"), 1):
        if not line.lstrip().startswith("|") and MONEY.search(line) and FINAL.search(line): add("blocker", at("pricing-notes", n), "a figure called final or agreed outside the table")
    for r in ("home", "compliance-matrix", "answers", "team", "timeline", "submission-checklist"):
        for n, line in enumerate((page[r] or "").split("\n"), 1):
            if MONEY.search(line): add("major", at(r, n), "a price or cost off the Pricing-Notes page")
    for head, _ in tables(page["team"] or ""):
        extra = [h for h in head if h not in ("name", "role", "responsible for")]
        if extra: add("major", rel(pages["team"]), f"columns beyond name, role and responsibility: {', '.join(extra)}")

    # the bid's matrix.csv, where there is one
    if a.matrix:
        try:
            with open(a.matrix, newline="", encoding="utf-8-sig") as f: m = {r["id"]: r for r in csv.DictReader(f) if r["status"] is not None and r["mandatory"] is not None}
        except (OSError, KeyError): stop(f"{a.matrix} cannot be read as a matrix with id, mandatory and status columns")
        for i in set(m) - set(reg): add("blocker", "requirements", f"{i} is in matrix.csv and not in the register")
        for i in set(reg) - set(m): add("blocker", "requirements", f"{i} is in the register and not in matrix.csv")
        for i in set(m) & set(reg):
            if m[i]["mandatory"] != reg[i]["mandatory"].strip("`* ").lower(): add("blocker", at("requirements", reg[i]["_line"]), f"{i}: mandatory differs from matrix.csv")
            if (m[i]["status"] == "withdrawn") != (comp.get(i) == "withdrawn"): add("blocker", at("requirements", reg[i]["_line"]), f"{i}: withdrawn in only one of matrix.csv and the Compliance-Matrix")

    order = {"blocker": 0, "major": 1, "note": 2}
    for sev, where_, what in sorted(found, key=lambda x: order[x[0]]): print(f"{sev}: {where_}: {what}")
    count = lambda s: sum(x[0] == s for x in found)
    print(f"\nwiki: {len(content)} page(s), {'azure' if orders else 'github'}; received: {len(received)} file(s); "
          f"register: {len(reg)} row(s), {sum(r['mandatory'].strip('`* ').lower() != 'no' for r in reg.values())} mandatory; "
          f"compliance rows: {len(comp)}; clarifications: {len(clar)}")
    print(f"blockers: {count('blocker')}, major: {count('major')}, notes: {count('note')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
