"""Checks pages in a local wiki clone before they are staged: links, images, navigation, names and leaks. Reads only.

Run: python <this skill's folder>/scripts/check_wiki.py --in <wiki clone> [--pages <page.md> ...] [--config <file>] [--out <folder>]
Give the script by its full path, and from any folder: --pages are relative to the clone, --config and --out to the
folder the command is run in (a path that starts with / is taken as it is).

Works out the kind of wiki from the clone: 'github' (flat pages, _Sidebar.md) or 'azure' (folders, .order files).
With no --pages it checks every page. For each page:
  links       every relative link and [[wiki link]] leads to a page or file in the clone, and a link to a heading
              (page#heading, or #heading on the same page) leads to a heading that is there
  images      every image exists inside the clone, is not empty and has alt text
  navigation  github: the page is linked from _Sidebar.md or another page
              azure: the page is in its folder's .order, every .order entry exists, a folder has its parent page
  names       no spaces or characters the wiki cannot hold; github: no two pages with one name
  leaks       no email address, phone number, home folder path, '_row' or personal column, or word from the
              private word list, in the page or in any text file it links to; no placeholder left behind
Matches of personal data are reported as counts and line numbers only, never as text.

--config (JSON, all optional): {"kind": "github|azure", "personal": [column names],
  "wordlist": "private/<file with one value per line>", "allow_domains": ["example.com"], "accept": [stop rules]}
The word list is looked for from the folder the command is run in, then from the project the config sits in.
Stop rules (SKILL.md, Flag and go on): leak, check-failed, page-too-large. One that fires puts its name on the first line
and ends in exit 1. Only page-too-large may be listed under "accept", by a person. The check's own report is always written.
Exit 0 pass, 1 stopped by a rule, 2 could not run.
"""
import argparse, contextlib, csv, io, json, pathlib, re, sys
from urllib.parse import unquote

LINK = re.compile(r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
BAD_NAME = re.compile(r"[ \\:*?\"<>|#]")
HOME = re.compile("/" + "Users" + r"/[^/\s]+|/home/[^/\s]+|[A-Za-z]:\\" + "Users" + r"\\")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.[\w.]+)")
PHONE = re.compile(r"(?<![\w.,/-])(?:\+\d{1,3}[ -]?)?\(?0\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}(?![\w-])")
LEFT = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\[MISSING[^\]]*\]|\|\s*(?:NaN|nan|None|Inf)\s*(?=\|)")
TEXT = {".md", ".csv", ".tsv", ".json", ".txt", ".svg", ".html"}
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", re.M)
STOPS, ACCEPTED = [], []                                             # stop rules that fired: not accepted, and accepted by a person


def stop_rule(rule, fired, what, cfg):
    """A 'Flag and go on' rule of SKILL.md. Fired, it ends the run unless the config's "accept" list names it."""
    if fired and rule in (cfg.get("accept") or []):
        ACCEPTED.append(rule)
        print(f"accepted by a person in the config: {rule}: {what}")
    elif fired:
        STOPS.append(f"STOP {rule}: {what}")


def stop_here():
    """Ends the run when a rule fired and was not accepted: exit 1."""
    if STOPS:
        print(f'{len(STOPS)} stop rule(s) fired. Deal with the cause and check again; where a rule may be accepted, a person adds it to "accept" in the config')
        sys.exit(1)


def stops_first(main):
    """Runs main and prints any STOP line before everything else: the first line of a stopped run names the rule."""
    held = io.StringIO()
    try:
        with contextlib.redirect_stdout(held):
            main()
    finally:
        sys.stdout.write("".join(s + "\n" for s in STOPS) + held.getvalue())


def anchors(md, kind):
    """The anchors a page's headings make, by the wiki's rule, and any id or name written in the page as HTML.
    github: lower case, punctuation dropped, each space a hyphen, a repeated heading numbered -1, -2.
    azure: its documentation's rule and its own example disagree on punctuation, so only letters and digits are compared."""
    body = re.sub(r"```.*?```|~~~.*?~~~", "", md, flags=re.S)
    found, seen = set(re.findall(r"""<[a-z][^>]*\b(?:id|name)\s*=\s*["']([^"']+)""", body, re.I)), {}
    for h in HEADING.findall(body):
        h = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", h)                       # a link in a heading counts as its text
        h = re.sub(r"<[^>]+>|[`*]", "", h).strip().lower()
        slug = loose(h) if kind == "azure" else re.sub(r"[^\w\- ]", "", h).replace(" ", "-")
        found.add(slug if slug not in seen else f"{slug}-{seen[slug]}")
        seen[slug] = seen.get(slug, 0) + 1
    return found


