"""Checks a report draft against the house style and against the template it was copied from. Read-only.

    python3 check_style.py --in <draft.md> --template <the skill's template.md> [--style <style.json>]
                           [--people project/people.csv]

The template gives the '## ' headings in order (one ending "(optional)" may be left out), the columns of each
table, and the closed words of a column written like "Status {Green|Amber|Red}". Its front matter gives the
budgets: prose_words (all words outside tables), sentence_words, cell_words, rows (a table), items (a list).
style.json is the project's: {"spelling": "british" or "american", "avoid": ["phrase"], "prefer": {"x": "y"}}.
The phrases come from phrases.tsv beside this script. Source tags such as {S-1} are not counted or checked
here: check_facts.py checks them.

Rules (BLOCKER unless marked note):
  front       the draft's front matter lacks title, date or audience, or its kind is not the template's
  shape       a required heading is missing, a heading is not in the template, or headings are out of order
  columns     a table's columns differ from the template's, or a table where the template has none
  word        a cell outside its column's closed words
  budget      over a budget: prose words, a sentence, a cell, a table's rows, a list's items
  phrase      a stock phrase (ai, filler, reproach, praise, hedge, intensifier, jargon), a guessed he or she, or one the project avoids
              (he or she passes when the last person named before it in the line or row has it in people.csv's
              optional pronouns column, such as she/her)
  mark        a dash used as a pause, an emoji or tick, an exclamation mark, an ellipsis
  bold        bold inside a sentence (bold is only for a label that starts a line)
  open-close  an opening pleasantry or a closing offer
  restate     a sentence that says again what a table row in its own section says (the Summary may)
  leftover    a template marker, comment, TODO, TBC or <placeholder> still in the draft
  date        a date month first, with slashes, or as YYYY-MM-DD in a client document; mixed date forms (note)
  spelling    a spelling of the other variety
  question    a question outside a section for questions, decisions or what to confirm (note)
Exit 0 no blockers, 1 blockers, 2 could not run. The last line gives counts.
"""
import argparse, csv, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
TAG = re.compile(r"\s*\{[A-Z][A-Z0-9]*-[^{}]*\}")
WORDS = re.compile(r"[A-Za-z0-9]+(?:['’.,-][A-Za-z0-9]+)*")
MON = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
FULL = {"January", "February", "March", "April", "June", "July", "August", "September", "October", "November", "December"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\u2705\u274C\uFE0F]")
OPEN = re.compile(r"^(i hope|hope|trust|i am writing|i'm writing|we are writing|please find|here is|here's|"
                  r"below (is|are)|the following|thank you for your (email|message|note)|this (document|report|"
                  r"update|note|paper|email) (provides|sets out|summari[sz]es|outlines|gives|is|presents|covers))", re.I)
CLOSE = re.compile(r"(let me know|hesitate|happy to|feel free|look(ing)? forward|thanks again|many thanks|"
                   r"kind regards|best regards|best wishes|any questions)", re.I)
LEFT = re.compile(r"<!--|\bTODO\b|\bTBC\b|\bTBD\b|\[to supply\]|<[a-z][^<>\n]{0,40}>|\{[^{}]*\|[^{}]*\}|\(optional\)", re.I)
ASKING = re.compile(r"confirm|question|decision|ask", re.I)
STEMS = r"(organ|priorit|real|recogn|summar|final|minim|maxim|optim|categor|emphas|standard|util|character|author|visual|apolog|special)"
UK_US = [(STEMS + r"iz(e|es|ed|ing|ation|ations)", "-ise"), (r"analyz\w*", "analyse"),
         (r"(colo|behavio|favo|hono|labo)r(s|ed|ing)?", "-our"), (r"cent(er|ers|ered)", "centre"),
         (r"model(ed|ing)", "modelled, modelling"), (r"(travel|cancel|label)(ed|ing)", "-lled, -lling"),
         (r"fulfill(s|ment)?", "fulfil"), (r"enrollment", "enrolment"), (r"catalogs?", "catalogue"),
         (r"defense", "defence"), (r"gotten", "got")]
US_UK = [(STEMS + r"is(e|es|ed|ing|ation|ations)", "-ize"), (r"analys(e|es|ed|ing)", "analyze"),
         (r"(colo|behavio|favo|hono|labo)ur(s|ed|ing)?", "-or"), (r"cent(re|res|red)", "center"),
         (r"model(led|ling)", "modeled, modeling"), (r"(travel|cancel|label)(led|ling)", "-led, -ling"),
         (r"enrolment", "enrollment"), (r"catalogues?", "catalog"), (r"defence", "defense")]
