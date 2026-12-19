"""Checks a draft launch announcement against the claims register before a person approves it. Reads only.

Run: python scripts/check_announcement.py --in <announcement.md> --register <wiki>/Claims-and-Proof.md
         [--notes <release notes>] [--withheld private/withheld-customers.txt] [--out <folder>] [--today YYYY-MM-DD]

The draft opens with a field table (field | value): release, audience, available from, publish on, approver, approved;
then '## The change' (one sentence) and one '## Version: <channel> (limit <n> words|characters)' section a channel.
  fields      every field present; 'available from' and 'publish on' are dates; publish on is not before
              available from (FAIL); 'approved' blank (NOTE: not to be published yet)
  claims      every id [C-001] used is in the register, with claim, proof, source, a named approver (never the
              assistant, never a 'TEST' or 'STAND-IN' entry), a date and a 'review by' date not passed on the
              publish date or today, whichever is later
  wording     a superlative or comparison ('fastest', 'best', 'the only', 'better than', 'unlike' ...) with no
              claim id in the same sentence (FAIL); 'always' or 'never' with none (NOTE)
  figure      a percentage, a multiple, money, a length of time or a number over 999 with no claim id in the sentence
  quotation   quoted words ("..." or a '>' line) with no claim id in the same block, or whose ids' register rows
              name no permission id (P-001) in their source or proof
  slipped     with --notes: a sentence that names a feature the notes list under a heading such as 'Moved to a
              later release' or 'Not in this release', without saying it is not in it (no 'not', 'later', 'planned')
  length      each version within its limit, counted without the claim ids, which come out before publishing
  dates       a date written in a version that is neither 'available from' nor 'publish on' (NOTE: check its source)
  placeholder {{...}}, TODO, TBD, TBC, [MISSING ...] left anywhere;  withheld  a name on the withheld list, anywhere
Code spans are not read. --out writes announcement_check.csv (section,line,level,check,problem). Exit 0 pass, 1 a
check failed, 2 could not run.
"""
import argparse, csv, datetime, pathlib, re, sys

CLAIM = re.compile(r"\bC-\d{3,}\b")
COLS = ["id", "claim", "proof", "source", "approved by", "date"]
EMPTY = {"", "-", "?", "tbc", "tbd", "todo", "pending", "n/a", "none", "draft"}
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
PERM = re.compile(r"\bP-\d+\b")
OUT_HEAD = re.compile(r"later release|not in this release|moved|deferred|postponed|removed|withdrawn", re.I)
STOPWORDS = {"for", "in", "on", "of", "with", "to", "from", "the", "and", "is", "now"}
NOT_SHIPPED = re.compile(r"\bnot\b|n't\b|\blater\b|\bplanned\b|\bfuture\b|\bno longer\b", re.I)
NOT_A_PERSON = {"claude", "claude code", "assistant", "the assistant", "ai", "model", "agent", "auto"}
STRONG = [r"best", r"the only", r"only one", r"guarantee[ds]?", r"100\s?(?:%|per ?cent)", r"the most", r"the first",
          r"(?:fast|cheap|easi|simpl|saf|quick|strong|great|small|light|smart)est", r"(?:market|industry|world)[- ]leading",
          r"the leading", r"number one", r"#1", r"world[- ]class", r"unbeatable", r"unrivall?ed", r"unmatched",
          r"unique(?:ly)?", r"perfect(?:ly)?", r"revolutionary", r"game[- ]chang\w+", r"unlimited", r"zero[- ]\w+",
          r"(?:better|faster|cheaper|easier|quicker|simpler|safer) than", r"unlike", r"outperforms?", r"beats?",
          r"more than (?:anything|ever|any other)", r"most[- ](?:requested|asked[- ]for|popular|wanted|loved)"]
SOFT = re.compile(r"(?<!\w)(?:always|never)(?!\w)", re.I)
FIGURE = re.compile(r"\d(?:[\d,.]*\d)?\s?(?:%|per ?cent\b)|(?<![\w.])\d+(?:\.\d+)?\s?(?:x|times)\b|[£$€]\s?\d|\b\d{1,3}(?:,\d{3})+\b"
                    r"|(?<![\w.-])\d+(?:\.\d+)?\s(?:working )?(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b", re.I)
LEFT = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\bTBC\b|\[MISSING[^\]]*\]|\[(?:source|proof) needed\]", re.I)
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE = re.compile(rf"\b\d{{4}}-\d{{2}}-\d{{2}}\b|\b\d{{1,2}}(?:st|nd|rd|th)? (?:{MONTHS}),? \d{{4}}\b|\b(?:{MONTHS}) \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}\b", re.I)
HEAD = re.compile(r"^##\s+Version:\s*(.+?)\s*\(limit\s+(\d+)\s+(words?|char\w*)\)\s*$", re.I)


