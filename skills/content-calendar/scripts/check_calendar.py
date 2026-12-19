"""Checks a marketing content calendar against its dates, messages and claims register. Reads only.

Run: python scripts/check_calendar.py --in marketing/calendar.csv --dates marketing/dates.csv
         --messages <wiki>/Messages.md --register <wiki>/Claims-and-Proof.md
         [--config marketing/content-calendar.json] [--out <folder>] [--today YYYY-MM-DD]

calendar.csv: id,title,audience,message,format,channel,owner,draft_due,publish_on,tied_to,claims,status,notes
dates.csv:    id,what,kind,date,source,checked_on      (kind: release, event, deadline or quiet)
Messages.md:  the messages as '### Message 1: ...' (written M1 in the calendar) and per-message tables whose first
              column is 'Audience', which give the audiences.
  fields     every column there; title, format, channel and a known status filled; dates written YYYY-MM-DD;
             draft_due not after publish_on; an id used twice
  owner      no owner
  message    a message that is not on the Messages page; an audience that is not on it
  claims     a claim id not in the register, without a named approver (never the assistant, never a 'TEST' or
             'STAND-IN' entry) and date, or past 'review by' on publish_on
  dates      tied_to not in dates.csv; a date not checked against its source in 'stale_days' days, or with a
             'checked_on' in the future; an item tied to a release that publishes before the release
  clash      two items on one channel on one day; an item on a 'quiet' date
  slipping   a draft past its due day and not yet written; publishing within 'soon_days' and not approved;
             a publish day passed and not published; (NOTE) a draft due fewer than 'lead_days' before publishing
  balance    (NOTE) an audience or message with no item; one with more than 'max_share' of the items
Items with status 'dropped' are skipped. --config (JSON, all optional): {"stale_days": 14, "soon_days": 7, "max_share": 0.5, "lead_days": null}
--out writes calendar_check.csv (id,level,check,problem). Exit 0 pass, 1 a check failed, 2 could not run.
"""
import argparse, collections, csv, datetime, json, pathlib, re, sys

COLS = "id,title,audience,message,format,channel,owner,draft_due,publish_on,tied_to,claims,status,notes".split(",")
DCOLS = "id,what,kind,date,source,checked_on".split(",")
STATUS = ["idea", "planned", "drafting", "review", "approved", "published", "dropped"]
RCOLS = ["id", "claim", "proof", "source", "approved by", "date"]
EMPTY = {"", "-", "?", "tbc", "tbd", "todo", "pending", "n/a", "none", "draft"}
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
NOT_A_PERSON = {"claude", "claude code", "assistant", "the assistant", "ai", "model", "agent", "auto"}
CLAIM = re.compile(r"\bC-\d{3,}\b")


def read_csv(path, cols):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows, head = list(reader), reader.fieldnames or []
    lack = [c for c in cols if c not in head]
    if lack:
        raise ValueError(f"{path} lacks the column(s): {', '.join(lack)}")
    return [{k: (v or "").strip() for k, v in r.items()} for r in rows]


