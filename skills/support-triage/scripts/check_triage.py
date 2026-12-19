"""Checks one triaged batch of support tickets against the confirmed rules. Read-only unless --record.

    python check_triage.py --in operations/support/<batch> --record
    python check_triage.py --in operations/support/<batch> --rules operations/support/triage-rules.json

--record writes the fingerprint of each file in received/ to received.csv and does nothing else; it needs no
rules. The check stops (STOP unconfirmed-rules) unless the rules are confirmed with a name, a date and words,
and refuses a confirmer that reads STAND-IN or TEST.
Otherwise it checks: every ticket triaged once; categories, severities, rules, owners and flags as the rules
allow; every flag in flags.csv with the owner the rules give; groups that hold real tickets; the group rule
applied where the count in the window reaches it and nowhere else, with every ticket of such a group flagged;
duplicates given the same severity and rule; each group's severity its highest ticket's; no email, phone,
card number or value of a personal column in triage.csv notes, groups, flags, problems or summary.md; and
that received/ has not changed. Exit 0 no blockers, 1 blockers or a STOP, 2 could not run.
"""
import argparse, csv, datetime, hashlib, json, pathlib, re, sys

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
DIGITS = re.compile(r"(?<![\w])\+?\d[\d ()-]{8,}\d(?![\w])")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?(?:Z|[+-]\d{2}:?\d{2})?")   # dates and times, not phones
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def luhn(d):
    s = 0
    for i, c in enumerate(reversed(d)):
        n = int(c) * (2 if i % 2 else 1)
        s += n - 9 if n > 9 else n
    return s % 10 == 0


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), [{k: (v or "").strip() for k, v in row.items()} for row in r]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def when(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True)
    ap.add_argument("--rules")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    batch, rules_p = pathlib.Path(a.folder), pathlib.Path(a.rules or "")
    got = sorted(p for p in (batch / "received").glob("*") if p.is_file()) if (batch / "received").is_dir() else []
    if not got:
        print(f"cannot run: no files in {batch / 'received'}"); sys.exit(2)
    if a.record:
        today = datetime.date.today().isoformat()
        with open(batch / "received.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["file", "bytes", "sha256", "recorded_on"])
            for p in got: w.writerow([p.name, p.stat().st_size, sha(p), today])
        print(f"recorded {len(got)} file(s) in received.csv"); sys.exit(0)
    if not a.rules: print("cannot run: --rules is needed for the check"); sys.exit(2)
    try: rules = json.loads(rules_p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: print(f"cannot run: rules file ({e})"); sys.exit(2)
    who = str(rules.get("confirmed_by", "")).strip()
    if rules.get("confirmed") is not True or not who or "<" in who or STAND_IN.search(who) \
            or not str(rules.get("confirmed_on", "")).strip() or not str(rules.get("confirmed_words", "")).strip():
        print("STOP unconfirmed-rules: triage-rules.json needs confirmed true, a named confirmer (not a stand-in), the day and their words"); sys.exit(1)
    cols, cats, sevs = rules["columns"], rules["categories"], list(rules["severities"])
    rank = {s: i for i, s in enumerate(sevs)}
    rule_ids = {r["id"] for r in rules.get("severity_rules", [])} | {"group"}
    routing, flag_to, grp = rules["routing"], rules["flags"], rules.get("group_rule") or {}
    B = []
    if (batch / "received.csv").is_file():
        rec = {r["file"]: r["sha256"] for r in read(batch / "received.csv")[1]}
        for p in got:
            if p.name not in rec: B.append(f"received/{p.name}: not in received.csv")
            elif rec[p.name] != sha(p): B.append(f"received/{p.name}: changed since it was recorded")
    else: B.append("received.csv: missing; run with --record first")
    tickets, personal = {}, set()
    for p in got:
        if p.suffix.lower() != ".csv": continue
        fields, rows = read(p)
        if cols["id"] not in fields: print(f"cannot run: {p.name} has no column {cols['id']}"); sys.exit(2)
        for r in rows:
            tickets[r[cols["id"]]] = r
            for c in cols.get("personal", []):
                if len(r.get(c, "")) >= 4: personal.add(r[c].lower())
    need = {"triage.csv": "ticket,category,severity,rule,owner,group,flags,confidence,note",
            "groups.csv": "group,kind,tickets,count,first_seen,last_seen,problem,severity",
            "flags.csv": "ticket,flag,why,raise_to,status"}
    data = {}
    for name, want in need.items():
        if not (batch / name).is_file(): B.append(f"{name}: missing"); data[name] = []; continue
        fields, rows = read(batch / name)
        if fields != want.split(","): B.append(f"{name}: columns are {','.join(fields)}; expected {want}"); rows = []
        data[name] = rows
    tri = {}
    for r in data["triage.csv"]:
        t = r["ticket"]; w = f"triage {t}"
        if t in tri: B.append(f"{w}: triaged twice")
        tri[t] = r
        if t not in tickets: B.append(f"{w}: not in the export")
        if r["category"] not in cats: B.append(f"{w}: category '{r['category']}' is not in the rules")
        if r["severity"] not in rank: B.append(f"{w}: severity '{r['severity']}' is not in the rules")
        if r["rule"] not in rule_ids: B.append(f"{w}: rule '{r['rule']}' is not in the rules")
        if r["owner"] != "unassigned" and r["owner"] != routing.get(r["category"]):
            B.append(f"{w}: owner '{r['owner']}' is not the rules' owner for {r['category']}")
        for fl in filter(None, r["flags"].split(";")):
            if fl not in flag_to: B.append(f"{w}: flag '{fl}' is not in the rules")
        if r["confidence"] not in ("high", "low"): B.append(f"{w}: confidence is '{r['confidence']}', not high or low")
    for t in tickets:
        if data["triage.csv"] and t not in tri: B.append(f"triage {t}: in the export but not triaged")
    want_flags = {(t, fl) for t, r in tri.items() for fl in filter(None, r["flags"].split(";"))}
    have_flags = set()
    for r in data["flags.csv"]:
        have_flags.add((r["ticket"], r["flag"]))
        if r["raise_to"] != flag_to.get(r["flag"]): B.append(f"flag {r['ticket']} {r['flag']}: raise_to is not the rules' owner")
        if r["status"] not in ("raised", "taken", "not-needed"): B.append(f"flag {r['ticket']}: status '{r['status']}'")
    for t, fl in sorted(want_flags - have_flags): B.append(f"flag {t} {fl}: in triage.csv but not in flags.csv")
    for t, fl in sorted(have_flags - want_flags): B.append(f"flag {t} {fl}: in flags.csv but not in triage.csv")
    member = {}
    for g in data["groups.csv"]:
        w = f"group {g['group']}"
        ids = [x for x in g["tickets"].split(";") if x]
        if g["kind"] not in ("duplicate", "problem"): B.append(f"{w}: kind '{g['kind']}'")
        if len(ids) < 2: B.append(f"{w}: fewer than 2 tickets")
        if g["count"] != str(len(ids)): B.append(f"{w}: count {g['count']} but {len(ids)} tickets listed")
        for t in ids:
            if t in member: B.append(f"{w}: {t} is already in group {member[t]}")
            member[t] = g["group"]
            if t not in tri: B.append(f"{w}: {t} is not triaged")
            elif tri[t]["group"] != g["group"]: B.append(f"{w}: triage.csv gives {t} group '{tri[t]['group']}'")
        known = [t for t in ids if t in tri and t in tickets]
        if g["kind"] == "duplicate" and len({(tri[t]["severity"], tri[t]["rule"]) for t in known}) > 1: B.append(f"{w}: duplicates given different severities or rules")
        top = min((tri[t]["severity"] for t in known if tri[t]["severity"] in rank), key=lambda s: rank[s], default="")
        if top and g["severity"] != top: B.append(f"{w}: severity '{g['severity']}' but its highest ticket is {top}")
        if g["kind"] == "problem" and grp and known:
            times = sorted(when(tickets[t][cols["received"]]) for t in known)
            span = datetime.timedelta(hours=grp["window_hours"])
            reached = any(sum(1 for y in times if x <= y <= x + span) >= grp["min_tickets"] for x in times)
            if reached:
                low = [t for t in known if rank.get(tri[t]["severity"], 99) > rank.get(grp["raise_to"], 0)]
                if low: B.append(f"{w}: passes the group rule but {len(low)} ticket(s) are below {grp['raise_to']}")
                bare = [t for t in known if grp.get("flag", "incident") not in tri[t]["flags"].split(";")]
                if bare: B.append(f"{w}: passes the group rule but {len(bare)} ticket(s) lack the {grp.get('flag', 'incident')} flag")
            elif any(tri[t]["rule"] == "group" for t in known): B.append(f"{w}: group rule used but the window holds fewer than {grp['min_tickets']}")
    for t, r in tri.items():
        if r["group"] and t not in member: B.append(f"triage {t}: group '{r['group']}' is not in groups.csv")
    texts = [("triage.csv notes", " ".join(r["note"] for r in data["triage.csv"])),
             ("groups.csv", " ".join(r["problem"] for r in data["groups.csv"])),
             ("flags.csv", " ".join(r["why"] for r in data["flags.csv"]))]
    for name in ("summary.md", "../problems.csv"):
        p = batch / name
        if p.is_file(): texts.append((p.name, p.read_text(encoding="utf-8", errors="replace")))
        elif name == "summary.md": B.append("summary.md: missing")
    for name, t in texts:
        t = ISO.sub(" ", t); low = t.lower()
        if EMAIL.search(t): B.append(f"{name}: holds an email address")
        for m in DIGITS.findall(t):
            d = re.sub(r"\D", "", m)
            if 13 <= len(d) <= 19 and luhn(d): B.append(f"{name}: holds a card number")
            elif len(d) >= 10: B.append(f"{name}: holds a phone-like number")
        n = sum(1 for v in personal if re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", low))
        if n: B.append(f"{name}: holds {n} value(s) from personal columns")
    for b in B: print(b)
    by = lambda k: ", ".join(f"{v} {sum(1 for r in tri.values() if r[k] == v)}" for v in sorted({r[k] for r in tri.values()}))
    print(f"tickets {len(tickets)}, triaged {len(tri)}; severity {by('severity')}")
    print(f"groups {len(data['groups.csv'])}, flags {len(data['flags.csv'])}, low confidence {sum(r['confidence'] == 'low' for r in tri.values())}, unassigned {sum(r['owner'] == 'unassigned' for r in tri.values())}")
    print(f"{len(B)} blockers")
    sys.exit(1 if B else 0)


if __name__ == "__main__":
    main()
