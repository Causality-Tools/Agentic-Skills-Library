#!/usr/bin/env python3
"""Checks one incident's folder: sources unchanged, timeline times consistent, no roster name in the review.

    python scripts/check_timeline.py --in operations/incidents/<id> [--record] [--on YYYY-MM-DD] [--names <file>]

--record  the only write: adds a line to <id>/received.csv (file,bytes,sha256,recorded_on) for each file in
          received/ not listed yet. A line already there is never changed; nothing is written inside received/.
--on      the date --record writes (default: today)
--names   a file of people's names from the roster, one per line, with any handle a source uses (keep it in
          private/). A full name, or any part of one 3 letters or longer (a first name alone), found in review.md,
          timeline.csv, actions.csv or impact.* is a blocker.

Checks timeline.csv: the 9 columns in order; n unique whole numbers; when_utc ISO with Z; utc_offset +HH:MM; the
clock and date in as_written (yyyy-mm-dd, or dd/mm/yyyy in either order) equal when_utc shifted by utc_offset; source is a file in
received/ and ref starts with it and '#'; kind and milestone allowed; each milestone at most once and in order;
rows in time order. Checks actions.csv (a blank owner or due date is "waiting for the person" while the review
is a draft), review.md's sections and status, and decisions.md's approval lines
(- yyyy-mm-dd | review approved | <name>, <role> | "<their words>"); an approved review needs one. A name or
owner written as STAND-IN or TEST is refused (in the name, in any case). Prints the minutes between clock points, to one decimal.
Standard library only. Exit 0 no blockers, 1 blockers, 2 could not run.
Reads only, unless --record. Running twice gives the same result.
"""
import argparse, csv, datetime as dt, hashlib, re, sys
from pathlib import Path

TIMELINE = ["n", "when_utc", "as_written", "utc_offset", "source", "ref", "kind", "what", "milestone"]
ACTIONS = ["id", "action", "addresses", "owner_role", "due", "done_when", "status"]
RECEIVED = ["file", "bytes", "sha256", "recorded_on"]
KINDS = ["log", "alert", "chat", "change", "ticket", "note"]
MILESTONES = ["impact-start", "detected", "acknowledged", "mitigated", "resolved"]
STATUSES = ["open", "done", "dropped"]
SECTIONS = ["## Summary", "## Impact", "## Times", "## Timeline", "## Where sources disagree",
            "## Contributing causes", "## What went well", "## Actions"]
UTC = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(\.\d+)?Z$")
OFFSET = re.compile(r"^([+-])(\d{2}):(\d{2})$")
CLOCK = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?::(\d{2}))?(?![\d:])")
ISODAY, SLASHDAY = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)"), re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
STANDIN = re.compile(r"(?<![\w-])(STAND-IN|TEST)(?![\w-])")
NAME_STANDIN = re.compile(r"(?<![\w-])(stand-in|test)(?![\w-])", re.I)  # in a name, any case
APPROVAL = re.compile(r'^- (\d{4}-\d{2}-\d{2}) \| ([^|]+?) \| ([^|]+?) \| "(.+)"\s*$')


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def read_csv(path, columns):
    with open(path, newline="", encoding="utf-8-sig") as f: rows = list(csv.reader(f))
    if not rows or [c.strip() for c in rows[0]] != columns:
        stop(f"{path.name} must have exactly these columns, in this order: {','.join(columns)}")
    return [dict(zip(columns, [c.strip() for c in r] + [""] * len(columns)), _line=i)
            for i, r in enumerate(rows[1:], 2) if any(c.strip() for c in r)]


