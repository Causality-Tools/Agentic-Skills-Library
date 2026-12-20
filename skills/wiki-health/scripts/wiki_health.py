"""Audits a local wiki clone: index, links, anchors, images, sizes, names, placeholders. Reads only.

Run: python scripts/wiki_health.py --in <wiki clone> [--out <folder outside the wiki>] [--limit-kb 30] [--public]
                                   [--kind github|azure]

Works out the kind of wiki from the clone: 'github' (flat pages, _Sidebar.md) or 'azure' (folders, .order files).
  index         github: every page is linked from _Sidebar.md, every _Sidebar.md link has a page, Home.md exists
                azure: every page is in its folder's .order, every .order entry has a page, none is listed twice,
                every folder of pages has its parent page
  links         every relative link and [[wiki link]] leads to a page or file inside the clone
  anchors       every #section in a link matches a heading or a named anchor on the page it points to
  images        every image is a file inside the clone and is not empty. NOTE: no alt text, image from another site
  sizes         no page over --limit-kb (default 30). NOTE from 80% of it
  names         no space or character a wiki cannot hold; github: no two pages with one name
  placeholders  TODO, TBD, FIXME, {{...}}, filler text, 'coming soon', an empty page.
                NOTE: a line marked **Gap:**, a heading with nothing under it
  private       only with --public: email addresses, home folder paths, private network addresses and key-like
                strings, reported as line numbers, never as text
Code blocks and code spans are not scanned (except for 'private'). Anchors: github by its own rule (lower case,
punctuation dropped, a space becomes a hyphen, -1 for a repeated heading); azure with case and punctuation ignored.
Not checked: HTML image and link tags, reference-style links, links to other sites, how the host renders a page.
Findings are printed in the order to fix them: FAIL before NOTE, then private, links, anchors, images, index,
names, sizes, placeholders.
--out writes wiki_health.csv (page,line,check,level,problem,fix) and wiki_pages.csv (page,bytes,headings,links_in,opens).
Exit 0 no FAIL, 1 one or more FAIL, 2 could not run. --check is accepted and changes nothing: the script never writes
to the wiki.
"""
import argparse, csv, pathlib, re, sys
from urllib.parse import unquote

