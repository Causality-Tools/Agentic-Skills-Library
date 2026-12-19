"""Checks pages in a local wiki clone before they are staged: links, images, navigation, names and leaks. Reads only.

Run: python scripts/check_wiki.py --in <wiki clone> [--pages <page.md> ...] [--config <file>] [--out <folder>]

Works out the kind of wiki from the clone: 'github' (flat pages, _Sidebar.md) or 'azure' (folders, .order files).
With no --pages it checks every page. For each page:
  links       every relative link and [[wiki link]] leads to a page or file in the clone
  images      every image exists inside the clone, is not empty and has alt text
  navigation  github: the page is linked from _Sidebar.md or another page
              azure: the page is in its folder's .order, every .order entry exists, a folder has its parent page
  names       no spaces or characters the wiki cannot hold; github: no two pages with one name
  leaks       no email address, phone number, home folder path, '_row' or personal column, or word from the
              private word list, in the page or in any text file it links to; no placeholder left behind
Matches of personal data are reported as counts and line numbers only, never as text.

--config (JSON, all optional): {"kind": "github|azure", "personal": [column names],
  "wordlist": "private/<file with one value per line>", "allow_domains": ["example.com"]}
Exit 0 pass, 1 a check failed, 2 could not run.
"""
import argparse, csv, json, pathlib, re, sys
from urllib.parse import unquote

LINK = re.compile(r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
BAD_NAME = re.compile(r"[ \\:*?\"<>|#]")
HOME = re.compile("/" + "Users" + r"/[^/\s]+|/home/[^/\s]+|[A-Za-z]:\\" + "Users" + r"\\")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.[\w.]+)")
PHONE = re.compile(r"(?<![\w.,/-])(?:\+\d{1,3}[ -]?)?\(?0\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}(?![\w-])")
LEFT = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\[MISSING[^\]]*\]|\|\s*(?:NaN|nan|None|Inf)\s*(?=\|)")
TEXT = {".md", ".csv", ".tsv", ".json", ".txt", ".svg", ".html"}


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
        words = [w.strip() for w in pathlib.Path(cfg["wordlist"]).read_text(encoding="utf-8").split("\n") if len(w.strip()) >= 4] if cfg.get("wordlist") else []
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
    rows, fails, notes = [], 0, 0
    def say(page, level, what):
        nonlocal fails, notes
        fails += level == "FAIL"
        notes += level == "NOTE"
        rows.append((str(page.relative_to(root)), level, what))
        print(f"{level}: {page.relative_to(root)}: {what}")
    for p in todo:
        md = strip_code(p.read_text(encoding="utf-8", errors="replace"))
        line = lambda m: md.count("\n", 0, m.start()) + 1
        if BAD_NAME.search(p.name):
            say(p, "FAIL", "the file name holds a space or a character the wiki cannot hold (use a hyphen for a space)")
        if kind == "github" and sum(q.stem.lower() == p.stem.lower() for q in every) > 1:
            say(p, "FAIL", "another page has the same name: pages are one flat list here")
        attached = set()
        for m in LINK.finditer(md):
            img, alt, t = m.group(1), m.group(2), m.group(3)
            if re.match(r"[a-z][a-z0-9+.-]*:|#", t, re.I):
                if img:
                    say(p, "FAIL", f"line {line(m)}: an image is loaded from outside the wiki")
                continue
            hit = find(root, p, t, kind, pages)
            if hit is None:
                say(p, "FAIL", f"line {line(m)}: {'image' if img else 'link'} leads nowhere: {t}")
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
                say(p, "FAIL", f"{what} in {f.name}: {n} line(s), at {', '.join(map(str, at))}")
            if f.suffix in (".csv", ".tsv"):
                head = next(csv.reader(text.split("\n"), delimiter="\t" if f.suffix == ".tsv" else ","), [])
                private = [h for h in head if h == "_row" or h in cfg.get("personal", [])]
                if private:
                    say(p, "FAIL", f"{f.name} holds record-level or personal columns: {', '.join(private)}")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "wiki_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "level", "problem")] + rows)
    print(f"{kind} wiki, {len(todo)} pages checked, {fails} FAIL, {notes} NOTE")
    print("A person still reads the page: this cannot recognise a name it was not given.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
