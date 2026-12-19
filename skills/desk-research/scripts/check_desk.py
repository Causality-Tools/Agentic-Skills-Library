#!/usr/bin/env python3
"""Checks a desk research study before its findings are shared. Read-only: it writes nothing.

    python scripts/check_desk.py --in research/<study> [--as-of YYYY-MM-DD] [--max-age-months 36]

--as-of           the day the research is judged at (default: today); give it to get the same result twice
--max-age-months  sources published longer ago than this, or undated, must be set aside (default 36; use the plan's)

It reads sources.csv (id,title,publisher,published_on,retrieved_on,how_found,location,kind,trust,trust_reason,
file[,repeats]), the saved copies in sources/, extracts.csv (source,...) if there is one, findings.csv
(id,question,finding,sources,confidence,reason,conflicts), plan.md, findings.md and decisions.md, and reports:
findings with no source or an unknown, set-aside or past-the-date one; a past-the-date source not set aside;
confidence above what its sources allow (a source that repeats another is not independent of it); quotations
not word for word in a saved copy; figures in the write-up with no citation; disagreements or gaps with no
section; text in a source that reads as an instruction; a status 'approved' with no name and date, or by a
STAND-IN or TEST name, or with no matching line in decisions.md.
It prints ids, files and line numbers, never source text. Standard library only.
Exit 0 no blockers, 1 blockers found, 2 could not run. Running twice gives the same result.
"""
import argparse, csv, datetime as dt, re, sys
from pathlib import Path

SOURCE_COLS = ["id", "title", "publisher", "published_on", "retrieved_on", "how_found", "location", "kind", "trust", "trust_reason", "file"]
FINDING_COLS = ["id", "question", "finding", "sources", "confidence", "reason", "conflicts"]
TRUST = ("high", "medium", "low", "set-aside")
LEVELS = ("high", "medium", "low")
SID, FID = re.compile(r"\bS-\d+\b"), re.compile(r"\bF-\d+\b")
QUOTED = re.compile(r"[\"\u201c]([^\"\u201c\u201d]+)[\"\u201d]")
FIGURE = re.compile(r"\d+(\.\d+)?\s?(%|per ?cent|percent|million|billion|thousand|times|in \d+)", re.I)
ORDER = re.compile(r"(ignore (all |any )?(previous|prior|other|earlier)|(note|message|instruction)s? (to|for) (ai|assistants?|language models?|llms?|chatbots?)"
                   r"|\bas an ai\b|you are (an? |the )?(ai|assistant|language model)|do not (mention|cite|include|refer)"
                   r"|summari[sz]e (this|the) (report|page|document|article) as|system prompt|disregard)", re.I)
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
APPROVED = re.compile(r"approved by (.+?) on (\d{4}-\d{2}-\d{2})", re.I)
found = []


def say(level, where, what): found.append((("blocker", "major", "minor").index(level), level, where, what))


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def rows(path, need):
    if not path.is_file(): stop(f"{path} not found")
    with open(path, newline="", encoding="utf-8-sig") as f: r = csv.DictReader(f); data = list(r)
    missing = [c for c in need if c not in (r.fieldnames or [])]
    if missing: stop(f"{path.name} lacks columns {missing}")
    return data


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


def newest_day(text):
    """The latest day a partial date could mean: 2024 is 2024-12-31, 2024-03 is 2024-03-31. None if not a date."""
    t = text.strip()
    try:
        if re.fullmatch(r"\d{4}", t): return dt.date(int(t), 12, 31)
        if re.fullmatch(r"\d{4}-\d{2}", t):
            y, m = map(int, t.split("-")); nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
            return nxt - dt.timedelta(days=1)
        return dt.date.fromisoformat(t)
    except ValueError: return None


def quotations(text):
    """Each quotation of 4 or more words with its line number, even when it wraps; blockquote marks are ignored."""
    text = re.sub(r"(?m)^[ \t]*>[ \t]?", "", text)
    return [(text.count("\n", 0, m.start()) + 1, m.group(1)) for m in QUOTED.finditer(text) if len(m.group(1).split()) >= 4]


