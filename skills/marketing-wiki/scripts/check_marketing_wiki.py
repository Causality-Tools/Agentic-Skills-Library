"""Checks a marketing wiki against its claims register, the page Claims-and-Proof. Reads only.

Run: python scripts/check_marketing_wiki.py --in <wiki clone> [--config <file>] [--out <folder>] [--today YYYY-MM-DD]

Works out the kind of wiki from the clone: 'github' (flat pages, _Sidebar.md) or 'azure' (folders, .order files).
The register is the first table on Claims-and-Proof with the columns: id, claim, proof, source, approved by, date
(and, if the team keeps one, review by). A claim id looks like C-001 and is written on a page as [C-001].
  claims        every id used on a page is in the register, with a claim, proof, source, approver and date;
                no id twice in the register; no date in the future; no 'review by' date passed (FAIL where used)
  unused        a register entry no page uses (NOTE)
  index         github: every page is linked from _Sidebar.md (Home.md if there is no sidebar)
                azure: every page is listed in its folder's .order
  wording       a superlative or absolute ('best', 'the only', 'Only ...', 'guaranteed', '100%' ...) with no claim
                id in the same sentence (FAIL); 'always' or 'never' with none (NOTE)
  figure        a percentage, a multiple, money, a length of time or a number over 999 with no claim id in the sentence
  quotation     a block of quoted words (lines starting '>') with no claim id in it; a block that opens with a
                label and a colon ('Status: ...', 'Permission: ...') or '[!NOTE]' is a note, not a quotation
  placeholder   {{...}}, TODO, TBD, TBC, [MISSING ...], [source needed] left in a page
  withheld      a name from the private list of customers who may not be named, however it is punctuated or
                cased, in any page, link or file path (counts and lines, never the text)
Words inside code spans and code blocks are not read, so a page may list the words to avoid in `code`.
A sentence that opens a paragraph or list item with the label 'Aim:' is counted and not read as a claim.

--config (JSON, all optional): {"kind": "github|azure", "register": "Claims-and-Proof",
  "extra_words": ["seamless"], "allow_phrases": ["best practice"], "withheld": "private/<one name per line>"}
--out writes claims_check.csv (page,line,level,check,problem); it may not be inside the wiki.
Exit 0 pass, 1 a check failed, 2 could not run.
"""
import argparse, csv, datetime, json, pathlib, re, sys
from urllib.parse import unquote

COLS = ["id", "claim", "proof", "source", "approved by", "date"]
CLAIM = re.compile(r"\bC-\d{3,}\b")
EMPTY = {"", "-", "--", "?", "tbc", "tbd", "todo", "pending", "n/a", "na", "none", "unknown", "draft"}
NOT_A_PERSON = {"claude", "claude code", "assistant", "the assistant", "ai", "ai assistant", "chatbot", "model", "agent", "self", "auto"}
STRONG = [r"best", r"the only", r"only one", r"guarantee[ds]?", r"100\s?(?:%|per ?cent)", r"the most",
          r"(?:fast|cheap|easi|simpl|saf|quick|strong|great)est", r"(?:market|industry|world)[- ]leading", r"the leading",
          r"number one", r"no\. ?1", r"#1", r"world[- ]class", r"unbeatable", r"unrivall?ed", r"unmatched", r"unparalleled",
          r"unique(?:ly)?", r"perfect(?:ly)?", r"flawless(?:ly)?", r"fool[- ]?proof", r"unlimited", r"every time",
          r"zero[- ](?:risk|downtime|errors?|effort)", r"risk[- ]free", r"error[- ]free", r"revolutionary"]
SOFT = re.compile(r"(?<!\w)(?:always|never)(?!\w)", re.I)
FIGURE = re.compile(r"\d(?:[\d,.]*\d)?\s?(?:%|per ?cent\b)|(?<![\w.])\d+(?:\.\d+)?\s?(?:x|times)\b|[£$€]\s?\d|\b\d{1,3}(?:,\d{3})+\b"
                    r"|(?<![\w.-])\d+(?:\.\d+)?\s(?:working )?(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b", re.I)
LEFT = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\bTBC\b|\[MISSING[^\]]*\]|\[(?:source|citation|proof) needed\]|lorem ipsum", re.I)
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?[^)]*\)|\[\[([^\]]+)\]\]")
SPECIAL = {"_Sidebar.md", "_Footer.md", "_Header.md"}


