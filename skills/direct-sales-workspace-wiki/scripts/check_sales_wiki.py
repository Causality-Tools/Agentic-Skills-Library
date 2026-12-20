"""Checks a Direct Sales Workspace's wiki against the latest CRM export, the price register and the team's stages. Reads only.

Run: python scripts/check_sales_wiki.py --in <wiki clone> [--export <latest export .csv>] [--export-date YYYY-MM-DD]
       [--prices <price register .csv>] [--config <file>] [--out <folder outside the wiki>] [--limit-kb 30]
       [--today YYYY-MM-DD]  (the day to judge a price's valid_to against; default: today)

Works out the kind of wiki from the clone: 'github' (flat pages, _Sidebar.md) or 'azure' (folders, .order files).
  index     github: every page is linked from _Sidebar.md (Home.md if there is none); azure: listed in its folder's .order
  size      no page over --limit-kb (FAIL); NOTE from 80% of it
  left      a placeholder left in a page: {{...}}, TODO, TBD, TBC, [MISSING ...] (FAIL)
  contact   an email address or a phone number on any page, comments and code included (FAIL; a reference written in
            groups with a leading 0 can look like one: read the line); a word that suggests a personal detail
            ('mobile', 'lives in', 'home town', 'birthday', 'married' ...) (NOTE). Line numbers only, never the text
  stages    with "stages" in the config: every cell under a Stage column, on any page, is one of the team's stages;
            so is every stage in the export
  pipeline  with --export: a table with a Stage column and a count column is a pipeline table. Each stage's count and
            value equal the export's; a Total row equals the sum of the stages the table lists; the nearest line above
            the table that names an export gives the export's date. An older date, no date or a figure that differs: FAIL.
            On a page with a pipeline table, a money figure outside any table must be a stage's total in the export,
            the table's own total, or the total of a stage the table leaves out (a closed stage; with "closed_since",
            only its rows closed on or after that date): FAIL otherwise, which catches a sentence left from an older
            export. So must "<stage> <count>" for such a stage, and "<n> opportunities in all" on the source line
            (the export's row count). A stage the table leaves out is a NOTE unless the page names it elsewhere
  prices    with --prices: every money figure outside a pipeline table matches an approved price in the register, or a
            value or a total in the export. One that matches only a price not approved is a FAIL; one that matches
            nothing is a NOTE (give its source)
Config (JSON, all optional): {"kind": "github|azure", "stages": ["..."], "stages_source": "<where they are defined;
  for people, not read>", "stage_column": "stage", "value_column": "value", "close_column": "<date a deal closed>",
  "closed_since": "YYYY-MM-DD", "export": "<csv>", "export_date": "YYYY-MM-DD", "prices": "<csv>", "currencies": ["GBP"]}
Columns are found by name when not given: stage ('stage'), value ('value' or 'amount'), close ('close').
The export's date: --export-date, else "export_date" in the config, else a YYYY-MM-DD date in its file name.
Price register: item,unit,price,currency,valid_from,valid_to,status,source,approved_by,approved_on. A row counts as
approved only when its status is 'approved', it names an approver and a date, and its valid_to (if any) has not passed.
--out writes sales_wiki_check.csv (page,line,level,check,problem); it may not be inside the wiki.
Exit 0 no FAIL, 1 one or more FAIL, 2 could not run. --check is accepted: this script never changes anything.
"""
import argparse, csv, datetime, json, pathlib, re, sys
from urllib.parse import unquote