NAMES = {"owner", "agreed by", "decided by", "asked by", "who", "our owner", "responsible", "accountable", "ref"}
STOP = set("a an the of to in on for and or but by with at from is are was were be been it its this that as we our "
           "you your they their has have had will not no all any each per than then so if".split())


def cells(line):
    return [c.strip() for c in re.split(r"\|(?![^{]*\})", line.strip().strip("|"))]


def parse(text):
    """(front matter, blocks). A block: heading, table, list, para or image, with the line it starts on."""
    lines, front, start = text.split("\n"), {}, 0
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end:
            for l in lines[1:end]:
                k, _, v = l.partition(":")
                if k.strip(): front[k.strip()] = re.sub(r"\s+#.*$", "", v).strip().strip('"')
            start = end + 1
    blocks, i = [], start
    while i < len(lines):
        l, n = lines[i], i + 1
        if not l.strip(): i += 1; continue
        if re.match(r"#{1,6} ", l):
            blocks.append({"kind": "heading", "level": len(l) - len(l.lstrip("#")), "text": l.lstrip("#").strip(), "line": n}); i += 1
        elif l.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if not re.fullmatch(r"\|?[\s:|-]+\|?", lines[i].strip()): rows.append((i + 1, cells(lines[i])))
                i += 1
            blocks.append({"kind": "table", "header": rows[0][1] if rows else [], "rows": rows[1:], "line": n})
        elif re.match(r"\s*([-*]|\d+\.)\s+", l):
            items = []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.)\s+", lines[i]):
                items.append((i + 1, re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))); i += 1
            blocks.append({"kind": "list", "items": items, "line": n})
        elif re.match(r"!\[", l.strip()):
            blocks.append({"kind": "image", "text": l.strip(), "line": n}); i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,6} |\s*\||\s*([-*]|\d+\.)\s+|!\[)", lines[i]):
                para.append(lines[i].strip()); i += 1
            blocks.append({"kind": "para", "text": " ".join(para), "line": n})
    return front, blocks


def template(path):
    front, blocks = parse(path.read_text(encoding="utf-8"))
    heads, tables, cur = [], {}, None
    for b in blocks:
        if b["kind"] == "heading" and b["level"] == 2:
            name = re.sub(r"\s*\((optional|no sources)\)", "", b["text"], flags=re.I).strip()
            heads.append((name.lower(), "(optional)" in b["text"].lower())); cur = name.lower()
        elif b["kind"] == "table" and cur:
            tables[cur] = [(re.sub(r"\s*\{.*\}", "", h).strip().lower(),
                            (re.search(r"\{(.*)\}", h).group(1).split("|") if "{" in h else None)) for h in b["header"]]
    return front, heads, tables