def cells(line):
    return [c.replace("`", "").strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(md):
    lines, out, i = md.split("\n"), [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, j = [h.lower().strip("*_ ") for h in cells(lines[i])], [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append(cells(lines[j]) + [""] * len(head)); j += 1
            out.append((head, rows)); i = j
        else:
            i += 1
    return out


def day(v):
    try:
        return datetime.date.fromisoformat(v.strip())
    except (ValueError, AttributeError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    for k in ("--dates", "--messages", "--register"):
        ap.add_argument(k, required=True)
    ap.add_argument("--config"); ap.add_argument("--out"); ap.add_argument("--today")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    a = ap.parse_args()
    try:
        cfg = {"stale_days": 14, "soon_days": 7, "max_share": 0.5, "lead_days": None}
        if a.config:
            cfg.update(json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")))
        today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
        items, dates = read_csv(a.src, COLS), read_csv(a.dates, DCOLS)
        msg_md, reg_md = pathlib.Path(a.messages).read_text(encoding="utf-8"), pathlib.Path(a.register).read_text(encoding="utf-8")
        reg = next(((h, r) for h, r in tables(reg_md) if all(c in h for c in RCOLS)), None)
        if reg is None:
            raise ValueError("the register has no table with the columns " + ", ".join(RCOLS))
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    found = []
    say = lambda iid, level, check, what: found.append((iid, level, check, what))

    messages = {f"M{n}" for n in re.findall(r"^###\s+Message\s+(\d+)\b", msg_md, re.M | re.I)}
    audiences = {r[0].lower(): r[0] for h, rows in tables(msg_md) if h and h[0] == "audience" for r in rows if r[0]}
    register = {}
    for r in reg[1]:
        row = dict(zip(reg[0], r))
        lack = [c for c in RCOLS[1:] if row[c].lower() in EMPTY]
        if row["approved by"].lower() in NOT_A_PERSON or STAND_IN.search(row["approved by"]):
            lack.append("approved by (a named person, never the assistant or a test stand-in)")
        register[row["id"].strip("[]* ")] = (lack, day(row.get("review by", "")))
    known = {}
    for d in dates:
        when, checked = day(d["date"]), day(d["checked_on"])
        if when is None:
            say(d["id"], "FAIL", "dates", f"dates.csv: '{d['what']}' has no date written YYYY-MM-DD")
        if not d["source"]:
            say(d["id"], "FAIL", "dates", f"dates.csv: '{d['what']}' has no source to check it against")
        if checked and checked > today:
            say(d["id"], "FAIL", "dates", f"dates.csv: '{d['what']}' has checked_on {checked}, which is in the future")
        elif checked is None or (today - checked).days > cfg["stale_days"]:
            say(d["id"], "FAIL", "dates", f"dates.csv: '{d['what']}' not checked against its source in {cfg['stale_days']} days")
        known[d["id"]] = (d["kind"].lower(), when, d["what"])

    live, seen, slots = [], set(), collections.defaultdict(list)
    for r in items:
        iid = r["id"] or "(no id)"
        if iid in seen:
            say(iid, "FAIL", "fields", "this id is used twice")
        seen.add(iid)
        st = r["status"].lower()
        if st not in STATUS:
            say(iid, "FAIL", "fields", f"status '{r['status']}' is not one of {', '.join(STATUS)}")
        if st == "dropped":
            continue
        live.append(r)
        for c in ("title", "format", "channel"):
            if not r[c]:
                say(iid, "FAIL", "fields", f"no {c}")
        if not r["owner"] or r["owner"].lower() in EMPTY:
            say(iid, "FAIL", "owner", "no owner")
        if r["message"] not in messages:
            say(iid, "FAIL", "message", f"message '{r['message'] or '(blank)'}' is not on the Messages page ({', '.join(sorted(messages)) or 'none found'})")
        if audiences and r["audience"].lower() not in audiences:
            say(iid, "FAIL", "message", f"audience '{r['audience'] or '(blank)'}' is not on the Messages page")
        due, pub = day(r["draft_due"]), day(r["publish_on"])
        if pub is None:
            say(iid, "FAIL", "fields", "publish_on is not a date written YYYY-MM-DD")
        if due is None and st not in ("approved", "published"):
            say(iid, "FAIL", "fields", "draft_due is not a date written YYYY-MM-DD")
        if due and pub and due > pub:
            say(iid, "FAIL", "fields", f"draft_due {due} is after publish_on {pub}")
        elif due and pub and cfg["lead_days"] and (pub - due).days < cfg["lead_days"]:
            say(iid, "NOTE", "slipping", f"draft due {(pub - due).days} days before publishing; the agreed lead is {cfg['lead_days']}")
        for cid in CLAIM.findall(r["claims"]):
            if cid not in register:
                say(iid, "FAIL", "claims", f"{cid} is not in the claims register")
            elif register[cid][0]:
                say(iid, "FAIL", "claims", f"{cid} lacks: {', '.join(register[cid][0])}")
            elif register[cid][1] and register[cid][1] < max(today, pub or today):
                say(iid, "FAIL", "claims", f"{cid} is past its review date {register[cid][1]} by the day it publishes")
        for t in [x for x in re.split(r"[;,\s]+", r["tied_to"]) if x]:
            if t not in known:
                say(iid, "FAIL", "dates", f"tied to {t}, which is not in dates.csv")
            elif known[t][0] == "release" and pub and known[t][1] and pub < known[t][1]:
                say(iid, "FAIL", "dates", f"publishes {pub}, before the release it is tied to ({known[t][2]}, {known[t][1]})")
        if pub:
            slots[(r["channel"].lower(), pub)].append(iid)
            for k, when, what in known.values():
                if k == "quiet" and when == pub:
                    say(iid, "FAIL", "clash", f"publishes {pub}, a quiet date ({what})")
        if due and due < today and st in ("idea", "planned", "drafting"):
            say(iid, "FAIL", "slipping", f"draft was due {due} and the item is still '{st}'")
        if pub and pub < today and st != "published":
            say(iid, "FAIL", "slipping", f"publish day {pub} has passed and the item is '{st}'")
        elif pub and (pub - today).days <= cfg["soon_days"] and st not in ("approved", "published"):
            say(iid, "FAIL", "slipping", f"publishes in {(pub - today).days} days and is still '{st}'")
    for (ch, when), ids in sorted(slots.items()):
        if len(ids) > 1:
            for iid in ids:
                say(iid, "FAIL", "clash", f"{len(ids)} items on channel '{ch}' on {when}: {', '.join(ids)}")

    n = len(live)
    for label, keys, counts in (("audience", list(audiences.values()), collections.Counter(r["audience"].lower() for r in live)),
                                ("message", sorted(messages), collections.Counter(r["message"].lower() for r in live))):
        for k in keys:
            c = counts.get(k.lower(), 0)
            if c == 0:
                say("-", "NOTE", "balance", f"{label} '{k}' has no item")
            elif n and c / n > cfg["max_share"]:
                say("-", "NOTE", "balance", f"{label} '{k}' has {c} of {n} items, over {cfg['max_share']:.0%}")

    found.sort(key=lambda f: (f[0] == "-", f[0], f[2]))
    for iid, level, check, what in found:
        print(f"{level}: {iid}: {check}: {what}")
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "calendar_check.csv", "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh, lineterminator="\n").writerows([("id", "level", "check", "problem")] + found)
    fails, notes = sum(f[1] == "FAIL" for f in found), sum(f[1] == "NOTE" for f in found)
    print(f"{len(items)} items ({n} not dropped), {len(dates)} dates, {len(messages)} messages, {len(audiences)} audiences, {fails} FAIL, {notes} NOTE")
    print("A person still checks each date against its source and each piece against its message: this reads the files only.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