LINK = re.compile(r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.M)
NAMED = re.compile(r"<a\s+(?:name|id)=[\"']([^\"']+)[\"']", re.I)
OUTSIDE = re.compile(r"[a-z][a-z0-9+.-]*:", re.I)
BAD_NAME = re.compile(r"[ \\:*?\"<>|#]")
LEFT = re.compile(r"\bTODO\b|\bTBD\b|\bFIXME\b|\{\{[^}]*\}\}|\[MISSING[^\]]*\]|(?i:lorem ipsum|coming soon|to be written)")
GAP = re.compile(r"\*\*Gap:?\*\*")
SPECIAL = {"_Sidebar.md", "_Footer.md", "_Header.md"}
PRIVATE = [("email address", re.compile(r"[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.[a-z]{2,}", re.I)),
           ("home folder path", re.compile("/" + "Users" + r"/[^/\s]+|/home/[^/\s]+|[A-Za-z]:\\" + "Users" + r"\\")),
           ("private network address", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
           ("key-like string", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:ghp|gho|github_pat|xox[abp]|sk)[-_][A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b"))]
ORDER = ["private", "links", "anchors", "images", "index", "names", "sizes", "placeholders"]
FIX = {"index": "wiki-page", "links": "wiki-page", "anchors": "wiki-page", "images": "wiki-page",
       "sizes": "wiki-page", "names": "wiki-page", "placeholders": "wiki-page",
       "private": "a person decides first, then wiki-page", "setup": "a workspace wiki skill, such as software-workspace-wiki"}


def blank(pattern, text, flags=0):
    """The text with every match replaced by spaces, so line numbers hold."""
    return re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=flags)


def slug(text, loose=False):
    """A heading's anchor. loose: letters and digits only, for wikis whose rule is not fixed."""
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    t = re.sub(r"[`*]|<[^>]+>", "", t).strip().lower()
    return re.sub(r"[^a-z0-9]", "", unquote(t)) if loose else re.sub(r"[^\w\- ]", "", t).replace(" ", "-")


def anchors(nofence):
    """Every anchor a page offers: its headings (a repeat gains -1, -2) and its named anchors."""
    out, seen = set(NAMED.findall(nofence)), {}
    for m in HEADING.finditer(nofence):
        s = slug(m.group(2))
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(s if n == 0 else f"{s}-{n}")
    return out


def find(root, page, target, kind, pages):
    """The file a relative link leads to, or None."""
    t = target.split("#")[0].split("?")[0]
    if not t:
        return page
    for cand in dict.fromkeys([t, unquote(t), unquote(t).replace(" ", "-")]):
        bases = [root] if cand.startswith("/") else ([root, page.parent] if kind == "github" else [page.parent])
        for base in bases:
            p = base / cand.lstrip("/")
            for q in (p, p.with_name(p.name + ".md")):
                if q.is_file() and root in q.resolve().parents:
                    return q
        if kind == "github":                             # pages are one flat list, whatever folder a file is in
            hit = pages.get(pathlib.PurePosixPath(cand).name.removesuffix(".md").replace(" ", "-").lower())
            if hit:
                return hit
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out")
    ap.add_argument("--limit-kb", type=float, default=30)
    ap.add_argument("--public", action="store_true", help="anyone can read this wiki: also scan for private things")
    ap.add_argument("--kind", choices=["github", "azure"])
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes the wiki")
    a = ap.parse_args()
    root = pathlib.Path(a.src).resolve()
    out = pathlib.Path(a.out).resolve() if a.out else None
    if not root.is_dir():
        print(f"could not run: not a folder: {a.src}")
        sys.exit(2)
    if out and (out == root or root in out.parents):
        print("could not run: --out is inside the wiki; this audit writes nothing there")
        sys.exit(2)
    every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
    content = [p for p in every if p.name not in SPECIAL]
    if not content:
        print("could not run: no pages in the folder")
        sys.exit(2)
    orders = sorted(p for p in root.rglob(".order") if not any(x.startswith(".") for x in p.relative_to(root).parts[:-1]))
    kind = a.kind or ("azure" if orders or (root / ".attachments").is_dir() else "github")
    pages = {p.stem.lower(): p for p in content}
    text = {p: p.read_text(encoding="utf-8", errors="replace") for p in every}
    nofence = {p: blank(r"^(```|~~~).*?^\1[^\n]*$", t, re.S | re.M) for p, t in text.items()}
    offers = {p: anchors(t) for p, t in nofence.items()}
    found, links_in = [], {}

    def say(page, line, check, level, problem, fix=None):
        found.append((str(page.relative_to(root)), line, check, level, problem, FIX[fix or check]))

    # index
    if kind == "github":
        side = root / "_Sidebar.md"
        if not (root / "Home.md").is_file():
            say(root / "Home.md", 0, "index", "FAIL", "the wiki has no landing page", "setup")
        if not side.is_file():
            say(side, 0, "index", "FAIL", "the wiki has no index page", "setup")
        else:
            md = blank(r"`[^`\n]+`", nofence[side])
            listed = {find(root, side, m.group(3), kind, pages) for m in LINK.finditer(md) if not OUTSIDE.match(m.group(3))}
            listed |= {find(root, side, (m.group(2) or m.group(1)).strip(), kind, pages) for m in WIKILINK.finditer(md)}
            for p in content:
                if p not in listed and p.name != "Home.md":
                    say(p, 0, "index", "FAIL", "not in the index (_Sidebar.md)")
    else:
        for folder in sorted({p.parent for p in content} | {o.parent for o in orders}):
            order, here = folder / ".order", sorted(p.stem for p in content if p.parent == folder)
            if folder != root and here and not folder.with_name(folder.name + ".md").is_file():
                say(folder, 0, "index", "FAIL", f"folder has no parent page {folder.name}.md")
            if not order.is_file():
                say(order, 0, "index", "FAIL", f"folder has {len(here)} pages and no .order file")
                continue
            listed = [x.strip() for x in order.read_text(encoding="utf-8", errors="replace").split("\n") if x.strip()]
            for n, name in enumerate(listed, 1):
                if name not in here:
                    say(order, n, "index", "FAIL", f"index entry with no page: {name}")
                elif name in listed[:n - 1]:
                    say(order, n, "index", "FAIL", f"listed twice: {name}")
            for name in here:
                if name not in listed:
                    say(folder / (name + ".md"), 0, "index", "FAIL", f"not in the index ({order.relative_to(root)})")

    for p in every:
        raw, nf = text[p], nofence[p]
        md = blank(r"`[^`\n]+`", nf)
        line = lambda m: md.count("\n", 0, m.start()) + 1
        in_index = p.name == "_Sidebar.md"
        if p.name not in SPECIAL:
            if BAD_NAME.search(p.name):
                say(p, 0, "names", "FAIL", "the file name holds a space or a character a wiki cannot hold")
            if kind == "github" and sum(q.stem.lower() == p.stem.lower() for q in content) > 1:
                say(p, 0, "names", "FAIL", "another page has the same name: pages are one flat list here")
            size = len(raw.encode("utf-8"))
            if size > a.limit_kb * 1024:
                say(p, 0, "sizes", "FAIL", f"{size / 1024:.1f} KB, over the limit of {a.limit_kb:g} KB")
            elif size >= a.limit_kb * 1024 * 0.8:
                say(p, 0, "sizes", "NOTE", f"{size / 1024:.1f} KB, within a fifth of the limit of {a.limit_kb:g} KB")
            if len(raw.strip()) < 40:
                say(p, 0, "placeholders", "FAIL", "the page is empty or nearly so")
            heads = list(HEADING.finditer(nf))
            for h, nxt in zip(heads, heads[1:] + [None]):
                body = nf[h.end():nxt.start() if nxt else len(nf)].strip()
                if not body and (nxt is None or len(nxt.group(1)) <= len(h.group(1))):
                    say(p, nf.count("\n", 0, h.start()) + 1, "placeholders", "NOTE", "a heading with nothing under it")
        for n, l in enumerate(md.split("\n"), 1):
            if LEFT.search(l):
                say(p, n, "placeholders", "FAIL", "placeholder text left in")
            if GAP.search(l):
                say(p, n, "placeholders", "NOTE", "an open gap, marked when the page was written")
        targets = [(m, m.group(1), m.group(2), m.group(3)) for m in LINK.finditer(md)]
        if kind == "github":
            targets += [(m, "", "x", (m.group(2) or m.group(1)).strip()) for m in WIKILINK.finditer(md)]
        for m, img, alt, t in targets:
            if OUTSIDE.match(t):
                if img:
                    say(p, line(m), "images", "NOTE", "an image is loaded from another site")
                continue
            hit = find(root, p, t, kind, pages)
            if hit is None:
                if img:
                    say(p, line(m), "images", "FAIL", f"image is not a file in the wiki: {t}")
                elif in_index:
                    say(p, line(m), "index", "FAIL", f"index entry with no page: {t}")
                else:
                    say(p, line(m), "links", "FAIL", f"link leads nowhere: {t}")
                continue
            if img:
                if hit.stat().st_size == 0:
                    say(p, line(m), "images", "FAIL", f"image is an empty file: {t}")
                elif not alt.strip():
                    say(p, line(m), "images", "NOTE", f"image has no alt text: {t}")
                continue
            if hit != p and hit.suffix == ".md" and not in_index:
                links_in.setdefault(hit, set()).add(p)
            frag = unquote(t.split("#", 1)[1]) if "#" in t else ""
            if frag and hit.suffix == ".md":
                have = offers.get(hit, set())
                near = sorted(h for h in have if slug(h, True) == slug(frag, True))
                if frag not in have and not (kind == "azure" and near):
                    hint = f" (the heading's anchor is #{near[0]})" if near else ""
                    say(p, line(m), "anchors", "FAIL", f"no such section: {t}{hint}")
        if a.public:
            for what, pat in PRIVATE:
                at = [n for n, l in enumerate(raw.split("\n"), 1) if pat.search(l)]
                if at:
                    say(p, at[0], "private", "FAIL", f"{what} on {len(at)} line(s): {', '.join(map(str, at[:8]))}")

    found.sort(key=lambda r: (r[3] != "FAIL", ORDER.index(r[2]), r[0], r[1], r[4]))
    for page, n, check, level, problem, fix in found:
        print(f"{level}: {page}{':' + str(n) if n else ''}: [{check}] {problem} -> {fix}")
    if out:
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "wiki_health.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "line", "check", "level", "problem", "fix")] + found)
        with open(out / "wiki_pages.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(("page", "bytes", "headings", "links_in", "opens"))
            for p in content:
                first = next((l.strip() for l in text[p].split("\n") if l.strip()), "")
                w.writerow((str(p.relative_to(root)), len(text[p].encode("utf-8")), len(HEADING.findall(nofence[p])),
                            len(links_in.get(p, ())), first[:80]))
    fails = sum(r[3] == "FAIL" for r in found)
    by = {}
    for r in found:
        by[r[2]] = by.get(r[2], 0) + (r[3] == "FAIL")
    print(f"{kind} wiki, {len(content)} pages, {fails} FAIL, {len(found) - fails} NOTE")
    print("FAIL by check: " + (", ".join(f"{k} {v}" for k, v in sorted(by.items()) if v) or "none"))
    print("Not checked here: duplicated subjects, stale pages, names of people or clients (steps in SKILL.md); HTML tags,")
    print("reference-style links, links to other sites.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