def cells(line):
    return [c.replace("`", "").strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(md):
    """Each markdown table as (first line number, header, [(line, cells)])."""
    lines, out, i = md.split("\n"), [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, j = [h.lower().strip("*_ ") for h in cells(lines[i])], [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append((j + 1, cells(lines[j]) + [""] * len(head))); j += 1
            out.append((i + 1, head, rows)); i = j
        else:
            i += 1
    return out


def as_date(v, strict=True):
    """A date written YYYY-MM-DD; unless strict, also '17 February 2027' or 'February 17, 2027'. None otherwise."""
    v = v.strip() if strict else re.sub(r"(?<=\d)(?:st|nd|rd|th)\b|,", "", v.strip())
    for f in ("%Y-%m-%d",) if strict else ("%Y-%m-%d", "%d %B %Y", "%B %d %Y"):
        try:
            return datetime.datetime.strptime(v[:10] if f[1] == "Y" else v, f).date()
        except ValueError:
            pass
    return None


def squash(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def sentences(text):
    text = re.sub(r"\"[^\"]*\"|“[^”]*”", lambda m: re.sub(r"(?<=[.!?])\s+", "\x01", m.group(0)), text)
    parts = re.split(r"(?<=[.!?])\s+(?=[^a-z\s])", text)
    for i in range(1, len(parts)):
        lead = re.match(r"(?:\[?C-\d{3,}\]?[\s,;]*)+", parts[i])
        if lead:
            parts[i - 1] += " " + lead.group(0)
    return [s.replace("\x01", " ") for s in parts]


def slipped(notes):
    """Short names of what the release notes list as not in this release: a bold name, or a list item's first words."""
    out, on = [], False
    for line in notes.split("\n"):
        if line.startswith("#"):
            on = bool(OUT_HEAD.search(line))
        elif on and re.match(r"\s*[-*+]\s+", line):
            m = re.search(r"\*\*(.+?)\*\*", line) or re.match(r"\s*[-*+]\s+([^.:(]+)", line)
            words = squash(m.group(1)).split()
            cut = next((i for i, w in enumerate(words) if i and w in STOPWORDS), len(words))
            out.append(" ".join(words[:cut]))
    return [f" {x} " for x in out if x]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--register", required=True)
    for k in ("--withheld", "--notes", "--out", "--today"):
        ap.add_argument(k)
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    try:
        md = pathlib.Path(a.src).read_text(encoding="utf-8")
        reg = pathlib.Path(a.register).read_text(encoding="utf-8")
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
        held = [f" {squash(w)} " for w in pathlib.Path(a.withheld).read_text(encoding="utf-8").split("\n") if len(squash(w)) >= 3] if a.withheld else []
        moved = slipped(pathlib.Path(a.notes).read_text(encoding="utf-8")) if a.notes else None
        regtab = next(((h, r) for _, h, r in tables(reg) if "id" in h and "claim" in h), None)
        if regtab is None or any(c not in regtab[0] for c in COLS):
            raise ValueError("the register has no table with the columns " + ", ".join(COLS))
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    found = []
    say = lambda sec, line, level, check, what: found.append((sec, line, level, check, what))

    # fields
    plain = re.sub(r"`[^`\n]+`", lambda m: " " * len(m.group(0)), md)
    fields = next(({r[0].lower(): r[1] for _, r in rows} for _, head, rows in tables(plain) if head[:2] == ["field", "value"]), {})
    for f in ("release", "audience", "available from", "publish on", "approver", "approved"):
        if f not in fields:
            say("fields", 0, "FAIL", "fields", f"no '{f}' field")
    avail, pub = as_date(fields.get("available from", "")), as_date(fields.get("publish on", ""))
    for f, d in (("available from", avail), ("publish on", pub)):
        if f in fields and d is None:
            say("fields", 0, "FAIL", "fields", f"'{f}' is not a date written YYYY-MM-DD")
    if avail and pub and pub < avail:
        say("fields", 0, "FAIL", "dates", f"publish on {pub} is before available from {avail}: it would announce what readers cannot have yet")
    if fields.get("approved", "x").lower() in EMPTY:
        say("fields", 0, "NOTE", "approval", "not approved: nothing may be published until the approver says yes")
    judge = max(today, pub) if pub else today
    if moved is None:
        say("fields", 0, "NOTE", "slipped", "no --notes: check by eye that nothing the release notes moved out is announced")
    # the register
    head, rows = regtab
    register, perm = {}, {}
    for _, r in rows:
        row = dict(zip(head, r))
        cid = row["id"].strip("[]* ")
        lack = [c for c in COLS[1:] if row[c].lower() in EMPTY]
        if row["approved by"].lower() in NOT_A_PERSON or STAND_IN.search(row["approved by"]):
            lack.append("approved by (a named person, never the assistant or a test stand-in)")
        when, review = as_date(row["date"]), as_date(row.get("review by", ""))
        if "date" not in lack and (when is None or when > today):
            lack.append("date (missing, malformed or in the future)")
        if review is None:
            lack.append("review by (blank or malformed: ask the approver for a date)")
        elif review < judge:
            lack.append(f"review (its 'review by' date {review} has passed by {judge})")
        register[cid], perm[cid] = lack, bool(PERM.search(row["source"] + " " + row["proof"]))
    # sections
    sec, body = None, {}
    for n, line in enumerate(plain.split("\n"), 1):
        m = HEAD.match(line)
        if m:
            sec = m.group(1)
            body[sec] = ((int(m.group(2)), "words" if m.group(3).lower().startswith("word") else "characters"), [])
        elif line.startswith("## "):
            sec = "The change" if line[3:].strip().lower() == "the change" else None
            body.update({sec: (None, [])} if sec else {})
        elif sec:
            body[sec][1].append((n, line))
    if not any(k != "The change" for k in body):
        say("versions", 0, "FAIL", "length", "no section headed '## Version: <channel> (limit <n> words|characters)'")
    if "The change" not in body:
        say("The change", 0, "FAIL", "fields", "no '## The change' section with the one thing that changed for the reader")
    strong = re.compile(r"(?<!\w)(?:" + "|".join(STRONG) + r")(?!\w)", re.I)
    for name, (lim, lines) in body.items():
        for n, line in lines:
            for cid in CLAIM.findall(line):
                if cid not in register:
                    say(name, n, "FAIL", "claims", f"{cid} is not in the register")
                elif register[cid]:
                    say(name, n, "FAIL", "claims", f"{cid} lacks: {', '.join(register[cid])}")
        blocks, cur = [], None
        for n, line in lines:
            s = line.strip()
            if not s:
                cur = None
            elif cur and not re.match(r"[-*+>]|\d+[.)]\s", s):
                cur[1] += " " + s
            else:
                cur = [n, s]; blocks.append(cur)
        for n, text in blocks:
            t = re.sub(r"[*_]", "", text)
            if (t.startswith(">") or re.search(r"\"[^\"]{12,}\"|“[^”]{12,}”", t)) and not CLAIM.search(t):
                say(name, n, "FAIL", "quotation", "quoted words with no claim id")
            elif (t.startswith(">") or re.search(r"\"[^\"]{12,}\"|“[^”]{12,}”", t)) and not any(perm.get(c) for c in CLAIM.findall(t)):
                say(name, n, "FAIL", "quotation", "quoted words whose claim rows name no permission id (P-001)")
            for s in sentences(t.lstrip("> ")):
                hit = [m.strip() for m in moved or [] if m in f" {squash(s)} "]
                if hit and not NOT_SHIPPED.search(s):
                    say(name, n, "FAIL", "slipped", f"names '{hit[0]}', which the release notes say is not in this release")
                if CLAIM.search(s):
                    continue
                hits = sorted({m.group(0).lower() for m in strong.finditer(s)})
                if hits:
                    say(name, n, "FAIL", "wording", "superlative or comparison with no claim id: " + ", ".join(hits))
                if FIGURE.search(strong.sub(" ", s)):
                    say(name, n, "FAIL", "figure", "a figure with no claim id in the sentence")
                if SOFT.search(s):
                    say(name, n, "NOTE", "wording", "'always' or 'never' with no claim id: check it is not a promise")
            for d in DATE.findall(t):
                iso = as_date(d, strict=False)
                if iso not in (avail, pub):
                    say(name, n, "NOTE", "dates", f"a date ({d}) that is neither 'available from' nor 'publish on': check its source")
        if lim:
            text = CLAIM.sub("", " ".join(l for _, l in lines)).replace("[]", "").replace("[ ]", "")
            text = re.sub(r"\s+", " ", text).strip()
            size = len(text.split()) if lim[1] == "words" else len(text)
            if size > lim[0]:
                say(name, lines[0][0] if lines else 0, "FAIL", "length", f"{size} {lim[1]}, over its limit of {lim[0]}")

    for n, line in enumerate(md.split("\n"), 1):
        if LEFT.search(line):
            say("file", n, "FAIL", "placeholder", "a placeholder left in")
        if any(w in f" {squash(line)} " for w in held):
            say("file", n, "FAIL", "withheld", "names a customer on the withheld list")

    for row in found:
        print(f"{row[2]}: {row[0]}{':' + str(row[1]) if row[1] else ''}: {row[3]}: {row[4]}")
    if a.out:
        pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
        with open(pathlib.Path(a.out) / "announcement_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh, lineterminator="\n").writerows([("section", "line", "level", "check", "problem")] + found)
    fails, notes = sum(f[2] == "FAIL" for f in found), sum(f[2] == "NOTE" for f in found)
    used = {c for _, (_, ls) in body.items() for _, l in ls for c in CLAIM.findall(l)}
    print(f"{len(body)} sections, {len(used)} claim ids used, {fails} FAIL, {notes} NOTE")
    print("A person still reads every sentence against its register row: this sees ids and trigger words only.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