SPECIAL = {"_Sidebar.md", "_Footer.md", "_Header.md"}
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?[^)]*\)|\[\[([^\]]+)\]\]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w/.:-])(?:\+|\(?0)[\d ().-]{8,18}\d(?![\w-])")
PERSONAL = re.compile(r"\b(?:mobile|cell ?phone|home (?:address|town|phone|number)|hometown|lives (?:in|at)|born in|"
                      r"birthday|date of birth|married|wife|husband|children|kids|his family|her family|"
                      r"private number|personal (?:number|email|phone))\b", re.I)
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b|\b(\d{1,2}) (" + MONTHS + r") (\d{4})\b", re.I)
LEFT = re.compile(r"\{\{[^}]*\}\}|\bTODO\b|\bTBD\b|\bTBC\b|\[MISSING[^\]]*\]")
TOTAL = re.compile(r"(?:total|all)\b", re.I)
NOT_A_PERSON = {"", "claude", "assistant", "ai", "the assistant", "model", "agent", "auto", "test", "stand-in", "tbc", "-"}


def blank_code(md):
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    md = re.sub(r"<!--.*?-->|```.*?```|~~~.*?~~~", blank, md, flags=re.S)
    return re.sub(r"`[^`\n]+`", blank, md)


def cells(line):
    return [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", c).replace("*", "").replace("`", "").strip()
            for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(md):
    """(header line number, header cells, [(line number, cells)]) for each Markdown table."""
    lines, out, i = md.split("\n"), [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, j = [h.lower() for h in cells(lines[i])], [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append((j + 1, cells(lines[j])))
                j += 1
            out.append((i + 1, head, rows))
            i = j
        else:
            i += 1
    return out


def num(s):
    """(value, tolerance) of a figure such as '48,000', '£48k' or 'GBP 1.2m'; None if it holds no number."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s?([km])?\b", s.replace("\u00a0", " "), re.I)
    scale = m and {"k": 1e3, "m": 1e6}.get((m.group(2) or "").lower(), 1)
    return m and (float(m.group(1).replace(",", "")) * scale, scale / 2 if scale > 1 else 0.5)


def as_date(text):
    m = DATE.search(text)
    try:
        return m and (datetime.date.fromisoformat(m.group(1)) if m.group(1) else
                      datetime.datetime.strptime(f"{m.group(2)} {m.group(3)} {m.group(4)}", "%d %B %Y").date())
    except ValueError:
        return None


def page_key(target):
    t = unquote(target.split("#")[0].split("|")[-1].strip())
    return pathlib.PurePosixPath(t).name.removesuffix(".md").replace(" ", "-").lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    for opt in ("--export", "--export-date", "--prices", "--config", "--out"):
        ap.add_argument(opt)
    ap.add_argument("--limit-kb", type=float, default=30)
    ap.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today())
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.src).resolve()
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        if not root.is_dir():
            raise ValueError(f"not a folder: {a.src}")
        if a.out and root in (pathlib.Path(a.out).resolve() / "x").parents:
            raise ValueError("--out is inside the wiki: choose a folder outside it")
        export_path, prices_path = a.export or cfg.get("export"), a.prices or cfg.get("prices")
        stages = {s.strip().lower(): s for s in cfg.get("stages", [])}
        ex_rows, ex_date, ex_stage, known, recent = [], None, {}, set(), {}
        since = as_date(cfg.get("closed_since") or "")
        if export_path:
            with open(export_path, newline="", encoding="utf-8-sig") as fh:
                ex_rows = list(csv.DictReader(fh))
            head = list(ex_rows[0].keys()) if ex_rows else []
            sc = cfg.get("stage_column") or next((h for h in head if "stage" in h.lower()), None)
            vc = cfg.get("value_column") or next((h for h in head if re.search(r"value|amount", h, re.I)), None)
            ex_date = as_date(a.export_date or cfg.get("export_date") or pathlib.Path(export_path).name)
            cc = cfg.get("close_column") or next((h for h in head if "close" in h.lower()), None)
            if sc not in head or vc not in head or ex_date is None or (since and cc not in head):
                raise ValueError(f"the export needs a stage column, a value column, a close column with closed_since (it has: "
                                 f"{', '.join(head)}) and a date: give --export-date from the export itself, never its file time")
            for r in ex_rows:
                v = num(r[vc] or "")
                name = (r[sc] or "").strip() or "(blank)"
                s = ex_stage.setdefault(name.lower(), [name, 0, 0.0])
                s[1], s[2] = s[1] + 1, s[2] + (v[0] if v else 0)
                known |= {round(v[0], 2)} if v else set()
                if since and (as_date(r[cc] or "") or since.min) >= since:
                    c = recent.setdefault(name.lower(), [0, 0.0])
                    c[0], c[1] = c[0] + 1, c[1] + (v[0] if v else 0)
        totals = {round(s[2], 2) for s in ex_stage.values()} | {round(sum(s[2] for s in ex_stage.values()), 2)}
        known |= totals
        approved, unapproved = set(), {}
        if prices_path:
            with open(prices_path, newline="", encoding="utf-8-sig") as fh:
                for r in filter(lambda r: num(r.get("price") or ""), csv.DictReader(fh)):
                    v = num(r["price"])
                    ok = ((r.get("status") or "").strip().lower() == "approved" and (r.get("approved_by") or "").strip().lower()
                          not in NOT_A_PERSON and as_date(r.get("approved_on") or "")
                          and (as_date(r.get("valid_to") or "") or datetime.date.max) >= a.today)
                    (approved.add(round(v[0], 2)) if ok else unapproved.setdefault(round(v[0], 2), f"{r.get('item', '?')} ({r.get('status') or 'no status'}"
                        + (f", term ended {r['valid_to']})" if (as_date(r.get("valid_to") or "") or datetime.date.max) < a.today else ")")))
        every = sorted(p for p in root.rglob("*.md") if not any(x.startswith(".") for x in p.relative_to(root).parts))
        text = {p: p.read_text(encoding="utf-8", errors="replace") for p in every}
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    kind = cfg.get("kind") or ("azure" if any(root.rglob(".order")) or (root / ".attachments").is_dir() else "github")
    pages = [p for p in every if p.name not in SPECIAL]
    found = []
    say = lambda p, line, level, check, what: found.append((p if isinstance(p, str) else str(p.relative_to(root)), line, level, check, what))

    # index
    if kind == "azure":
        for p in pages:
            order = p.parent / ".order"
            listed = [x.strip() for x in order.read_text(encoding="utf-8").split("\n")] if order.is_file() else []
            if p.stem not in listed:
                say(p, 0, "FAIL", "index", f"not listed in {order.relative_to(root)}")
    else:
        index = root / "_Sidebar.md" if (root / "_Sidebar.md").is_file() else root / "Home.md"
        linked = {page_key(m.group(1) or m.group(2)) for m in LINK.finditer(blank_code(text.get(index, "")))}
        for p in pages:
            if p != index and p.name != "Home.md" and p.stem.lower() not in linked:
                say(p, 0, "FAIL", "index", f"not in the index ({index.name})")

    n_tables = n_money = 0
    for p in every:
        raw, md = text[p], blank_code(text[p])
        size = len(raw.encode())
        if size > a.limit_kb * 1024 * 0.8:
            over = size > a.limit_kb * 1024
            say(p, 0, "FAIL" if over else "NOTE", "size", f"{size // 1024} KB, {'over' if over else 'near'} the {a.limit_kb:g} KB limit")
        at = [n for n, line in enumerate(md.split("\n"), 1) if LEFT.search(line)]
        if at:
            say(p, at[0], "FAIL", "left", f"{len(at)} line(s) with a placeholder left in")
        for n, line in enumerate(raw.split("\n"), 1):
            if EMAIL.search(line):
                say(p, n, "FAIL", "contact", "an email address")
            for m in PHONE.finditer(line):
                digits = re.sub(r"\D", "", m.group(0))
                if 10 <= len(digits) <= 15 and not DATE.search(m.group(0)):
                    say(p, n, "FAIL", "contact", "a phone number")
                    break
            if PERSONAL.search(line):
                say(p, n, "NOTE", "contact", "a word that suggests a personal detail: keep only name and role")
        skip, lines, in_tables, page_totals = set(), md.split("\n"), set(), set()
        for hline, head, rows in tables(md):
            in_tables |= {hline} | {n for n, _ in rows}
            si = next((i for i, h in enumerate(head) if h == cfg.get("stage_column", "stage").lower() or h.startswith("stage")), None)
            if si is None:
                continue
            body = [(n, c) for n, c in rows if si < len(c) and c[si] and not TOTAL.match(c[si])]
            if stages:
                for n, c in body:
                    if c[si].lower() not in stages:
                        say(p, n, "FAIL", "stages", f"'{c[si]}' is not one of the team's stages")
            ci = next((i for i, h in enumerate(head) if re.search(r"^(?:count|deals|opportunities|number|no\.?|#)(?!\w)|\bcount\b|number of", h)), None)
            if ci is None or not export_path:
                continue
            n_tables += 1
            skip |= {hline} | {n for n, _ in rows}
            vi = next((i for i, h in enumerate(head) if re.search(r"value|amount|pipeline", h)), None)
            above = next((lines[k] for k in range(hline - 2, -1, -1) if re.search(r"export", lines[k], re.I) and as_date(lines[k])), None)
            said = as_date(above or "")
            m = re.search(r"(\d[\d,]*)\s+opportunit\w*\s+in all", above or "", re.I)
            if m and int(m.group(1).replace(",", "")) != len(ex_rows):
                say(p, hline, "FAIL", "pipeline", f"{m.group(1)} opportunities in all; the export has {len(ex_rows)} rows")
            if said != ex_date:
                where = f"the export of {said}" if said else "no export named with a date above the table"
                say(p, hline, "FAIL", "pipeline", f"figures from {where}; the export given as the latest is {ex_date}")
            want_n, want_v = 0, 0.0
            for n, c in rows:
                if si >= len(c) or not c[si]:
                    continue
                total = bool(TOTAL.match(c[si]))
                e = [c[si], want_n, want_v] if total else ex_stage.get(c[si].lower(), [c[si], 0, 0.0])
                if not total:
                    want_n, want_v = want_n + e[1], want_v + e[2]
                got_n = num(c[ci]) if ci < len(c) else None
                if got_n is None or got_n[0] != e[1]:
                    say(p, n, "FAIL", "pipeline", f"{c[si]}: count {c[ci] if ci < len(c) else 'blank'}, the export gives {e[1]}")
                got_v = num(c[vi]) if vi is not None and vi < len(c) else None
                if vi is not None and (got_v is None or abs(got_v[0] - e[2]) > got_v[1]):
                    say(p, n, "FAIL", "pipeline", f"{c[si]}: value {c[vi] if vi < len(c) else 'blank'}, the export gives {e[2]:,.2f}")
            page_totals.add(round(want_v, 2))
            listed = {c[si].lower() for _, c in body}
            for k, (name, cnt, val) in sorted(ex_stage.items()):        # stages the table leaves out: the closed ones
                if k in listed:
                    continue
                cnt, val = recent.get(k, [0, 0.0]) if since else (cnt, val)
                page_totals.add(round(val, 2))
                said_n = re.search(r"(?<!\w)" + re.escape(name) + r"\W{1,3}(\d+)(?![\d.]|,\d)", md, re.I)
                if said_n and int(said_n.group(1)) != cnt:
                    say(p, hline, "FAIL", "pipeline", f"'{name}' count {said_n.group(1)} on the page; the export gives {cnt}"
                        + (f" closed since {since}" if since else ""))
                elif not re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", md, re.I):
                    say(p, hline, "NOTE", "pipeline", f"the export has {cnt} opportunit{'y' if cnt == 1 else 'ies'} at '{name}', which this table does not list")
        if not (prices_path or export_path):
            continue
        piped = bool(page_totals)
        cur = "|".join(re.escape(c) for c in cfg.get("currencies", ["GBP", "EUR", "USD"]))
        money = re.compile(r"(?:[£$€]|\b(?:" + cur + r")\s?)\s?\d[\d,]*(?:\.\d+)?\s?[km]?\b|\b\d[\d,]*(?:\.\d+)?\s?[km]?\s?(?:" + cur + r")\b", re.I)
        for n, line in enumerate(lines, 1):
            if n in skip:
                continue
            for m in money.finditer(line):
                v = num(m.group(0))
                n_money += 1
                key = round(v[0], 2)
                if piped and n not in in_tables:
                    if key not in totals | page_totals:
                        say(p, n, "FAIL", "pipeline", f"{m.group(0).strip()} on a pipeline page is not a stage total in the export of "
                            f"{ex_date}" + (f" (closed since {since})" if since else "") + ": a figure from an older export?")
                    continue
                if not prices_path or key in approved or key in known:
                    continue
                if key in unapproved:
                    say(p, n, "FAIL", "prices", f"{m.group(0).strip()} matches a price that is not approved: {unapproved[key]}")
                else:
                    say(p, n, "NOTE", "prices", f"{m.group(0).strip()} is not an approved price or a figure in the export: give its source")
    if stages:
        for k, (name, cnt, _) in sorted(ex_stage.items()):
            if k not in stages:
                say("(export)", 0, "FAIL", "stages", f"the export has {cnt} at '{name}', which is not one of the team's stages")

    found.sort(key=lambda f: (f[2] != "FAIL", f[0], f[1]))
    for page, line, level, check, what in found:
        print(f"{level}: {page}{':' + str(line) if line else ''}: {check}: {what}")
    if a.out:
        pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
        with open(pathlib.Path(a.out) / "sales_wiki_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows([("page", "line", "level", "check", "problem")] + found)
    fails, notes = sum(f[2] == "FAIL" for f in found), sum(f[2] == "NOTE" for f in found)
    print(f"{kind} wiki, {len(pages)} pages, {n_tables} pipeline table(s), {n_money} money figures, "
          f"export of {ex_date or 'none given'}, {fails} FAIL, {notes} NOTE")
    print("A person still reads every page: this cannot judge a claim's source, a competitor note or a detail about a person.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