def phrases(style):
    out = []
    for l in (HERE / "phrases.tsv").read_text(encoding="utf-8").splitlines():
        if l.strip() and not l.startswith("#"):
            kind, where, pat, instead = l.split("\t")
            out.append((kind, where, re.compile(r"(?<![\w-])(?:" + pat + r")(?![\w-])", re.I), instead))
    for p in style.get("avoid", []):
        out.append(("project", "all", re.compile(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", re.I), "the project avoids it"))
    for p, better in style.get("prefer", {}).items():
        out.append(("project", "all", re.compile(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", re.I), better))
    return out


def stated(word, before, people):
    """Whether the last person named before a pronoun recorded it: people maps a name to 'she/her', 'he/him'."""
    named = [(m.start(), n) for n in people for m in re.finditer(re.escape(n), before)]
    forms = {"she": {"she", "her", "hers", "herself"}, "he": {"he", "him", "his", "himself"}}
    return bool(named) and word.lower() in forms.get(people[max(named)[1]].split("/")[0].strip().lower(), set())


def plain(s):
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", TAG.sub("", s)).replace("**", "")


def bold_inside(raw):
    """Bold anywhere but a label that opens the line ("**Overall: Green.** The rest")."""
    s = TAG.sub("", raw).strip()
    m = re.match(r"\*\*[^*]+\*\*", s)
    return "**" in (s[m.end():] if m else s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="draft", required=True); ap.add_argument("--template", required=True)
    ap.add_argument("--style"); ap.add_argument("--people")
    a = ap.parse_args()
    try:
        text = pathlib.Path(a.draft).read_text(encoding="utf-8")
        tfront, theads, ttables = template(pathlib.Path(a.template))
        style = json.loads(pathlib.Path(a.style).read_text(encoding="utf-8")) if a.style else {}
        people = {}   # every name, so the last person named counts even when they recorded no pronouns
        if a.people:
            with open(a.people, newline="", encoding="utf-8-sig") as f: people = {r["name"].strip(): r.get("pronouns") or "" for r in csv.DictReader(f)}
    except (OSError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    front, blocks = parse(text)
    budget = {k: int(tfront.get(k, d)) for k, d in
              (("prose_words", 250), ("sentence_words", 20), ("cell_words", 12), ("rows", 15), ("items", 6))}
    client = front.get("audience", "").lower() == "client"
    found = []
    def add(sev, rule, line, msg): found.append((sev, rule, line, msg))
    for k in ("title", "date", "audience"):
        if not front.get(k): add("BLOCKER", "front", 1, f"front matter has no {k}")
    if front.get("audience") and front["audience"].lower() not in ("client", "internal"):
        add("BLOCKER", "front", 1, "audience is client or internal")
    if tfront.get("kind") and front.get("kind") != tfront["kind"]:
        add("BLOCKER", "front", 1, f"kind is '{front.get('kind', '')}', the template's is '{tfront['kind']}'")
    # Shape: headings against the template.
    names = [n for n, _ in theads]
    for k, v in front.items():
        if LEFT.search(v): add("BLOCKER", "leftover", 1, f"front matter {k} still holds '{LEFT.search(v).group(0)}'")
    seen, pos, cur, filled = [], -1, None, {}
    for b in blocks:
        if b["kind"] == "heading" and b["level"] == 2:
            h = re.sub(r"\s*\((optional|no sources)\)", "", b["text"], flags=re.I).strip().lower(); cur = h
            filled[h] = (b["line"], 0)
            if h != b["text"].strip().lower(): add("BLOCKER", "leftover", b["line"], f"'{b['text']}': take the template's note out")
            if h not in names: add("BLOCKER", "shape", b["line"], f"'{b['text']}' is not a heading in the template")
            elif names.index(h) < pos: add("BLOCKER", "shape", b["line"], f"'{b['text']}' is out of the template's order")
            else: pos = names.index(h)
            seen.append(h)
        elif b["kind"] == "heading" and b["level"] == 1:
            add("BLOCKER", "shape", b["line"], "no '# ' heading: the title comes from the front matter")
        elif cur and b["kind"] != "heading":
            filled[cur] = (filled[cur][0], filled[cur][1] + 1)
        b["section"] = cur
    for h, (line, n) in filled.items():
        if not n: add("BLOCKER", "shape", line, f"'{h}' is empty: write None, or leave an optional heading out")
    for n, optional in theads:
        if not optional and n not in seen: add("BLOCKER", "shape", 1, f"the required heading '{n}' is missing")
    # Tables: columns, closed words, rows and cells.
    rowsets, prose_units = [], []
    for b in blocks:
        if b["kind"] == "table":
            want = ttables.get(b["section"])
            got = [TAG.sub("", h).strip().lower() for h in b["header"]]
            if want is None: add("BLOCKER", "columns", b["line"], "a table where the template has none")
            elif got != [w for w, _ in want]:
                add("BLOCKER", "columns", b["line"], f"columns are {got}; the template's are {[w for w, _ in want]}")
            if len(b["rows"]) > budget["rows"]: add("BLOCKER", "budget", b["line"], f"{len(b['rows'])} rows (budget {budget['rows']})")
            for line, row in b["rows"]:
                for j, c in enumerate(row):
                    c0 = plain(c).strip()
                    if want and got == [w for w, _ in want] and j < len(want) and want[j][1]:
                        if c0.lower() not in [v.lower() for v in want[j][1]]:
                            add("BLOCKER", "word", line, f"'{c0}' in {want[j][0]}: use one of {'/'.join(want[j][1])}")
                    if len(WORDS.findall(c0)) > budget["cell_words"]:
                        add("BLOCKER", "budget", line, f"a cell of {len(WORDS.findall(c0))} words (budget {budget['cell_words']})")
                    prose_units.append((line, c0, "cell", b["section"], " ".join(plain(x) for x in row[:j])))
                said = [c for j, c in enumerate(row) if j >= len(got) or not (got[j] in NAMES or (want and got == [w for w, _ in want] and want[j][1]))]
                rowsets.append((b["section"], {w.lower() for w in WORDS.findall(plain(" ".join(said)))} - STOP))
        elif b["kind"] == "list":
            if len(b["items"]) > budget["items"]: add("BLOCKER", "budget", b["line"], f"a list of {len(b['items'])} items (budget {budget['items']})")
            prose_units += [(line, t, "prose", b["section"], "") for line, t in b["items"]]
        elif b["kind"] == "para":
            prose_units.append((b["line"], b["text"], "prose", b["section"], ""))
    prose = [u for u in prose_units if u[2] == "prose"]
    total = sum(len(WORDS.findall(plain(u[1]))) for u in prose)
    if total > budget["prose_words"]: add("BLOCKER", "budget", 1, f"{total} words outside tables (budget {budget['prose_words']})")
    if prose and OPEN.search(plain(prose[0][1]).strip()): add("BLOCKER", "open-close", prose[0][0], "an opening pleasantry: start with the point")
    if prose and CLOSE.search(plain(prose[-1][1])): add("BLOCKER", "open-close", prose[-1][0], "a closing offer: stop when the content stops")
    table = phrases(style)
    forms = set()
    for line, raw, where, section, lead in prose_units:
        t = plain(raw)
        for kind, scope, rx, instead in table:
            if scope == "all" or where == "prose":
                for m in rx.finditer(t):
                    if not (kind == "pronoun" and stated(m.group(0), f"{lead} {t[:m.start()]}", people)):
                        add("BLOCKER", "phrase", line, f"{kind}: '{m.group(0)}' ({instead})")
        if "—" in t or re.search(r"\s[–-]\s", t): add("BLOCKER", "mark", line, "a dash used as a pause: use a full stop, a comma or a colon")
        if EMOJI.search(t): add("BLOCKER", "mark", line, "an emoji or tick: write the word (Done, Yes)")
        if "!" in t: add("BLOCKER", "mark", line, "an exclamation mark")
        if "…" in t or "..." in t: add("BLOCKER", "mark", line, "an ellipsis")
        if bold_inside(raw): add("BLOCKER", "bold", line, "bold inside a sentence: bold only a label that starts the line")
        if LEFT.search(TAG.sub("", raw)): add("BLOCKER", "leftover", line, f"'{LEFT.search(TAG.sub('', raw)).group(0)}' left in")
        if re.search(MON + r"\s+\d{1,2}(st|nd|rd|th)?\b(?!\d)", t): add("BLOCKER", "date", line, "month first: write 19 Dec")
        if re.search(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", t): add("BLOCKER", "date", line, "a date with slashes: write 19 Dec")
        if client and re.search(r"\b\d{4}-\d{2}-\d{2}\b", t): add("BLOCKER", "date", line, "YYYY-MM-DD in a client document: write 19 Dec")
        for m in re.finditer(r"\b\d{1,2}(st|nd|rd|th)?\s+(" + MON + r")\b", t):
            if m.group(2) != "May": forms.add(("ordinal " if m.group(1) else "") + ("long" if m.group(2) in FULL else "short"))
        for rx, better in (US_UK if style.get("spelling") == "american" else UK_US):
            for m in re.finditer(r"\b" + rx + r"\b", t, re.I): add("BLOCKER", "spelling", line, f"'{m.group(0)}' ({better})")
        if where == "prose":
            for s in re.split(r"(?<=[.?!])\s+(?=[A-Z0-9\"“(])", t):
                n = len(WORDS.findall(s))
                if n > budget["sentence_words"]: add("BLOCKER", "budget", line, f"a sentence of {n} words (budget {budget['sentence_words']})")
                content = {w.lower() for w in WORDS.findall(s)} - STOP
                if section != "summary" and len(content) >= 5 and any(
                        sec == section and len(content & r) >= 0.8 * len(content) for sec, r in rowsets):
                    add("BLOCKER", "restate", line, "says again what a table row says: keep one")
            if "?" in t and not ASKING.search(section or ""): add("note", "question", line, "a question here: ask it under the questions or decisions heading")
    if len(forms) > 1: add("note", "date", 1, f"dates are written {len(forms)} ways ({', '.join(sorted(forms))}): pick one")
    for sev, rule, line, msg in sorted(found, key=lambda f: (f[0] != "BLOCKER", f[2], f[1])):
        print(f"{sev} {rule} line {line}: {msg}")
    blockers = sum(1 for f in found if f[0] == "BLOCKER")
    print(f"{blockers} blockers, {len(found) - blockers} notes; {total} words outside tables (budget {budget['prose_words']})")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