def check_received(folder, record, on, add):
    src, listing = folder / "received", folder / "received.csv"
    if not src.is_dir(): stop(f"{src} is not there: copy the sources into it first")
    here = {p.relative_to(src).as_posix(): p for p in sorted(src.rglob("*")) if p.is_file() and not p.name.startswith(".")}
    known = {r["file"]: r for r in read_csv(listing, RECEIVED)} if listing.is_file() else {}
    new = [n for n in here if n not in known]
    if record and new:
        fresh = not listing.is_file()
        with open(listing, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            if fresh: w.writerow(RECEIVED)
            for n in new:
                row = [n, str(here[n].stat().st_size), sha256(here[n]), on]
                w.writerow(row); known[n] = dict(zip(RECEIVED, row))
    for n, p in here.items():
        if n not in known: add("blocker", n, "not recorded in received.csv: run with --record")
        elif known[n]["sha256"] != sha256(p) or known[n]["bytes"] != str(p.stat().st_size):
            add("blocker", n, "changed since it was recorded: sources are never edited")
    for n in known:
        if n not in here: add("blocker", n, "recorded in received.csv but missing from received/")
    return set(here)


def check_timeline(folder, files, add, record=False):
    path = folder / "timeline.csv"
    if not path.is_file(): add("note" if record else "blocker", "timeline.csv", "not there yet"); return {}
    rows, seen, marks, last = read_csv(path, TIMELINE), set(), {}, None
    for r in rows:
        w = f"timeline.csv line {r['_line']}"
        if not r["n"].isdigit() or r["n"] in seen: add("blocker", w, f"n '{r['n']}' is not a new whole number")
        seen.add(r["n"])
        m, o = UTC.match(r["when_utc"]), OFFSET.match(r["utc_offset"])
        if not m: add("blocker", w, f"when_utc '{r['when_utc']}' is not ISO with Z"); continue
        if not o: add("blocker", w, f"utc_offset '{r['utc_offset']}' is not +HH:MM"); continue
        when = dt.datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}")
        shift = dt.timedelta(hours=int(o.group(2)), minutes=int(o.group(3))) * (1 if o.group(1) == "+" else -1)
        local = when + shift
        clocks = CLOCK.findall(r["as_written"])
        if re.fullmatch(r"\d{10}|\d{13}", r["as_written"]):   # epoch seconds or milliseconds: always UTC
            epoch = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=int(r["as_written"][:10]))
            if epoch != when.replace(microsecond=0): add("blocker", w, f"epoch {r['as_written']} is {epoch:%Y-%m-%dT%H:%M:%S}Z, not when_utc")
        elif not clocks: add("blocker", w, "as_written holds no clock time")
        else:
            h, mi, s = clocks[0]
            if (int(h), int(mi)) != (local.hour, local.minute) or (s and int(s) != local.second):
                add("blocker", w, f"as_written '{r['as_written']}' at {r['utc_offset']} is "
                                  f"{local:%H:%M:%S}, not what when_utc says")
        day, slash = ISODAY.search(r["as_written"]), SLASHDAY.search(r["as_written"])
        if day and day.group(1) != f"{local:%Y-%m-%d}": add("blocker", w, f"the date in as_written is not {local:%Y-%m-%d}")
        if slash and not day:
            a, b, y = map(int, slash.groups())
            if (local.year, local.month, local.day) not in ((y, b, a), (y, a, b)):
                add("blocker", w, f"the date in as_written is not {local:%d/%m/%Y}")
        if r["source"] not in files: add("blocker", w, f"source '{r['source']}' is not a file in received/")
        if not r["ref"].startswith(r["source"] + "#") or r["ref"] == r["source"] + "#":
            add("blocker", w, "ref must be <source>#<line or row>")
        if r["kind"] not in KINDS: add("blocker", w, f"kind '{r['kind']}' is not one of {', '.join(KINDS)}")
        if not r["what"]: add("blocker", w, "what is empty")
        if r["milestone"]:
            if r["milestone"] not in MILESTONES: add("blocker", w, f"milestone '{r['milestone']}' is not one of {', '.join(MILESTONES)}")
            elif r["milestone"] in marks: add("blocker", w, f"{r['milestone']} is marked twice")
            else: marks[r["milestone"]] = (when, r["n"])
        if last and when < last: add("major", w, "out of time order")
        last = when
    placed = [k for k in MILESTONES if k in marks]
    for a, b in zip(placed, placed[1:]):
        if marks[b][0] < marks[a][0]: add("blocker", "timeline.csv", f"{b} (row {marks[b][1]}) is before {a} (row {marks[a][1]})")
    for k in MILESTONES:
        if k not in marks: add("major", "timeline.csv", f"no row is marked {k}: the review must say why")
    return marks


