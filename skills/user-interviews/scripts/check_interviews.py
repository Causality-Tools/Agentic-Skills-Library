#!/usr/bin/env python3
"""Checks a round of user interviews before its findings are shared. Read-only: it writes nothing.

    python scripts/check_interviews.py --in research/<study> [--private <folder>] [--for internal|public]

Run from the project folder. --private holds people.csv (id,name,contact,...), transcripts/<id>.md or .txt and,
for an unrecorded interview, interviewer-notes/<id>.md; default private/research/<study>. --for is the audience
of the findings (default internal): with public, a quote whose participant allowed only internal use is a blocker.

It reads participants.csv (id,group,interviewed_on,recorded,quote_use,withdrawn_on), notes/<id>.md, quotes.csv
(id,participant,words,where[,audience]), findings.csv (id,finding,interviews,said_by,of,against,quotes),
plan.md, guide.md, findings.md and decisions.md, and reports: quotations not word for word in the record;
quotes that consent does not allow; a withdrawn participant still used; counts that do not add up or are worded
beyond them; leading, hypothetical, price and yes-or-no questions; a status 'approved' with no name and date, or
by a STAND-IN or TEST name; names and contacts from people.csv, emails and phone numbers outside private/.
A line not marked [led] or [closed] in guide.md is linted; a transcript still kept for a withdrawn participant is
a note, not a major, once decisions.md has "deletion asked of <role> on <date>" for that id.
It prints ids, files and line numbers, never a name or a quotation. Standard library only.
Exit 0 no blockers, 1 blockers found, 2 could not run. Running twice gives the same result.
"""
import argparse, csv, re, sys
from pathlib import Path

PARTICIPANT_COLS = ["id", "group", "interviewed_on", "recorded", "quote_use", "withdrawn_on"]
USES = {"none": 0, "internal": 1, "public": 2}
PRICE = re.compile(r"\b(would you pay|how much would you pay|what would you pay)\b", re.I)
LEADING = re.compile(r"\b(don'?t you think|wouldn'?t (it|you|that)|isn'?t it|do you agree|surely|how much do you (like|love|hate)"
                     r"|how frustrating|would it help if|wouldn'?t it be)\b", re.I)
HYPO = re.compile(r"\b(would you|will you|if we (built|made|added|offered)|imagine|in the future|how likely)\b", re.I)
WHOLE = re.compile(r"\b(users|customers|people|everyone|participants|team leads|buyers) (want|need|prefer|would|will|love|hate)\b", re.I)
ALL = re.compile(r"\b(all|every|everyone|always|nobody|no one|none of them)\b", re.I)
MOST = re.compile(r"\b(most|majority|nearly all|almost all|the bulk)\b", re.I)
MANY = re.compile(r"\b(many|lots of|widely)\b", re.I)
QUOTED = re.compile(r"[\"\u201c]([^\"\u201c\u201d]+)[\"\u201d]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<![\w-])(\+?\d[\d ()-]{8,}\d)(?![\w-])")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
CLOSED = re.compile(r"^(do|did|does|is|are|was|were|have|has|had|can|could|will|should)\b(?! you (tell|show|walk|describe|talk|start|say))", re.I)
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
APPROVED = re.compile(r"approved by (.+?) on (\d{4}-\d{2}-\d{2})", re.I)
found = []


def phone(line):
    """A run of 9 or more digits with spaces, brackets or hyphens; ISO dates and date ranges never count."""
    return any(len(re.sub(r"\D", "", m)) >= 9 for m in PHONE.findall(ISO.sub(" ", line)))


