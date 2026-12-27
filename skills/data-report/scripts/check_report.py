"""Checks that every number in a report can be traced to a table the report cites. Reads only.

Run: python scripts/check_report.py --in <report.md or report.html> [--config <file>] [--out <folder>]

The report cites its tables as [T1], [T2] ... and lists them under "## Sources" as rows of
  | ID | File | Rows | SHA-256 | What it holds |          (File is relative to the report's folder)
A number is traced when a table cited in the same paragraph, bullet or table holds a value that rounds to it
at the decimals shown (a percentage may be held as a proportion). A table takes the citations of the text
just above it; a heading takes those of its section. A figure worked out in the text must be listed under
"## Derived figures" as | Figure | Rule | From |, and is listed here for a person to check.
Not checked: whole numbers under 10, dates, months (2026-03) and years, an interval level (95% interval),
"per 1,000", and anything in a code span.

Also checks: the Sources files exist and still match their row count and checksum; no cited table is
record-level or holds a personal column; the sections are there, headline first; the data-to date is stated;
no placeholder is left; images exist and have alt text; nothing that looks like contact details.

--config (JSON, all optional): {"personal": [columns], "allow": [numbers that are settings, not findings],
"sections": [headings], "max_rows": 500, "accept": [stop rules]}.
Stop rules (SKILL.md, Flag and go on): check-failed, derived-figures (more than 5 listed as derived). One that fires puts
its name on the first line and ends in exit 1. Only derived-figures may be listed under "accept", by a person. With
--out the check's own report, report_check.csv, is always written. Exit 0 pass, 1 stopped by a rule, 2 could not run.
"""
import argparse, contextlib, csv, hashlib, html, io, json, pathlib, re, sys

SECTIONS = ["Headline", "Findings", "Data quality", "Methods", "Limits", "Sources"]
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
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
MASK = re.compile(r"```.*?```|`[^`\n]*`|\]\([^)]*\)|\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?|\b\d{4}-(?:\d{2}|W\d{2}|Q[1-4])\b|\b\d{1,2}(?:st|nd|rd|th)?\s+" + MONTH + r"(?:\s+\d{4})?\b|\b"
                  + MONTH + r"\s+\d{4}\b|\b\d{1,2}:\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b", re.I | re.S)
NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(\s?%| per cent| percent| (?:percentage )?points?\b)?(?![\w]|[.,]\d)")
CITE = re.compile(r"\[([A-Z]{1,3}\d+)\]")
LEVEL = re.compile(r"\s*(?:confidence |credible |prediction |uncertainty )?(?:interval|CI|CrI|PI)\b", re.I)