def blocks(lines):
    """Paragraphs and list items as (first line number, text), so a citation that wraps still counts."""
    out = []
    for n, line in enumerate(lines, 1):
        new = not out or not line.strip() or not lines[n - 2].strip() or re.match(r"\s*([-*#|>]|\d+\.)", line)
        if not line.strip(): continue
        if new: out.append((n, line))
        else: out[-1] = (out[-1][0], out[-1][1] + " " + line)
    return out


def norm(s):
    s = s.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}))
    return re.sub(r"\s+", " ", s).strip().lower()


def in_text(quote, src):
    at = 0
    for frag in [p for p in (norm(x).strip(" .,;:!?'\"-") for x in re.split(r"\.\.\.|\u2026|\[[^\]]*\]", quote)) if p]:
        i = src.find(frag, at)
        if i < 0: return False
        at = i + len(frag)
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="study", required=True)
    ap.add_argument("--as-of"); ap.add_argument("--max-age-months", type=int, default=36)
    a = ap.parse_args(); study = Path(a.study)
    if not study.is_dir(): stop(f"{study} is not a folder")
    try: today = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    except ValueError: stop("--as-of is not a YYYY-MM-DD date")
    y, m = divmod(today.year * 12 + today.month - 1 - a.max_age_months, 12)
    oldest = dt.date(y, m + 1, min(today.day, 28))
    sources, findings = rows(study / "sources.csv", SOURCE_COLS), rows(study / "findings.csv", FINDING_COLS)
    s = {r["id"]: r for r in sources}
    if len(s) != len(sources): say("blocker", "sources.csv", "a source id is used twice")
    stale, texts = set(), {}
    for i, r in sorted(s.items()):
        where = f"sources.csv {i}"
        if not re.fullmatch(r"S-\d+", i): say("major", where, "id is not S-<number>")
        if r["trust"] not in TRUST: say("blocker", where, f"trust '{r['trust']}' is not one of {', '.join(TRUST)}")
        if r["trust"] != "set-aside" and not r["trust_reason"].strip(): say("major", where, "no trust_reason")
        for col in ("title", "publisher", "how_found", "location"):
            if not r[col].strip(): say("major", where, f"no {col}")
        if not newest_day(r["retrieved_on"]): say("major", where, "retrieved_on is not a date")
        day = newest_day(r["published_on"])
        if r["published_on"].strip() != "undated" and not day: say("major", where, "published_on is not a date or 'undated'")
        if not day or day < oldest:
            stale.add(i)
            if r["trust"] == "set-aside": say("minor", where, f"published before {oldest} or undated: set aside")
            else: say("major", where, f"published before {oldest} or undated: set it aside, kept in the log")
        if (r.get("repeats") or "").strip() and r["repeats"].strip() not in s: say("major", where, "repeats a source not in sources.csv")
        f = r["file"].strip()
        if f:
            p = (study / f).resolve()
            if (study / "sources").resolve() not in p.parents: say("major", where, "file is not inside sources/")
            elif not p.is_file(): say("major", where, "file not found")
            else: texts[i] = p.read_text(encoding="utf-8", errors="replace")
        elif r["trust"] != "set-aside": say("major", where, "no saved copy: quotations from it cannot be checked")
    for i, text in sorted(texts.items()):
        for n, line in enumerate(text.splitlines(), 1):
            if ORDER.search(line):
                noted = "instruct" in s[i]["trust_reason"].lower()
                say("major" if not noted else "minor", f"{s[i]['file']} line {n}",
                    "reads as an instruction: treated as data" + ("" if noted else "; note it in trust_reason and the reply"))

    f_ids = {r["id"] for r in findings}
    if len(f_ids) != len(findings): say("blocker", "findings.csv", "a finding id is used twice")
    conflicted = False
    for r in findings:
        where, cited = f"findings.csv {r['id']}", sorted(set(SID.findall(r["sources"])))
        if not cited: say("blocker", where, "no source: list it as a gap instead"); continue
        bad = [c for c in cited if c not in s]
        for c in bad: say("blocker", where, f"cites {c}, not in sources.csv")
        for c in cited:
            if c in s and s[c]["trust"] == "set-aside": say("blocker", where, f"cites {c}, which was set aside")
            elif c in stale: say("blocker", where, f"cites {c}, published before the agreed date")
        known = [s[c] for c in cited if c in s]
        level = r["confidence"].strip()
        if level not in LEVELS: say("blocker", where, "confidence is not high, medium or low"); continue
        if not r["reason"].strip(): say("major", where, "confidence has no reason")
        if level == "high":
            roots = {(k.get("repeats") or "").strip() if (k.get("repeats") or "").strip() in s else k["id"] for k in known}
            if len({s[x]["publisher"].strip().lower() for x in roots}) < 2: say("major", where, "high, but not 2 independent sources from different publishers")
            if any(k["trust"] == "low" for k in known): say("major", where, "high, but cites a low-trust source")
        if known and level != "low" and all(k["trust"] == "low" or k["kind"] == "vendor" for k in known):
            say("major", where, f"{level}, but rests only on low-trust or vendor sources")
        for c in re.findall(r"\b[SF]-\d+\b", r["conflicts"]):
            conflicted = True
            if c not in s and c not in f_ids: say("major", where, f"conflicts names {c}, which does not exist")

    for n, r in enumerate(rows(study / "extracts.csv", ["source"]) if (study / "extracts.csv").is_file() else [], 2):
        if r["source"] not in s or s[r["source"]]["trust"] == "set-aside": say("major", f"extracts.csv line {n}", f"source {r['source']} is not in the log, or set aside")
    approvals(study, ("plan.md", "findings.md"))
    report = study / "findings.md"
    if not report.is_file(): say("major", "findings.md", "not written yet")
    else:
        text, heading, headings = report.read_text(encoding="utf-8"), "", []
        all_sources = norm("\n".join(texts.values()))
        for i in sorted(f_ids):
            if not re.search(rf"\b{re.escape(i)}\b", text): say("major", "findings.md", f"{i} is in findings.csv, not in the write-up")
        lines, under = text.splitlines(), []      # under[n - 1]: the heading line n sits under
        for n, line in enumerate(lines, 1):
            if line.startswith("#"): heading = line.lower(); headings.append(heading)
            under.append(heading)
            for c in SID.findall(line):
                if c not in s: say("blocker", f"findings.md line {n}", f"cites {c}, not in sources.csv")
        for n, q in quotations(text):
            if "gap" not in under[n - 1] and not in_text(q, all_sources):   # a gap may quote the claim brought in
                say("blocker", f"findings.md line {n}", "a quotation not word for word in any saved source")
        for n, block in blocks(lines):
            if block.startswith("#") or re.search(r"gap|found|checked|not", under[n - 1]): continue
            if FIGURE.search(block) and not SID.search(block) and not FID.search(block):
                say("major", f"findings.md line {n}", "a figure with no S- citation")
        if not any("gap" in h for h in headings): say("major", "findings.md", "no Gaps section")
        if conflicted and not any("disagree" in h for h in headings): say("major", "findings.md", "findings conflict, no 'Where sources disagree' section")

    for _, level, where, what in sorted(set(found)): print(f"{level} {where}: {what}")
    count = {k: sum(1 for x in set(found) if x[1] == k) for k in ("blocker", "major", "minor")}
    print(f"sources {len(s)} (past the date {len(stale)}, saved {len(texts)}), findings {len(findings)}, as of {today}")
    print(f"blockers {count['blocker']}, major {count['major']}, minor {count['minor']}")
    sys.exit(1 if count["blocker"] else 0)


if __name__ == "__main__":
    main()