def approvals(study, names):
    """Status lines: 'approved' needs 'approved by <name> on <date>', never a stand-in, with a line in decisions.md."""
    log = (study / "decisions.md").read_text(encoding="utf-8").splitlines() if (study / "decisions.md").is_file() else []
    for n, line in enumerate(log, 1):
        m = re.search(r"approved by ([^:;,.]+)", line, re.I)
        if m and STAND_IN.search(m.group(1)): say("blocker", f"decisions.md line {n}", "an approval by a stand-in or test name")
    for name in names:
        f = study / name
        status = next((l for l in f.read_text(encoding="utf-8").splitlines() if l.lower().startswith("status:")), "") if f.is_file() else ""
        if (m := APPROVED.search(status)):
            who, day = m.group(1).strip(), m.group(2)
            if STAND_IN.search(who): say("blocker", name, "status names a stand-in or test approver")
            elif not any(who.lower() in l.lower() and day in l for l in log): say("major", name, "approved, with no line in decisions.md giving that name and day")
        elif re.search(r"\bapproved\b", status, re.I) and not re.search(r"not yet approved", status, re.I):
            say("blocker", name, "status says approved with no 'approved by <name> on <date>'")


def say(level, where, what): found.append((("blocker", "major", "minor").index(level), level, where, what))


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def rows(path, need=None):
    if not path.is_file(): return []
    with open(path, newline="", encoding="utf-8-sig") as f: r = csv.DictReader(f); data = list(r)
    if need and [c for c in need if c not in (r.fieldnames or [])]: stop(f"{path.name} lacks columns {[c for c in need if c not in r.fieldnames]}")
    return data


def ids(text): return [x for x in re.split(r"[;,\s]+", text or "") if x]


def quotations(text):
    """Each quotation of 4 or more words with its line number, even when it wraps; blockquote marks are ignored."""
    text = re.sub(r"(?m)^[ \t]*>[ \t]?", "", text)
    return [(text.count("\n", 0, m.start()) + 1, m.group(1)) for m in QUOTED.finditer(text) if len(m.group(1).split()) >= 4]


def norm(s):
    s = s.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}))
    return re.sub(r"\s+", " ", s).strip().lower()


def fragments(quote):
    """The parts of a quote between cuts (... or an ellipsis) and [replaced words], trimmed of end punctuation."""
    parts = re.split(r"\.\.\.|\u2026|\[[^\]]*\]", quote)
    return [p for p in (norm(x).strip(" .,;:!?'\"-") for x in parts) if p]


def in_source(quote, text):
    at, src = 0, norm(re.sub(r"(?m)^\s*[\w ]{1,20}:\s", " ", text))
    for frag in fragments(quote):
        i = src.find(frag, at)
        if i < 0: return False
        at = i + len(frag)
    return True