def loose(s):
    """Letters and digits only, each run of anything else one hyphen: what two spellings of one anchor share."""
    return re.sub(r"[\W_]+", "-", unquote(s).lower()).strip("-")


def strip_code(md):
    """The page with code blocks and code spans blanked, line numbers kept."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(r"`[^`\n]+`", blank, re.sub(r"```.*?```|~~~.*?~~~", blank, md, flags=re.S))


def find(root, page, target, kind, pages):
    """The file a relative link leads to, or None."""
    t = target.split("#")[0].split("?")[0]
    if not t:
        return page
    for cand in dict.fromkeys([t, unquote(t)]):
        bases = [root] if cand.startswith("/") else [page.parent, root]
        for base in bases:
            p = (base / cand.lstrip("/"))
            for q in (p, p.with_name(p.name + ".md")):
                if q.is_file() and root in q.resolve().parents:
                    return q
        if kind == "github":                             # pages are one flat list, whatever folder the file is in
            hit = pages.get(pathlib.PurePosixPath(cand).name.removesuffix(".md").replace(" ", "-").lower())
            if hit:
                return hit
    return None


def leaks(text, cfg, words):
    """(what, count, line numbers) for each kind of leak in a text."""
    out, lines = [], text.split("\n")
    allow = set(cfg.get("allow_domains", []))
    tests = [("email address", lambda l: any(m.group(1).lower() not in allow for m in EMAIL.finditer(l))), ("phone number", lambda l: PHONE.search(l)),
             ("home folder path", lambda l: HOME.search(l)), ("placeholder or empty value", lambda l: LEFT.search(l)),
             ("word from the private list", lambda l: any(w in l for w in words))]
    for what, test in tests:
        at = [i for i, l in enumerate(lines, 1) if test(l)]
        if at:
            out.append((what, len(at), at[:8]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--pages", nargs="*", default=[])
    ap.add_argument("--config")
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    root = pathlib.Path(a.src).resolve()
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        listed = [p for p in (pathlib.Path(cfg.get("wordlist") or ""), pathlib.Path(a.config or "").resolve().parent.parent / (cfg.get("wordlist") or "")) if p.is_file()]
        if cfg.get("wordlist") and not listed:
            raise OSError(f"the word list {cfg['wordlist']} is not there: looked from this folder and from the project the config is in")
        words = [w.strip() for w in listed[0].read_text(encoding="utf-8").split("\n") if len(w.strip()) >= 4] if listed else []
        if not root.is_dir():
            raise OSError(f"not a folder: {root}")
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
    kind = cfg.get("kind") or ("azure" if any(root.rglob(".order")) or (root / ".attachments").is_dir() else "github")
    special = {"_Sidebar.md", "_Footer.md", "_Header.md"}
    pages = {p.stem.lower(): p for p in every if p.name not in special}
    todo = [root / p for p in a.pages] if a.pages else [p for p in every if p.name not in special]
    missing = [p for p in todo if not p.is_file()]
    if missing or not todo:
        print("could not run: no such page: " + ", ".join(str(p.relative_to(root)) for p in missing) if missing else "could not run: no pages in the clone")
        sys.exit(2)
    linked_from = {}                                     # page -> pages that link to it, for reachability
    for p in every:
        md = strip_code(p.read_text(encoding="utf-8", errors="replace"))
        for t in [m.group(3) for m in LINK.finditer(md) if not m.group(1)] + [(m.group(2) or m.group(1)).strip() for m in WIKILINK.finditer(md)]:
            if not re.match(r"[a-z][a-z0-9+.-]*:|#", t, re.I):
                hit = find(root, p, t, kind, pages)
                if hit and hit != p:
                    linked_from.setdefault(hit, set()).add(p.name)
    rows, fails, notes, leaked, big = [], 0, 0, 0, []
    heads = {}                                           # page -> the anchors its headings make

    def say(page, level, what):
        nonlocal fails, notes
        fails += level == "FAIL"
        notes += level == "NOTE"
        rows.append((str(page.relative_to(root)), level, what))
        print(f"{level}: {page.relative_to(root)}: {what}")
    for p in todo:
        full = p.read_text(encoding="utf-8", errors="replace")
        md = strip_code(full)
        line = lambda m: md.count("\n", 0, m.start()) + 1
        images = sum(1 for m in LINK.finditer(md) if m.group(1))
        if images > 10 or len(full.encode()) > 200_000:
            big.append(f"{p.relative_to(root)} ({images} images, {len(full.encode()) // 1000} KB)")
        if BAD_NAME.search(p.name):
            say(p, "FAIL", "the file name holds a space or a character the wiki cannot hold (use a hyphen for a space)")
        if kind == "github" and sum(q.stem.lower() == p.stem.lower() for q in every) > 1:
            say(p, "FAIL", "another page has the same name: pages are one flat list here")
        attached = set()
        for m in LINK.finditer(md):
            img, alt, t = m.group(1), m.group(2), m.group(3)
            if re.match(r"[a-z][a-z0-9+.-]*:", t, re.I) or (img and t.startswith("#")):
                if img:
                    say(p, "FAIL", f"line {line(m)}: an image is loaded from outside the wiki")
                continue
            hit = find(root, p, t, kind, pages)
            if hit is None:
                say(p, "FAIL", f"line {line(m)}: {'image' if img else 'link'} leads nowhere: {t}")
                continue
            part = t.partition("#")[2]
            if part and not img and hit.suffix == ".md":             # a link to a heading: is the heading there?
                if hit not in heads:
                    heads[hit] = anchors(hit.read_text(encoding="utf-8", errors="replace"), kind)
                there = loose(part) in {loose(x) for x in heads[hit]} if kind == "azure" else unquote(part).lower() in heads[hit] or part in heads[hit]
                if not there:
                    say(p, "FAIL", f"line {line(m)}: link to a heading that is not in {hit.name}: #{part}")
            if t.startswith("#"):
                continue
            if img and (hit.stat().st_size == 0 or not alt.strip()):
                say(p, "FAIL", f"line {line(m)}: image {'is an empty file' if hit.stat().st_size == 0 else 'has no alt text'}: {t}")
            if kind == "github" and not img and t.split("#")[0].endswith(".md"):
                say(p, "NOTE", f"line {line(m)}: link ends in .md; this wiki links to pages by name alone")
            if hit.suffix != ".md":
                attached.add(hit)
        for m in WIKILINK.finditer(md):
            t = (m.group(2) or m.group(1)).strip()
            if kind == "github" and not re.match(r"[a-z]+:", t) and find(root, p, t, kind, pages) is None:
                say(p, "FAIL", f"line {line(m)}: wiki link leads nowhere: {t}")
        if kind == "azure":
            order = p.parent / ".order"
            listed = [x.strip() for x in order.read_text(encoding="utf-8").split("\n") if x.strip()] if order.is_file() else None
            if listed is None or p.stem not in listed:
                say(p, "FAIL", f"not listed in {order.relative_to(root)}" + ("" if listed is not None else ", which does not exist"))
            else:
                ghosts = [x for x in listed if not (p.parent / (x + ".md")).is_file()]
                if ghosts or len(set(listed)) < len(listed):
                    say(p, "FAIL", f"{order.relative_to(root)} has {len(ghosts)} entries with no page and {len(listed) - len(set(listed))} repeated")
            if p.parent != root and not p.parent.with_suffix(".md").is_file():
                say(p, "FAIL", f"its folder has no parent page {p.parent.name}.md")
        elif p.name != "Home.md" and not linked_from.get(p):
            say(p, "FAIL" if (root / "_Sidebar.md").is_file() else "NOTE", "no page or sidebar links to it")
        for f in [p] + sorted(x for x in attached if x.suffix in TEXT):
            text = f.read_text(encoding="utf-8", errors="replace")
            for what, n, at in leaks(text if f != p else md, cfg, words):
                leaked += 1
                say(p, "FAIL", f"{what} in {f.name}: {n} line(s), at {', '.join(map(str, at))}")
            if f.suffix in (".csv", ".tsv"):
                head = next(csv.reader(text.split("\n"), delimiter="\t" if f.suffix == ".tsv" else ","), [])
                private = [h for h in head if h == "_row" or h in cfg.get("personal", [])]
                if private:
                    leaked += 1
                    say(p, "FAIL", f"{f.name} holds record-level or personal columns: {', '.join(private)}")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "wiki_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "level", "problem")] + rows)
    print(f"{kind} wiki, {len(todo)} pages checked, {fails} FAIL, {notes} NOTE")
    print("A person still reads the page: this cannot recognise a name it was not given.")
    stop_rule("leak", leaked > 0, f"{leaked} leak(s) reported: do not delete the line and carry on, find how it got there", {})
    stop_rule("check-failed", fails > leaked, f"{fails - leaked} other check(s) say FAIL", {})
    stop_rule("page-too-large", bool(big), f"over 10 images or 200 KB: {'; '.join(big)}: split the page, and ask how", cfg)
    stop_here()


if __name__ == "__main__":
    stops_first(main)