def check_rest(folder, names, add):
    review, actions, decisions = folder / "review.md", folder / "actions.csv", folder / "decisions.md"
    text = review.read_text(encoding="utf-8") if review.is_file() else ""
    m = re.search(r"\*\*Status:\*\*\s*(\w+)", text)
    approved = bool(m) and m.group(1).lower() == "approved"
    if actions.is_file():
        waiting = 0
        for r in read_csv(actions, ACTIONS):
            w = f"actions.csv line {r['_line']}"
            for c in ("id", "action", "addresses", "done_when"):
                if not r[c]: add("blocker", w, f"{c} is empty")
            if STANDIN.search(r["owner_role"]): add("blocker", w, f"owner '{r['owner_role']}' is a stand-in, not a role the person gave")
            if not r["owner_role"] or not r["due"]:
                if approved: add("blocker", w, "an approved review has an action with no owner or no due date")
                else: waiting += 1
            if r["due"]:
                try: dt.date.fromisoformat(r["due"])
                except ValueError: add("blocker", w, f"due '{r['due']}' is not a yyyy-mm-dd date")
            if r["status"] not in STATUSES: add("blocker", w, f"status '{r['status']}' is not one of {', '.join(STATUSES)}")
        if waiting: add("waiting for the person", "actions.csv", f"{waiting} action(s) need an owner or a due date from the person")
    if review.is_file():
        for s in SECTIONS:
            if s not in text: add("blocker", "review.md", f"has no '{s}' section")
        if re.search(r"<[a-z][^>\n]*>", text): add("major", "review.md", "still holds template guidance in angle brackets")
    approvals = []
    if decisions.is_file():
        for i, line in enumerate(decisions.read_text(encoding="utf-8").splitlines(), 1):
            if not line.startswith("- "): continue
            d = APPROVAL.match(line)
            if not d: add("major", f"decisions.md line {i}", 'not in the form - yyyy-mm-dd | <decision> | <name>, <role> | "<words>"'); continue
            who = d.group(3)
            if NAME_STANDIN.search(who.split(",")[0]) or STANDIN.search(who): add("blocker", f"decisions.md line {i}", f"'{who}' is a stand-in: an approval needs the person's own name")
            elif "," not in who or not who.split(",")[0].strip(): add("blocker", f"decisions.md line {i}", f"'{who}' needs the person's name and role: ask for the name")
            elif "review approved" in d.group(2).lower(): approvals.append(i)
    if approved and not approvals:
        add("blocker", "review.md", "marked approved with no approval line in decisions.md")
    if names:
        targets = [p for p in [review, folder / "timeline.csv", actions, *folder.glob("impact.*")] if p.is_file()]
        for name in names:
            parts = [x for x in re.split(r"\s+", name) if len(x) >= 3 and x != name]
            pat = re.compile(r"(?<!\w)(?:(?i:" + re.escape(name) + ")" + "".join("|" + re.escape(x) for x in parts) + r")(?!\w)")
            for p in targets:
                hits = len(pat.findall(p.read_text(encoding="utf-8", errors="replace")))
                if hits: add("blocker", p.name, f"a name from the roster, or part of one, appears {hits} time(s): use the role")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--on", default=dt.date.today().isoformat())
    ap.add_argument("--names")
    a = ap.parse_args()
    folder = Path(a.folder)
    if not folder.is_dir(): stop(f"{folder} is not a folder")
    names = []
    if a.names:
        p = Path(a.names)
        if not p.is_file(): stop(f"{p} is not there")
        names = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    found = []
    add = lambda sev, where, what: found.append((sev, where, what))
    files = check_received(folder, a.record, a.on, add)
    marks = check_timeline(folder, files, add, a.record)
    check_rest(folder, names, add)
    for sev, where, what in found: print(f"{sev}: {where}: {what}")
    def gap(x, y):
        return f"{(marks[y][0] - marks[x][0]).total_seconds() / 60:.1f} min" if x in marks and y in marks else "not placed"
    print(f"time to detect {gap('impact-start', 'detected')}; to acknowledge {gap('detected', 'acknowledged')}; "
          f"to mitigate {gap('impact-start', 'mitigated')}; to resolve {gap('impact-start', 'resolved')}")
    blockers = sum(1 for f in found if f[0] == "blocker")
    print(f"{len(files)} sources, {len(found)} findings, {blockers} blockers")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