def strip_code(md, spans=True):
    """The page with comments, code blocks and (unless spans is False) code spans blanked, line numbers kept."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    md = re.sub(r"<!--.*?-->|```.*?```|~~~.*?~~~", blank, md, flags=re.S)
    return re.sub(r"`[^`\n]+`", blank, md) if spans else md


def cells(line):
    return [c.replace("`", "").strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_register(md):
    """(rows, problem). rows: (line number, {column: value}) from the first table that has an id and a claim column."""
    lines, i = md.split("\n"), 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head = [re.sub(r"[*_`]", "", h).lower() for h in cells(lines[i])]
            if "id" in head and "claim" in head:
                lack = [c for c in COLS if c not in head]
                if lack:
                    return [], "the register table lacks the column(s): " + ", ".join(lack)
                rows, j = [], i + 2
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    rows.append((j + 1, dict(zip(head, cells(lines[j]) + [""] * len(head)))))
                    j += 1
                return rows, None
        i += 1
    return [], "no table with the columns id, claim, proof, source, approved by, date"


def as_date(v):
    try:
        return datetime.date.fromisoformat(v.strip())
    except ValueError:
        return None


def blocks(md):
    """(first line number, kind, text) for each heading, paragraph, list item, table row and quoted block."""
    out, cur = [], None
    for n, l in enumerate(md.split("\n"), 1):
        s = l.strip()
        kind = ("blank" if not s else "quote" if s.startswith(">") else "row" if s.startswith("|") else "head" if s.startswith("#")
                else "item" if re.match(r"(?:[-*+]|\d+[.)])\s+", s) else "para")
        if kind == "blank" or (kind == "row" and re.fullmatch(r"[\s:|-]+", s)):
            cur = None
        elif cur and (kind == "para" and cur[1] in ("para", "item") or kind == "quote" and cur[1] == "quote"):
            cur[2] += " " + s.lstrip("> ")
        else:
            cur = [n, kind, s.lstrip("> ") if kind == "quote" else s]
            out.append(cur)
    return out


def sentences(text):
    """The sentences of a block. Words inside quotation marks stay together; an id after a full stop counts for the sentence before."""
    text = re.sub(r"\"[^\"]*\"|“[^”]*”", lambda m: re.sub(r"(?<=[.!?])\s+", "\x01", m.group(0)), text)
    parts = re.split(r"(?<=[.!?])\s+(?=[^a-z\s])", text)
    for i in range(1, len(parts)):
        lead = re.match(r"(?:\[?C-\d{3,}\]?[\s,;]*)+", parts[i])
        if lead:
            parts[i - 1] += " " + lead.group(0)
    return [s.replace("\x01", " ") for s in parts]


def squash(s):
    """Lower case, with every run of other characters as one space: 'Name-and-Name' reads as 'name and name'."""
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def page_key(target):
    t = unquote(target.split("#")[0].split("|")[-1].strip())
    return pathlib.PurePosixPath(t).name.removesuffix(".md").replace(" ", "-").lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--config")
    ap.add_argument("--out")
    ap.add_argument("--today", help="the date to judge 'date' and 'review by' against (default: today)")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    root = pathlib.Path(a.src).resolve()
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
        held = [f" {squash(w)} " for w in pathlib.Path(cfg["withheld"]).read_text(encoding="utf-8").split("\n") if len(squash(w)) >= 3] if cfg.get("withheld") else []
        if not root.is_dir():
            raise OSError(f"not a folder: {root}")
        if a.out and (pathlib.Path(a.out).resolve() == root or root in pathlib.Path(a.out).resolve().parents):
            raise OSError("--out is inside the wiki: choose a folder outside it")
        every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
        name = cfg.get("register", "Claims-and-Proof")
        reg_page = next((p for p in every if p.stem.lower() == name.lower()), None)
        if reg_page is None:
            raise OSError(f"no register page {name}.md in the wiki")
        text = {p: p.read_text(encoding="utf-8", errors="replace") for p in every}
        rows, problem = read_register(strip_code(text[reg_page], spans=False))
        if problem:
            raise OSError(f"{name}.md: {problem}")
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    kind = cfg.get("kind") or ("azure" if any(root.rglob(".order")) or (root / ".attachments").is_dir() else "github")
    pages = [p for p in every if p.name not in SPECIAL]
    found = []
    say = lambda page, line, level, check, what: found.append((str(page.relative_to(root)), line, level, check, what))

    # the register: one entry per id, and what each entry lacks
    register, lacks = {}, {}
    for line, r in rows:
        cid = r["id"].strip("[]* ")
        if not CLAIM.fullmatch(cid) or cid in register:
            say(reg_page, line, "FAIL", "claims", f"{cid} is in the register twice" if cid in register else "a register row has no id of the form C-001")
            continue
        register[cid] = line
        lack = [c for c in COLS[1:] if r[c].lower() in EMPTY]
        if r["approved by"].lower() in NOT_A_PERSON:
            lack.append("approved by (a named person, never the assistant)")
        elif re.search(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", r["approved by"], re.I):
            lack.append("approved by (a test or stand-in approval is never a real one)")
        when = as_date(r["date"])
        if "date" not in lack and when is None:
            lack.append("date (write it as YYYY-MM-DD)")
        elif when and when > today:
            lack.append("date (it is in the future)")
        review = as_date(r.get("review by", ""))
        if review and review < today:
            lack.append("review (its 'review by' date has passed)")
        lacks[cid] = lack

    # where each id is used, and what each page says without one
    words = STRONG + [re.escape(w) for w in cfg.get("extra_words", [])]
    strong = re.compile(r"(?<!\w)(?:" + "|".join(words) + r")(?!\w)|^\W*only\b", re.I)
    allow = re.compile("|".join(re.escape(x) for x in cfg.get("allow_phrases", [])) or r"(?!x)x", re.I)
    used, aims = set(), 0
    for p in pages:
        if p == reg_page:
            continue
        md = strip_code(text[p])
        seen = {}
        for n, l in enumerate(md.split("\n"), 1):
            for cid in CLAIM.findall(l):
                seen.setdefault(cid, n)
        for cid, n in sorted(seen.items()):
            used.add(cid)
            if cid not in register:
                say(p, n, "FAIL", "claims", f"{cid} is not in the register")
            elif lacks[cid]:
                say(p, n, "FAIL", "claims", f"{cid} is used here but its register entry lacks: {', '.join(lacks[cid])}")
        for n, kind_, body in blocks(md):
            plain = re.sub(r"[*_]", "", body)
            note = kind_ == "quote" and re.match(r"\[!|[A-Za-z][A-Za-z ]{0,24}:\s", plain) and not re.search(r"[\"“]", plain)
            if kind_ == "quote" and not note and not CLAIM.search(body):
                say(p, n, "FAIL", "quotation", "quoted words with no claim id")
            parts = sentences(plain) if kind_ != "quote" or note else [plain]
            if re.match(r"[\s\-+\d.)|]*aim\s*:", plain, re.I):
                aims, parts = aims + 1, parts[1:]            # the labelled sentence only; the rest is read as usual
            for s in parts:
                if CLAIM.search(s):
                    continue
                s = allow.sub(" ", s)
                hits = sorted({m.group(0).lower() for m in strong.finditer(s)})
                if hits:
                    say(p, n, "FAIL", "wording", "superlative or absolute with no claim id in the sentence: " + ", ".join(hits))
                if FIGURE.search(strong.sub(" ", s)):
                    say(p, n, "FAIL", "figure", "a figure with no claim id in the sentence")
                if SOFT.search(s):
                    say(p, n, "NOTE", "wording", "'always' or 'never' with no claim id in the sentence: check it is not a promise")
    for cid, line in sorted(register.items()):
        if cid not in used:
            say(reg_page, line, "NOTE", "unused", f"{cid} is not used on any page" + (f", and lacks: {', '.join(lacks[cid])}" if lacks[cid] else ""))

    # the index
    if kind == "azure":
        for p in pages:
            order = p.parent / ".order"
            listed = [x.strip() for x in order.read_text(encoding="utf-8").split("\n")] if order.is_file() else []
            if p.stem not in listed:
                say(p, 0, "FAIL", "index", f"not listed in {order.relative_to(root)}")
    else:
        index = root / "_Sidebar.md" if (root / "_Sidebar.md").is_file() else root / "Home.md"
        linked = {page_key(m.group(1) or m.group(2)) for m in LINK.finditer(strip_code(text.get(index, "")))}
        if index not in text:
            say(reg_page, 0, "FAIL", "index", "the wiki has no _Sidebar.md and no Home.md to index its pages")
        for p in pages:
            if index in text and p != index and p.name != "Home.md" and p.stem.lower() not in linked:
                say(p, 0, "FAIL", "index", f"not in the index ({index.name})")

    # leftovers, and names that may not appear
    for p in every:
        lines = text[p].split("\n")
        at = [n for n, l in enumerate(strip_code(text[p]).split("\n"), 1) if LEFT.search(l)]
        if at:
            say(p, at[0], "FAIL", "placeholder", f"{len(at)} line(s) with a placeholder left in, at {', '.join(map(str, at[:8]))}")
        at = [n for n, l in enumerate(lines, 1) if any(w in f" {squash(l)} " for w in held)]
        if at:
            say(p, at[0], "FAIL", "withheld", f"{len(at)} line(s) name a customer on the withheld list, at {', '.join(map(str, at[:8]))}")

    found.sort()
    for page, line, level, check, what in found:
        print(f"{level}: {page}{':' + str(line) if line else ''}: {check}: {what}")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "claims_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "line", "level", "check", "problem")] + found)
    fails, notes = sum(f[2] == "FAIL" for f in found), sum(f[2] == "NOTE" for f in found)
    print(f"{kind} wiki, {len(pages)} pages, {len(register)} claims in the register, {len(used & set(register))} used, {aims} aims, {fails} FAIL, {notes} NOTE")
    print("A person still reads every page: this cannot see a claim with no id and no trigger word, or judge a proof.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
