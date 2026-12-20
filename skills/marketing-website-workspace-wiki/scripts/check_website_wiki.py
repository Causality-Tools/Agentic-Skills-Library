"""Checks a marketing website's wiki against its claims register (Claims-and-Proof) and, with --site, against the
website itself through the page inventory (Site-Pages). Reads only.

Run from the workspace folder (paths in the config are read from there):
  python <skill>/scripts/check_website_wiki.py --in <wiki> [--site <website repository>] [--config <file>]
     [--out <folder>] [--today YYYY-MM-DD]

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
                label and a colon ('Status: ...', 'Gap: ...') or '[!NOTE]' is a note, not a quotation
  placeholder   {{...}}, TODO, TBD, TBC, [MISSING ...], [source needed] left in a page
  withheld      a name from the private list of customers who may not be named, however it is punctuated or
                cased, in any page, link or file name (counts and lines, never the text)
Words inside code spans and code blocks are not read, so a page may list the words to avoid in `code`.
A sentence that opens a paragraph or list item with the label 'Aim:' is counted and not read as a claim.
Pages in 'operations_pages' (default Site-Build-and-Publishing, Site-Backlog, Search-Basics) say how the site is
run, sourced in wiki-sources.csv: their ids, index, placeholders and names are checked, not their wording.

With --site, the website repository (read only), through the first table on Site-Pages with 'file' and 'claims':
  inventory     every content page of the site has a row (its 'file', the exact path from the repository's top) and every
                row's file is in the site (FAIL); a row with no owner, purpose or audience (NOTE)
  site-claims   a superlative, figure or quotation on a site page that none of its row's claims covers (FAIL):
                the word, every number in the sentence, or the quoted words must be in one of those claims' text
  search        a site page with no title or description, or the same one as another page; two rows with one topic (NOTE)
  placeholder and withheld are checked on site pages too ({{...}} excepted: templates use it).
Content pages are .md, .mdx, .markdown, .html and .htm files outside hidden folders, build output, templates and
READMEs; 'site_pages' in the config (globs from the repository's top, e.g. "content/**/*.md") replaces that guess.

--config (JSON, all optional): {"kind": "github|azure", "register": "Claims-and-Proof", "inventory": "Site-Pages",
  "operations_pages": [...], "site_pages": [...], "extra_words": ["seamless"], "allow_phrases": ["best practice"],
  "withheld": "private/<one name per line>"}
Levels: FAIL is for the wiki to fix. WAIT records the live site as it is and closes only with an approval, a
permission or a site change: a draft or unproved claim cited on Site-Pages, a withheld name or placeholder on a
site page. NOTE is for a person to look at.
--out writes website_wiki_check.csv (page,line,level,check,problem); it may be inside neither the wiki nor the site.
Exit 0 nothing to fix or wait for, 1 a FAIL or WAIT found, 2 could not run.
"""
import argparse, csv, datetime, json, pathlib, re, sys
from urllib.parse import unquote

COLS = ["id", "claim", "proof", "source", "approved by", "date"]
CLAIM = re.compile(r"\bC-\d{3,}\b")
EMPTY = {"", "-", "--", "?", "tbc", "tbd", "todo", "pending", "n/a", "na", "none", "none found", "gap", "unknown", "draft"}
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
SITE_LEFT = re.compile(r"\bTODO\b|\bTBD\b|\bTBC\b|\[MISSING[^\]]*\]|lorem ipsum", re.I)
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?[^)]*\)|\[\[([^\]]+)\]\]")
SPECIAL = {"_Sidebar.md", "_Footer.md", "_Header.md"}
OPS = ["Site-Build-and-Publishing", "Site-Backlog", "Search-Basics"]
PAGE_EXT = {".md", ".mdx", ".markdown", ".html", ".htm"}
NOT_SITE = {"node_modules", "public", "dist", "build", "out", "_site", "layouts", "_layouts", "_includes", "includes",
            "partials", "components", "templates", "archetypes", "themes", "vendor", "static", "assets"}
NOT_PAGES = {"readme", "changelog", "license", "licence", "contributing", "code_of_conduct", "security"}
SAY = {"quotation": "quoted words with no claim id", "figure": "a figure with no claim id in the sentence",
       "wording": "superlative or absolute with no claim id in the sentence: "}
FRONT = re.compile(r"(---|\+\+\+)\n(.*?)\n\1\n", re.S)