def question_kind(line):
    for name, rx in (("price", PRICE), ("leading", LEADING), ("hypothetical", HYPO)):
        if rx.search(line): return name
    text = re.sub(r"^\s*([-*]|\d+\.|(interviewer|i)\s*:)?\s*", "", line, flags=re.I)
    return "yes-or-no" if "?" in line and CLOSED.search(text) else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="study", required=True)
    ap.add_argument("--private"); ap.add_argument("--for", dest="audience", choices=["internal", "public"], default="internal")
    a = ap.parse_args(); study = Path(a.study)
    if not study.is_dir(): stop(f"{study} is not a folder")
    private = Path(a.private) if a.private else Path("private/research") / study.name
    if private.resolve() == study.resolve() or study.resolve() in private.resolve().parents: stop("--private must be outside --in")
    people = rows(study / "participants.csv", PARTICIPANT_COLS)
    quotes = rows(study / "quotes.csv"); findings = rows(study / "findings.csv")
    p = {r["id"]: r for r in people}
    if len(p) != len(people): say("blocker", "participants.csv", "an id is used twice")
    withdrawn = {i for i, r in p.items() if r["withdrawn_on"].strip()}
    active = {i for i, r in p.items() if i not in withdrawn and r["interviewed_on"].strip()}
    for i, r in sorted(p.items()):
        if r["quote_use"] not in USES: say("blocker", f"participants.csv {i}", f"quote_use '{r['quote_use']}' is not none, internal or public")
        if r["recorded"] not in ("yes", "no"): say("blocker", f"participants.csv {i}", "recorded is not yes or no")
        for col in ("interviewed_on", "withdrawn_on"):
            if r[col].strip() and not DATE.match(r[col]): say("major", f"participants.csv {i}", f"{col} is not a YYYY-MM-DD date")

    def transcript(i): return next((f for f in (private / "transcripts" / f"{i}.md", private / "transcripts" / f"{i}.txt") if f.is_file()), None)

    log = (study / "decisions.md").read_text(encoding="utf-8").lower() if (study / "decisions.md").is_file() else ""
    asked = {i for i in withdrawn if any(i.lower() in l and "deletion asked of" in l and ISO.search(l) for l in log.splitlines())}
    led = {}
    for i in sorted(p):
        t = transcript(i)
        if t and p[i]["recorded"] == "no": say("blocker", f"{i}", "a transcript is kept though consent says not recorded")
        if t and i in withdrawn:
            if i in asked: say("minor", f"{i}", "withdrawn; deletion of the transcript asked, not yet done")
            else: say("major", f"{i}", "withdrawn, but the transcript is still kept: ask for its deletion and record it")
        if i in active and p[i]["recorded"] == "yes" and not t: say("major", f"{i}", "recorded, but no transcript to check quotes against")
        if not t: continue
        for n, line in enumerate(t.read_text(encoding="utf-8").splitlines(), 1):
            if re.match(r"\s*(interviewer|i)\s*:", line, re.I) and (k := question_kind(line)):
                if k == "yes-or-no": say("minor", f"transcripts/{t.name} line {n}", "yes-or-no question: mark a bare yes or no answer [closed]"); continue
                led[i] = led.get(i, 0) + 1
                say("minor", f"transcripts/{t.name} line {n}", f"{k} question: mark its answer [led] in the notes")

    def source_text(i):
        """The record quotes are checked against: the transcript; for an unrecorded interview the interviewer's own notes."""
        t = transcript(i)
        if t: return t.read_text(encoding="utf-8")
        if p.get(i, {}).get("recorded") != "no": return None
        for f in (private / "interviewer-notes" / f"{i}.md", private / "interviewer-notes" / f"{i}.txt", study / "notes" / f"{i}.md"):
            if f.is_file(): return f.read_text(encoding="utf-8")
        return None

    guide = study / "guide.md"
    if guide.is_file():
        for n, line in enumerate(guide.read_text(encoding="utf-8").splitlines(), 1):
            if "?" in line and not re.search(r"\[(led|closed)\]", line) and (k := question_kind(line)):
                say("major", f"guide.md line {n}", f"{k} wording: ask about a past instance instead")
    for f in sorted((study / "notes").glob("*.md")) if (study / "notes").is_dir() else []:
        i, text = f.stem, f.read_text(encoding="utf-8")
        if i not in p: say("major", f"notes/{f.name}", "no such participant"); continue
        if i in withdrawn: say("blocker", f"notes/{f.name}", "notes of a withdrawn participant are still here"); continue
        if led.get(i) and "[led]" not in text: say("major", f"notes/{f.name}", f"{led[i]} leading or hypothetical question(s) in the transcript, no answer marked [led]")
        if p[i]["quote_use"] == "none" and quotations(text):
            say("major", f"notes/{f.name}", "quotation marks in shared notes of a participant who allowed no quotes: paraphrase, keep the words in private/")
        src = transcript(i) or (p[i]["recorded"] == "no" and (private / "interviewer-notes" / f"{i}.md"))
        if not src or not src.is_file(): continue
        for n, q in quotations(text):
            if not in_source(q, src.read_text(encoding="utf-8")): say("blocker", f"notes/{f.name} line {n}", "a quotation not word for word in the record of the interview")

    qid = {}
    for r in quotes:
        i, where = r.get("participant", ""), f"quotes.csv {r.get('id', '?')}"
        qid[r.get("id", "")] = r
        if i not in p: say("blocker", where, "no such participant"); continue
        if i in withdrawn: say("blocker", where, "quote from a withdrawn participant"); continue
        use = USES.get(p[i]["quote_use"], 0)
        if use == 0: say("blocker", where, "consent allows no quotes from this participant")
        elif a.audience == "public" and use < 2: say("blocker", where, "consent allows internal use only, the findings are public")
        aud = (r.get("audience") or "").strip()
        if aud not in ("", "internal", "public"): say("major", where, "audience is not internal or public")
        if aud == "public" and 0 < use < 2: say("blocker", where, "marked for public use, consent allows internal use only")
        src = source_text(i)
        if src is None: say("major", where, "no transcript or verbatim notes to check against")
        elif not in_source(r.get("words", ""), src): say("blocker", where, "not word for word in the source")
    if len(qid) != len(quotes): say("blocker", "quotes.csv", "a quote id is used twice")

    for r in findings:
        f, where = r.get("finding", ""), f"findings.csv {r.get('id', '?')}"
        cited, against = ids(r.get("interviews")), ids(r.get("against"))
        for i in cited + against:
            if i not in p: say("blocker", where, f"cites {i}, no such participant")
            elif i in withdrawn: say("blocker", where, f"cites withdrawn participant {i}")
        if set(cited) & set(against): say("blocker", where, "the same interview is both for and against")
        try: said, of = int(r.get("said_by", "")), int(r.get("of", ""))
        except ValueError: say("blocker", where, "said_by or of is not a whole number"); continue
        if said != len(set(cited)): say("blocker", where, f"said_by is {said}, {len(set(cited))} interview(s) cited")
        if of > len(active) or of < said: say("blocker", where, f"of is {of}, {len(active)} participant(s) still in the study")
        if WHOLE.search(f): say("major", where, "speaks for people as a whole: say who and how many")
        if ALL.search(f) and said < of: say("major", where, f"says all or none, {said} of {of}")
        if MOST.search(f) and said * 2 <= of: say("blocker", where, f"says most, {said} of {of}")
        if MANY.search(f) and said < 3: say("major", where, f"says many, {said} of {of}")
        for q in ids(r.get("quotes")):
            if q not in qid: say("blocker", where, f"quote {q} is not in quotes.csv")
            elif qid[q].get("participant") not in cited: say("blocker", where, f"quote {q} is from an interview the finding does not cite")
    report = study / "findings.md"
    if report.is_file():
        text, words = report.read_text(encoding="utf-8"), {norm(r.get("words", "")) for r in quotes}
        for r in findings:
            if r.get("id") and not re.search(rf"\b{re.escape(r['id'])}\b", text): say("major", "findings.md", f"{r['id']} is in findings.csv, not in the write-up")
        for n, q in quotations(text):
            if norm(q) not in words: say("blocker", f"findings.md line {n}", "a quotation not in quotes.csv word for word")
        for n, line in enumerate(text.splitlines(), 1):
            if WHOLE.search(line): say("major", f"findings.md line {n}", "speaks for people as a whole: say who and how many")
            for i in withdrawn:
                if re.search(rf"\b{i}\b", line): say("blocker", f"findings.md line {n}", f"names withdrawn participant {i}")

    approvals(study, ("plan.md", "guide.md", "findings.md"))
    secrets = []
    for r in rows(private / "people.csv"):
        for col, v in r.items():
            if col != "id" and v and len(v.strip()) >= 3:
                secrets.append((v.strip(), "blocker"))
                if col == "name": secrets += [(w, "major") for w in v.split() if len(w) >= 3]
    for f in sorted(study.rglob("*")):
        if not f.is_file() or f.suffix not in (".md", ".csv", ".txt", ".json", ".html"): continue
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            where = f"{f.relative_to(study)} line {n}"
            hits = [lvl for v, lvl in secrets if re.search(rf"(?<!\w){re.escape(v)}(?!\w)", line, re.I)]
            if hits: say(min(hits, key=("blocker", "major").index), where, "a name or contact from people.csv")
            if EMAIL.search(line) or phone(line): say("blocker", where, "an email address or phone number")

    for _, level, where, what in sorted(set(found)): print(f"{level} {where}: {what}")
    count = {k: sum(1 for x in set(found) if x[1] == k) for k in ("blocker", "major", "minor")}
    print(f"participants {len(p)} (withdrawn {len(withdrawn)}), quotes {len(quotes)}, findings {len(findings)}, for {a.audience}")
    print(f"blockers {count['blocker']}, major {count['major']}, minor {count['minor']}")
    sys.exit(1 if count["blocker"] else 0)


if __name__ == "__main__":
    main()
