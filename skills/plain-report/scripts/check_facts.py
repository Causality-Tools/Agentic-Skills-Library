"""Checks that every line of a report draft rests on a source, that each number is in its source, and that the
reader may see the source. Read-only. Run from the project folder.

    python3 check_facts.py --in <draft.md> --sources <sources.csv> [<facts.csv> ...] [--log project/log]
                           [--people project/people.csv]

A tag names its sources at the end of a line or table row: {S-1}, {F-2, ACT-7}, or a transcript's lines
{M-3:41} or {M-3:41-44}. Sources and facts files have the columns id,kind,where,dated,audience,says;
audience is client (may be shown to the client) or internal. --log adds the running log (actions.csv ACT-,
decisions.csv DEC-, asks.csv ASK-), each row a source whose audience is its visibility.

Rules (BLOCKER unless marked note):
  untagged  a paragraph, list item or table row with no tag ("None" lines need none)
  unknown   a tag that names no source, or a transcript line past the transcript's end
  audience  a client document that cites an internal source
  number    a number not in the cited sources; a note only when a transcript is cited too (transcripts are
            not compared)
  log-row   a row whose Ref is a log id but whose owner, due date or status differs from the log
  name      a name in an Owner, Agreed by, Decided by, Asked by, Accepted by, Who or Our owner column not in
            people.csv
Exit 0 no blockers, 1 blockers, 2 could not run. The last line gives counts.
"""
import argparse, csv, pathlib, re, sys

TAG = re.compile(r"\{([A-Z][A-Z0-9]*-[^{}]*)\}")
REF = re.compile(r"^([A-Z][A-Z0-9]*-\d+)(?::(\d+)(?:-(\d+))?)?$")
MON = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATES = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?(?:\s*(?:to|-|–)\s*\d{1,2}(?:st|nd|rd|th)?)?\s+" + MON + r"(?:\s+\d{4})?\b|\b"
                   + MON + r"\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}\b")
NUM = re.compile(r"(?:(?<![\w.-])|(?<=[\s(|]-))\d+(?:[.,]\d+)*%?")  # a minus after a space counts; ACT-7 does not
NAMECOLS = {"name", "owner", "agreed by", "decided by", "asked by", "accepted by", "who", "our owner", "responsible", "accountable"}
LOGFILES = (("actions.csv", "ACT"), ("decisions.csv", "DEC"), ("asks.csv", "ASK"))
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def numbers(s):
    return {n.replace(",", "").rstrip("%") for n in NUM.findall(DATES.sub(" ", s))}


def load(paths, log):
    src, rows = {}, {}
    for p in paths:
        for r in csv.DictReader(open(p, newline="", encoding="utf-8")):
            src[r["id"].strip()] = {"kind": r.get("kind", ""), "where": r.get("where", ""), "audience": r.get("audience", "").strip().lower(),
                                    "says": r.get("says", "")}
    if log:
        for name, prefix in LOGFILES:
            f = pathlib.Path(log) / name
            if not f.is_file(): continue
            for r in csv.DictReader(open(f, newline="", encoding="utf-8")):
                rid = r.get("id", "").strip()
                src[rid] = {"kind": "log", "where": f"{f}#{rid}", "audience": r.get("visibility", "").strip().lower(),
                            "says": " ".join(v for k, v in r.items() if k not in ("id", "source") and v)}
                rows[rid] = r
    return src, rows


def day_month(s):
    s = s.strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", s)
    if m: return int(m.group(3)), int(m.group(2))
    m = re.match(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})", s)
    return (int(m.group(1)), MONTHS.get(m.group(2).lower())) if m else None