def strip_code(md, spans=True):
    """The page with comments, code blocks and (unless spans is False) code spans blanked, line numbers kept."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    md = re.sub(r"<!--.*?-->|```.*?```|~~~.*?~~~", blank, md, flags=re.S)
    return re.sub(r"`[^`\n]+`", blank, md) if spans else md


def cells(line):
    return [c.replace("`", "").strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read_table(md, key, need):
    """(rows, problem). rows: (line number, {column: value}) from the first table whose header has the key columns."""
    lines = md.split("\n")
    for i in range(len(lines) - 1):
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head = [re.sub(r"[*_`]", "", h).lower() for h in cells(lines[i])]
            if all(k in head for k in key):
                lack = [c for c in need if c not in head]
                if lack:
                    return [], "the table lacks the column(s): " + ", ".join(lack)
                rows, j = [], i + 2
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    rows.append((j + 1, dict(zip(head, cells(lines[j]) + [""] * len(head)))))
                    j += 1
                return rows, None
    return [], "no table with the columns " + ", ".join(need)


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


def scan(md, strong, allow):
    """(line, check, detail, text) for each quotation or sentence that makes a claim with no id in it; and the number of aims."""
    out, aims = [], 0
    for n, kind_, body in blocks(md):
        plain = re.sub(r"[*_]", "", body)
        note = kind_ == "quote" and re.match(r"\[!|[A-Za-z][A-Za-z ]{0,24}:\s", plain) and not re.search(r"[\"“]", plain)
        if kind_ == "quote" and not note and not CLAIM.search(body):
            out.append((n, "quotation", "", plain))
        parts = sentences(plain) if kind_ != "quote" or note else [plain]
        if re.match(r"[\s\-+\d.)|]*aim\s*:", plain, re.I):
            aims, parts = aims + 1, parts[1:]            # the labelled sentence only; the rest is read as usual
        for s in parts:
            if CLAIM.search(s):
                continue
            s = allow.sub(" ", s)
            hits = sorted({m.group(0).lower() for m in strong.finditer(s)})
            if hits:
                out.append((n, "wording", ", ".join(hits), s))
            if FIGURE.search(strong.sub(" ", s)):
                out.append((n, "figure", "", s))
            if SOFT.search(s):
                out.append((n, "soft", "", s))
    return out, aims


def squash(s):
    """Lower case, with every run of other characters as one space: 'Name-and-Name' reads as 'name and name'."""
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def numbers(s):
    """The numbers in a text, thousands separators dropped: '20,000 lines in 2.5 minutes' gives {'20000', '2.5'}."""
    return {x.replace(",", "") for x in re.findall(r"\d+(?:[.,]\d+)*", s)}


def page_key(target):
    t = unquote(target.split("#")[0].split("|")[-1].strip())
    return pathlib.PurePosixPath(t).name.removesuffix(".md").replace(" ", "-").lower()


def site_files(site, globs):
    if globs:
        found = {p for g in globs for p in site.glob(g)}
    else:
        found = {p for p in site.rglob("*") if p.suffix.lower() in PAGE_EXT and p.stem.lower() not in NOT_PAGES
                 and not any(x.startswith(".") or x.lower() in NOT_SITE for x in p.relative_to(site).parts[:-1])}
    return {p.relative_to(site).as_posix(): p for p in sorted(found) if p.is_file()}


def site_meta(p, raw):
    """(title, description): front matter, or the first heading for a title; in HTML, <title> and the meta description."""
    if p.suffix.lower() in (".html", ".htm"):
        t = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
        d = re.search(r"<meta\b[^>]*\bname\s*=\s*[\"']description[\"'][^>]*>", raw, re.I)
        d = re.search(r"\bcontent\s*=\s*[\"']([^\"']*)", d.group(0), re.I) if d else None
        return (t.group(1).strip() if t else ""), (d.group(1).strip() if d else "")
    fm = FRONT.match(raw)
    get = lambda k: next((m.group(1).strip().strip("\"'") for m in re.finditer(rf"(?mi)^\s*{k}\s*[:=]\s*(.+)$", fm.group(2))), "") if fm else ""
    head = re.search(r"(?m)^#\s+(.+)$", raw[fm.end():] if fm else raw)
    return get("title") or (head.group(1).strip() if head else ""), get("description") or get("summary")


def site_text(p, raw):
    """A site page as words to read, line numbers kept: of the front matter only title, description and summary;
    HTML without its tags but with the words of content, alt and title attributes; a blockquote reads as a quotation."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    if p.suffix.lower() in (".html", ".htm"):
        t = re.sub(r"<!--.*?-->|<(script|style)\b.*?</\1\s*>", blank, raw, flags=re.S | re.I)
        t = re.sub(r"<blockquote\b[^>]*>", "> ", t, flags=re.I)
        keep = lambda m: " " + " ".join(re.findall(r"\b(?:content|alt|title)\s*=\s*\"([^\"]*)\"", m.group(0))) + " " + "\n" * m.group(0).count("\n")
        return re.sub(r"<[^>]+>", keep, t)
    fm = FRONT.match(raw)
    if not fm:
        return strip_code(raw)
    kept = [re.sub(r"(?i)^\s*(?:title|description|summary)\s*[:=]\s*", "", l).strip("\"' ")
            if re.match(r"(?i)\s*(?:title|description|summary)\s*[:=]", l) else "" for l in fm.group(0).split("\n")]
    return strip_code("\n".join(kept) + raw[fm.end():])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--site", help="the website repository, read only: compare its pages with the inventory")
    ap.add_argument("--config")
    ap.add_argument("--out")
    ap.add_argument("--today", help="the date to judge 'date' and 'review by' against (default: today)")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    root = pathlib.Path(a.src).resolve()
    site = pathlib.Path(a.site).resolve() if a.site else None
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
        held = [f" {squash(w)} " for w in pathlib.Path(cfg["withheld"]).read_text(encoding="utf-8").split("\n") if len(squash(w)) >= 3] if cfg.get("withheld") else []
        for f, what in ((root, "the wiki"), (site, "the site")):
            if f and not f.is_dir():
                raise OSError(f"{what} is not a folder: {f}")
            if f and a.out and (pathlib.Path(a.out).resolve() == f or f in pathlib.Path(a.out).resolve().parents):
                raise OSError(f"--out is inside {what}: choose a folder outside it")
        every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
        name, inv_name = cfg.get("register", "Claims-and-Proof"), cfg.get("inventory", "Site-Pages")
        reg_page = next((p for p in every if p.stem.lower() == name.lower()), None)
        if reg_page is None:
            raise OSError(f"no register page {name}.md in the wiki")
        text = {p: p.read_text(encoding="utf-8", errors="replace") for p in every}
        rows, problem = read_table(strip_code(text[reg_page], spans=False), ["id", "claim"], COLS)
        if problem:
            raise OSError(f"{name}.md: {problem}")
    except (OSError, ValueError, KeyError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    kind = cfg.get("kind") or ("azure" if any(root.rglob(".order")) or (root / ".attachments").is_dir() else "github")
    pages = [p for p in every if p.name not in SPECIAL]
    ops = {x.lower() for x in cfg.get("operations_pages", OPS)}
    found = []
    say = lambda page, line, level, check, what: found.append((page if isinstance(page, str) else str(page.relative_to(root)), line, level, check, what))

    # the register: one entry per id, and what each entry lacks
    register, lacks, said = {}, {}, {}
    inv_page = next((p for p in every if p.stem.lower() == inv_name.lower()), None)
    for line, r in rows:
        cid = r["id"].strip("[]* ")
        if not CLAIM.fullmatch(cid) or cid in register:
            say(reg_page, line, "FAIL", "claims", f"{cid} is in the register twice" if cid in register else "a register row has no id of the form C-001")
            continue
        register[cid], said[cid] = line, r["claim"]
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
                say(p, n, "WAIT" if p == inv_page else "FAIL", "claims", f"{cid} is used here but its register entry lacks: {', '.join(lacks[cid])}")
        if p.stem.lower() in ops:
            continue
        hits, k = scan(md, strong, allow)
        aims += k
        for n, check, detail, _ in hits:
            if check == "soft":
                say(p, n, "NOTE", "wording", "'always' or 'never' with no claim id in the sentence: check it is not a promise")
            else:
                say(p, n, "FAIL", check, SAY[check] + detail)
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

    # leftovers, and names that may not appear: in the wiki, then on the site
    files = site_files(site, cfg.get("site_pages")) if site else {}
    sources = [(str(p.relative_to(root)), text[p], strip_code(text[p]), LEFT) for p in every]
    raws = {r: f.read_text(encoding="utf-8", errors="replace") for r, f in files.items()}
    sources += [("site:" + r, raws[r], site_text(files[r], raws[r]), SITE_LEFT) for r in files]
    for label, raw, plain, left in sources:
        level = "WAIT" if label.startswith("site:") else "FAIL"
        at = [n for n, l in enumerate(plain.split("\n"), 1) if left.search(l)]
        if at:
            say(label, at[0], level, "placeholder", f"{len(at)} line(s) with a placeholder left in, at {', '.join(map(str, at[:8]))}")
        if any(w in f" {squash(label)} " for w in held):
            say(label, 0, level, "withheld", "its file name names a customer on the withheld list")
        at = [n for n, l in enumerate(raw.split("\n"), 1) if any(w in f" {squash(l)} " for w in held)]
        if at:
            say(label, at[0], level, "withheld", f"{len(at)} line(s) name a customer on the withheld list, at {', '.join(map(str, at[:8]))}")

    # the inventory against the site
    inv, problem = [], None
    if site:
        if inv_page is None:
            say(reg_page, 0, "FAIL", "inventory", f"no inventory page {inv_name}.md: the site's {len(files)} pages are listed nowhere")
        else:
            inv, problem = read_table(strip_code(text[inv_page], spans=False), ["file", "claims"], ["file", "claims"])
            if problem:
                say(inv_page, 0, "FAIL", "inventory", f"{inv_name}.md: {problem}")
        match = lambda f, r: f in (r, f"{site.name}/{r}")    # exact: a deeper file of the same name is another page
        topics = {}
        for n, x in inv:
            x["file"] = f = re.sub(r"^\.?/", "", x["file"].strip())
            if f.lower() in EMPTY:
                say(inv_page, n, "NOTE", "inventory", "a row with no file: it cannot be compared with the site")
            elif not any(match(f, r) for r in files):
                say(inv_page, n, "FAIL", "inventory", f"{f} is in the inventory but not in the site")
            lack = [c for c in ("owner", "purpose", "audience") if x.get(c, "").lower() in EMPTY]
            if lack:
                say(inv_page, n, "NOTE", "inventory", f"the row for {f or 'a page'} lacks: {', '.join(lack)}")
            t = squash(x.get("topic", ""))
            if t and t not in EMPTY and t in topics:
                say(inv_page, n, "NOTE", "search", f"the topic '{x['topic']}' is also on line {topics[t]}: one topic per page")
            topics.setdefault(t, n)
        titles, descs = {}, {}
        for r, f in files.items():
            label, row = "site:" + r, next((x for _, x in inv if match(x["file"], r)), None)
            if inv_page is not None and problem is None and row is None:
                say(label, 0, "FAIL", "inventory", f"not in the inventory ({inv_name})")
            for what, v, seen in zip(("title", "description"), site_meta(f, raws[r]), (titles, descs)):
                if not v:
                    say(label, 0, "NOTE", "search", f"no {what}")
                elif squash(v) in seen:
                    say(label, 0, "NOTE", "search", f"the same {what} as {seen[squash(v)]}")
                seen.setdefault(squash(v), r)
            ids = CLAIM.findall(row["claims"]) if row else []
            text = " ".join(said.get(i, "") for i in ids)
            low, flat, have = text.lower(), f" {squash(text)} ", numbers(text)
            miss = []
            for n, check, detail, s in scan(site_text(f, raws[r]), strong, allow)[0] if row else []:
                quoted = " ".join(a or b for a, b in re.findall(r"\"([^\"]+)\"|“([^”]+)”", s)) or s
                if (check == "wording" and not all(w in low for w in detail.split(", ")) or check == "figure" and not numbers(s) <= have
                        or check == "quotation" and f" {squash(quoted)} " not in flat):
                    miss.append((n, "a quotation" if check == "quotation" else detail or "a figure"))
            if miss:
                say(label, miss[0][0], "FAIL", "site-claims", f"{len(miss)} statement(s) that no claim its row lists covers ({', '.join(sorted({m[1] for m in miss}))}), at "
                    f"{', '.join(str(m[0]) for m in miss[:8])}; the row lists {', '.join(ids) or 'none'}")

    found.sort()
    for page, line, level, check, what in found:
        print(f"{level}: {page}{':' + str(line) if line else ''}: {check}: {what}")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "website_wiki_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "line", "level", "check", "problem")] + found)
    fails, waits, notes = (sum(f[2] == k for f in found) for k in ("FAIL", "WAIT", "NOTE"))
    on_site = f", site {len(files)} pages, {len(inv)} inventory rows" if site else ""
    print(f"{kind} wiki, {len(pages)} pages, {len(register)} claims in the register, {len(used & set(register))} used, {aims} aims{on_site}, {fails} FAIL, {waits} WAIT, {notes} NOTE")
    print("A person still reads every page: this cannot see a claim with no id and no trigger word, or judge a proof.")
    sys.exit(1 if fails or waits else 0)


if __name__ == "__main__":
    main()