def to_text(raw, is_html):
    """An HTML page as plain lines shaped like Markdown, so one reader serves both."""
    if not is_html:
        return raw
    t = re.sub(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->", "", raw, flags=re.S | re.I)
    t = re.sub(r"<h([1-6])\b[^>]*>", lambda m: "\n\n" + "#" * int(m.group(1)) + " ", t, flags=re.I)
    t = re.sub(r"<tr\b[^>]*>", "\n| ", t, flags=re.I)
    t = re.sub(r"</t[dh]\s*>", " | ", t, flags=re.I)
    t = re.sub(r"</?(p|li|div|ul|ol|table|section|figure|figcaption|blockquote|h[1-6])\b[^>]*>|<br\s*/?>", "\n\n", t, flags=re.I)
    t = re.sub(r"\n\s*\n(?=\| )", "\n", re.sub(r"<[^>]+>", "", t))
    return html.unescape(t)


def blocks(text):
    """(kind, text) for each heading, table, bullet and paragraph, in order."""
    out, para = [], []
    def flush():
        if para:
            out.append(("table" if para[0].lstrip().startswith("|") else "text", "\n".join(para)))
            para.clear()
    for line in text.split("\n"):
        s = line.strip()
        is_row = s.startswith("|")
        if not s or s.startswith("#") or re.match(r"([-*+]|\d+[.)])\s", s) or (para and is_row != para[0].lstrip().startswith("|")):
            flush()
        if s.startswith("#"):
            out.append(("h" + str(len(s) - len(s.lstrip("#"))), s.lstrip("# ").strip()))
        elif s and not re.fullmatch(r"[|:\- ]+", s):
            para.append(re.sub(r"^([-*+]|\d+[.)])\s+", "", s))
    flush()
    return out


def figures(text, allow):
    """Numbers worth tracing in a block: (as shown, value, decimals, is a percentage)."""
    t = MASK.sub(lambda m: " " * len(m.group(0)), CITE.sub(lambda m: " " * len(m.group(0)), text))
    for m in NUMBER.finditer(t):
        whole, dec, pct = m.group(1).replace(",", ""), (m.group(2) or "")[1:], bool(m.group(3))
        value, before = float(whole + ("." + dec if dec else "")), t[max(0, m.start() - 8):m.start()]
        if pct and LEVEL.match(t[m.end():]):
            continue
        if not dec and not pct and (value < 10 or ("," not in m.group(1) and 1900 <= value <= 2100) or (re.search(r"\bper\s$", before) and re.fullmatch(r"10+", whole))):
            continue
        if value in allow:
            continue
        yield " ".join(m.group(0).split()), value, len(dec), pct


def pool(path):
    """Every number a source file holds, its header, and its number of rows."""
    values, head, n = set(), [], 0
    if path.suffix == ".json":
        stack = [json.loads(path.read_text(encoding="utf-8"))]
        while stack:
            x = stack.pop()
            stack.extend(x.values() if isinstance(x, dict) else x if isinstance(x, list) else [])
            if isinstance(x, (int, float)) and not isinstance(x, bool):
                values.add(abs(float(x)))
        return values, head, n
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    head, n = rows[0] if rows else [], max(len(rows) - 1, 0)
    for cell in (c for r in rows[1:] for c in r):
        try:
            values.add(abs(float(cell)))
        except ValueError:
            pass
    return values | {float(n)}, head, n


def traced(value, dec, pct, values):
    half = 0.5 * 10 ** -dec + 1e-9
    return any(abs(v - value) <= half or (pct and abs(v * 100 - value) <= half) for v in values)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--config")
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    try:
        path = pathlib.Path(a.src)
        raw = path.read_text(encoding="utf-8")
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    is_html = path.suffix.lower() in (".html", ".htm")
    bl = blocks(to_text(raw, is_html))
    results, rows = [], []
    def say(ok, what, more=()):
        results.append(ok)
        print(f"{'PASS' if ok is True else 'FAIL' if ok is False else 'NOTE'}: {what}" + "".join(f"\n      {x}" for x in more))
    # sections, and which section each block is in
    h2 = [t for k, t in bl if k == "h2"]
    want = cfg.get("sections", SECTIONS)
    has_previous = re.search(r"Previous report[:*\s]*(?!none)\w", to_text(raw, is_html), re.I) is not None
    if has_previous:
        want = want[:1] + ["What changed since last time"] + want[1:]
    missing = [s for s in want if not any(t.lower().startswith(s.lower()) for t in h2)]
    say(not missing and bool(h2) and h2[0].lower().startswith(want[0].lower()), f"sections present, '{want[0]}' first" + (f"; missing: {', '.join(missing)}" if missing else ""))
    say(re.search(r"Data to:?\**\s*\d{4}-\d{2}-\d{2}", to_text(raw, is_html)) is not None, "the data-to date is stated as 'Data to: YYYY-MM-DD'")
    # sources
    sources, section, problems = {}, "", []
    for k, t in bl:
        section = t if k == "h2" else section
        if k == "table" and section.lower().startswith("sources"):
            for line in t.split("\n"):
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if len(c) >= 4 and re.fullmatch(r"[A-Z]{1,3}\d+", c[0]):
                    f = next((p for p in (path.parent / c[1], pathlib.Path(c[1])) if p.is_file()), None)
                    if f is None:
                        problems.append(f"{c[0]}: {c[1]} is not there")
                        continue
                    values, head, n = pool(f)
                    digest = hashlib.sha256(f.read_bytes()).hexdigest()
                    listed = re.sub(r"[^0-9a-f]", "", c[3].lower())
                    if f.suffix != ".json" and c[2].replace(",", "") != str(n):
                        problems.append(f"{c[0]}: lists {c[2]} rows, the file has {n}")
                    if len(listed) < 12 or not digest.startswith(listed):
                        problems.append(f"{c[0]}: the file no longer matches the checksum listed: it changed after the report was built")
                    private = [h for h in head if h == "_row" or h in cfg.get("personal", [])]
                    if private:
                        problems.append(f"{c[0]}: holds {len(private)} record-level or personal column(s): {', '.join(private)}")
                    if n > cfg.get("max_rows", 500):
                        problems.append(f"{c[0]}: {n} rows is large for a table of aggregates")
                    sources[c[0]] = values
    say(bool(sources) and not problems, f"{len(sources)} source tables listed, present and unchanged, none record-level", problems)
    # derived figures
    derived, section = {}, ""
    for k, t in bl:
        section = t if k == "h2" else section
        if k == "table" and section.lower().startswith("derived"):
            for line in t.split("\n")[1:]:
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if len(c) >= 3 and c[0]:
                    derived[" ".join(c[0].split())] = (c[1], c[2])
    bad_rules = [f for f, (rule, src) in derived.items() if len(rule) < 5 or not CITE.search(src) or any(i not in sources for i in CITE.findall(src))]
    # numbers
    allow, untraced, uncited, n_fig, used, carried, section = set(map(float, cfg.get("allow", []))), [], [], 0, set(), [], ""
    for i, (k, t) in enumerate(bl):
        section = t if k == "h2" else section
        if section.lower().startswith(("sources", "derived")):
            continue
        ids = CITE.findall(t)
        if k.startswith("h"):                           # a heading speaks for its section
            level = int(k[1])
            for k2, t2 in bl[i + 1:]:
                if k2.startswith("h") and int(k2[1]) <= level:
                    break
                ids += CITE.findall(t2)
        elif k == "table" and not ids:                  # a table takes the citations of the text just above it
            ids = carried
        carried = ids if k == "text" else []
        used |= set(ids)
        unknown = [x for x in ids if x not in sources]
        values = set().union(*[sources[x] for x in ids if x in sources]) if ids else set()
        for shown, value, dec, pct in figures(t, allow):
            n_fig += 1
            status = "derived" if shown in derived else "uncited" if not ids else "traced" if traced(value, dec, pct, values) else "not found"
            rows.append((shown, status, " ".join(ids), t[:60].replace("\n", " ")))
            if status == "uncited":
                uncited.append(f"{shown} in: {t[:60]}")
            elif status == "not found":
                untraced.append(f"{shown} is not in {', '.join(ids)}: {t[:60]}")
        if unknown:
            untraced.append(f"cites {', '.join(unknown)}, not listed under Sources")
    say(not untraced and not uncited, f"{n_fig} figures checked: {sum(r[1] == 'traced' for r in rows)} traced, {len(untraced)} not found, {len(uncited)} with no citation", untraced + uncited)
    if derived:
        say(False if bad_rules else None, f"{len(derived)} derived figures: a person checks each rule" + (f"; {len(bad_rules)} have no rule or no listed source" if bad_rules else ""),
            [f"{f} = {r} (from {s})" for f, (r, s) in derived.items()])
    idle = sorted(set(sources) - used)
    if idle:
        say(None, f"listed under Sources but never cited: {', '.join(idle)}")
    # leftovers, images, contact details
    text = to_text(raw, is_html)
    left = re.findall(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\[MISSING[^\]]*\]|<[A-Z][^<>]{3,300}>" if not is_html else r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\[MISSING[^\]]*\]", text)
    say(not left, f"{len(left)} placeholders left unfilled", sorted(set(left))[:10])
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    imgs = re.findall(r"<img\b[^>]*>", raw, re.I) if is_html else re.findall(r"!\[([^\]]*)\]\(([^)\s]+)", raw)
    if is_html:
        bad_img = [x[:60] for x in imgs if not re.search(r'src\s*=\s*["\']data:', x, re.I) or not re.search(r'alt\s*=\s*["\'][^"\']', x, re.I)]
        loaded = re.findall(r'<(?:script|link|img|iframe|source)\b[^>]*(?:src|href)\s*=\s*["\']?\s*(?:https?:)?//[^"\'\s>]*', raw, re.I) + re.findall(r'url\(\s*["\']?(?:https?:)?//', raw, re.I)
        say(not bad_img and not loaded, f"{len(imgs)} images held in the page with alt text; {len(loaded)} things loaded from outside", bad_img + [x[:80] for x in loaded])
    else:
        bad_img = [f"{src}: " + ("no alt text" if not alt.strip() else "file is not there") for alt, src in imgs if not alt.strip() or not (path.parent / src).is_file()]
        say(not bad_img, f"{len(imgs)} images present beside the report, each with alt text", bad_img)
    contact = len(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)) + len(re.findall(r"(?<![\w.,])(?:\+\d{1,3}[ -]?)?\(?0\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{3,4}(?!\w)", MASK.sub(" ", text)))
    say(contact == 0, f"{contact} things that look like an email address or a phone number")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "report_check.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([("figure", "status", "cited", "where")] + rows)
    fails = sum(r is False for r in results)
    print(f"{n_fig} figures, {len(sources)} sources, {len(derived)} derived, {fails} checks failed")
    print("This cannot tell whether a sentence is true: a person reads the report against its tables.")
    stop_rule("check-failed", fails > 0, f"{fails} check(s) say FAIL: correct the build script or the table, rebuild, check again", {})
    stop_rule("derived-figures", len(derived) > 5, f"{len(derived)} figures are listed as derived, more than 5: compute them in a table instead", cfg)
    stop_here()


if __name__ == "__main__":
    stops_first(main)