def units(text):
    """(line, kind, text, header) for every paragraph line, list item and table body row after the front matter."""
    lines, out, i, header = text.split("\n"), [], 0, None
    if lines and lines[0].strip() == "---":
        i = next((k for k in range(1, len(lines)) if lines[k].strip() == "---"), 0) + 1
    while i < len(lines):
        l = lines[i].strip()
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip("|").split("|")]
            if re.fullmatch(r"[\s:|-]+", l): pass
            elif header is None: header = [TAG.sub("", c).strip().lower() for c in cells]
            else: out.append((i + 1, "row", l, header, cells))
        else:
            header = None
            if l and not l.startswith("#") and not l.startswith("!["):
                out.append((i + 1, "line", re.sub(r"^([-*]|\d+\.)\s+", "", l), None, None))
        i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="draft", required=True); ap.add_argument("--sources", nargs="+", default=[])
    ap.add_argument("--log"); ap.add_argument("--people")
    a = ap.parse_args()
    try:
        text = pathlib.Path(a.draft).read_text(encoding="utf-8")
        src, logrows = load(a.sources, a.log)
        people = {r["name"].strip() for r in csv.DictReader(open(a.people, newline="", encoding="utf-8"))} if a.people else None
    except (OSError, KeyError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    client = bool(re.search(r"(?m)^audience:\s*client\s*$", text))
    found, transcripts = [], {}
    def add(sev, rule, line, msg): found.append((sev, rule, line, msg))
    for line, kind, l, header, cells in units(text):
        bare = TAG.sub("", l).strip().strip("|").strip()
        if re.match(r"(?i)none\b", bare.replace("|", " ").strip()) and len(bare.split()) <= 6: continue
        tags = [t.strip() for m in TAG.finditer(l) for t in m.group(1).split(",")]
        if not tags: add("BLOCKER", "untagged", line, f"no source: '{bare[:60]}'"); continue
        cited, compare = [], True
        for t in tags:
            m = REF.match(t)
            if not m or m.group(1) not in src: add("BLOCKER", "unknown", line, f"{{{t}}} names no source"); continue
            s = src[m.group(1)]; cited.append(s)
            if client and s["audience"] != "client":
                add("BLOCKER", "audience", line, f"{m.group(1)} is {s['audience'] or 'not marked'} and this goes to the client")
            if s["kind"] == "meeting":
                compare = False
                if m.group(2):
                    p = pathlib.Path(s["where"].split("#")[0])
                    if p not in transcripts:
                        transcripts[p] = sum(1 for _ in csv.DictReader(open(p, newline="", encoding="utf-8"))) if p.is_file() and p.suffix == ".csv" else None
                    n, last = transcripts[p], int(m.group(3) or m.group(2))
                    if n is not None and not 1 <= int(m.group(2)) <= last <= n:
                        add("BLOCKER", "unknown", line, f"{t}: the transcript has lines 1 to {n}")
        others = [s for s in cited if s["kind"] != "meeting"]
        if others:
            missing = sorted(numbers(TAG.sub("", l)) - set().union(*(numbers(s["says"]) for s in others)))
            if missing: add("BLOCKER" if compare else "note", "number", line, f"{', '.join(missing)} not in {', '.join(tags)}"
                            + ("" if compare else ": read it against the meeting lines cited"))
        elif cited and numbers(TAG.sub("", l)):
            add("note", "number", line, "numbers from a meeting are not compared: read them against the lines cited")
        if kind == "row":
            row = dict(zip(header, [TAG.sub("", c).strip() for c in cells]))
            ref = row.get("ref", "")
            if re.fullmatch(r"(ACT|DEC|ASK)-\d+", ref):
                lr = logrows.get(ref)
                if lr is None: add("BLOCKER", "log-row", line, f"{ref} is not in the log")
                else:
                    for col, key in (("owner", "owner"), ("status", "status")):
                        if col in row and key in lr and row[col].strip().lower() != lr[key].strip().lower():
                            add("BLOCKER", "log-row", line, f"{ref} {col} is '{row[col]}' here and '{lr[key]}' in the log")
                    if "due" in row and lr.get("due") and day_month(row["due"]) != day_month(lr["due"]):
                        add("BLOCKER", "log-row", line, f"{ref} due is '{row['due']}' here and {lr['due']} in the log")
            if people is not None:
                for col in NAMECOLS & set(row):
                    for name in re.split(r"[,;]\s*|\s+and\s+", row[col]):
                        if name and name.lower() not in ("none", "-", "–") and name not in people:
                            add("BLOCKER", "name", line, f"'{name}' ({col}) is not in people.csv: check the spelling with the person")
    for sev, rule, line, msg in sorted(found, key=lambda f: (f[0] != "BLOCKER", f[2])):
        print(f"{sev} {rule} line {line}: {msg}")
    blockers = sum(1 for f in found if f[0] == "BLOCKER")
    print(f"{blockers} blockers, {len(found) - blockers} notes; {len(src)} sources")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
