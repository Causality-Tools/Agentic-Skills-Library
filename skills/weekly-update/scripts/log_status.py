"""Checks the running log and counts the week from it, so the weekly update cites its numbers instead of
retyping them. Run from the project folder. Writes one file.

    python3 log_status.py --log project/log --from YYYY-MM-DD --to YYYY-MM-DD --out <update folder>
                          [--people project/people.csv] [--code <saved git log>]

The log: actions.csv, decisions.csv, asks.csv (columns in plain-report's references/drafts.md).
--code is the saved output of: git log --merges --date=short --format="%ad %s" (Claude runs git; this reads it).

Checks (BLOCKER): a file's columns; an id used twice or not ACT-, DEC- or ASK- and a number; a status outside
its list; a date not YYYY-MM-DD; an open action with no owner (one with no due date is listed, to ask); a closed row with no closed_on;
visibility not client or internal; a person not in people.csv.
Writes <out>/facts.csv (id,kind,where,dated,audience,says), WK- ids. Counts over rows the client may see have
audience client; counts that include internal rows have audience internal:
  actions done this week (and by whom), open, late; asks new, answered this week, open (and the oldest),
  answered of all asked with the median days to answer; decisions this week; merged changes this week.
Prints every late action and open ask, for the draft. Exit 0 no blockers, 1 blockers, 2 could not run.
"""
import argparse, csv, datetime as dt, pathlib, re, statistics, sys

COLS = {"actions.csv": ("ACT", "id,action,owner,due,status,raised_on,source,visibility,closed_on,notes", {"open", "done", "dropped"}),
        "decisions.csv": ("DEC", "id,decision,decided_by,decided_on,source,visibility,notes", None),
        "asks.csv": ("ASK", "id,ask,asked_by,asked_on,owner,status,answer,closed_on,source,visibility",
                     {"not started", "in progress", "done", "declined"})}
DATES = ("due", "raised_on", "closed_on", "decided_on", "asked_on")
PEOPLE = ("owner", "decided_by", "asked_by")


def day(s):
    try: return dt.date.fromisoformat(s.strip())
    except ValueError: return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True); ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--people"); ap.add_argument("--code")
    a = ap.parse_args()
    start, end, out = day(a.start), day(a.end), pathlib.Path(a.out)
    if not start or not end or start > end: print("could not run: --from and --to are YYYY-MM-DD, from first"); sys.exit(2)
    if "received" in out.resolve().parts: print("STOP received: the update folder is never inside received/"); sys.exit(1)
    log, rows, found, undated = pathlib.Path(a.log), {}, [], []
    try:
        people = {r["name"].strip() for r in csv.DictReader(open(a.people, newline="", encoding="utf-8"))} if a.people else None
        for name, (prefix, cols, statuses) in COLS.items():
            f = log / name
            rows[name] = list(csv.DictReader(open(f, newline="", encoding="utf-8"))) if f.is_file() else []
            if f.is_file():
                head = next(csv.reader(open(f, newline="", encoding="utf-8")), [])
                if head != cols.split(","): found.append(f"{name}: columns are {','.join(head)}; they should be {cols}")
            seen = set()
            for n, r in enumerate(rows[name], 2):
                rid, where = (r.get("id") or "").strip(), f"{name} row {n}"
                if not re.fullmatch(prefix + r"-\d+", rid): found.append(f"{where}: id '{rid}' is not {prefix}-<number>")
                if rid in seen: found.append(f"{where}: {rid} is used twice")
                seen.add(rid)
                if statuses and (r.get("status") or "").strip().lower() not in statuses:
                    found.append(f"{where}: status '{r.get('status')}' is not one of {', '.join(sorted(statuses))}")
                for k in DATES:
                    if (r.get(k) or "").strip() and not day(r[k]): found.append(f"{where}: {k} '{r[k]}' is not YYYY-MM-DD")
                if (r.get("visibility") or "").strip().lower() not in ("client", "internal"):
                    found.append(f"{where}: visibility is client or internal")
                status = (r.get("status") or "").strip().lower()
                if name == "actions.csv" and status == "open" and not (r.get("owner") or "").strip():
                    found.append(f"{where}: {rid} is open with no owner")
                if name == "actions.csv" and status == "open" and not (r.get("due") or "").strip():
                    undated.append(f"no due date: {rid} {r.get('action', '')} ({(r.get('owner') or '').strip()}): ask the owner")
                if status in ("done", "dropped", "declined") and not (r.get("closed_on") or "").strip():
                    found.append(f"{where}: {rid} is {status} with no closed_on")
                for k in PEOPLE:
                    if people is not None and (r.get(k) or "").strip() and r[k].strip() not in people:
                        found.append(f"{where}: {k} '{r[k].strip()}' is not in people.csv")
        merges = []
        if a.code:
            for l in pathlib.Path(a.code).read_text(encoding="utf-8").splitlines():
                m = re.match(r"(\d{4}-\d{2}-\d{2})\s+(.*)", l.strip())
                if m and start <= day(m.group(1)) <= end: merges.append(m.group(2))
    except (OSError, KeyError, csv.Error) as e:
        print(f"could not run: {e}"); sys.exit(2)
    for f in found: print(f"BLOCKER log: {f}")
    for u in undated: print(u)
    week = lambda s: (d := day(s or "")) is not None and start <= d <= end
    client = lambda r: (r.get("visibility") or "").strip().lower() == "client"
    facts = []
    def fact(where, says, audience): facts.append((where, says, audience))
    span = f"{start.isoformat()} to {end.isoformat()}"
    for audience, keep in (("client", client), ("internal", lambda r: True)):
        acts, asks, decs = [r for r in rows["actions.csv"] if keep(r)], [r for r in rows["asks.csv"] if keep(r)], [r for r in rows["decisions.csv"] if keep(r)]
        done = [r for r in acts if r["status"].strip().lower() == "done" and week(r.get("closed_on"))]
        by = {}
        for r in done: by[r["owner"].strip()] = by.get(r["owner"].strip(), 0) + 1
        who = "; ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda x: (-x[1], x[0])))
        still = [r for r in acts if r["status"].strip().lower() == "open"]
        late = [r for r in still if day(r.get("due") or "") and day(r["due"]) < end]
        fact("project/log/actions.csv", f"Actions done {span}: {len(done)}" + (f" ({who})" if who else "") +
             f"; open: {len(still)}; late: {len(late)}", audience)
        new = [r for r in asks if week(r.get("asked_on"))]
        answered = [r for r in asks if r["status"].strip().lower() == "done" and week(r.get("closed_on"))]
        waiting = [r for r in asks if r["status"].strip().lower() in ("not started", "in progress")]
        oldest = max(((end - day(r["asked_on"])).days for r in waiting if day(r.get("asked_on") or "")), default=0)
        closed = [r for r in asks if r["status"].strip().lower() == "done" and day(r.get("closed_on") or "") and day(r.get("asked_on") or "")
                  and day(r["closed_on"]) <= end]
        days = [(day(r["closed_on"]) - day(r["asked_on"])).days for r in closed]
        asked = [r for r in asks if day(r.get("asked_on") or "") and day(r["asked_on"]) <= end]
        fact("project/log/asks.csv", f"Asks {span}: new {len(new)}; answered {len(answered)}; open {len(waiting)}"
             + (f", the oldest {oldest} days" if waiting else ""), audience)
        if asked:
            fact("project/log/asks.csv", f"Asks answered to {end.isoformat()}: {len(closed)} of {len(asked)}"
                 + (f"; median {statistics.median(days):g} days from asked to answered" if days else ""), audience)
        fact("project/log/decisions.csv", f"Decisions {span}: {sum(1 for r in decs if week(r.get('decided_on')))}", audience)
        if audience == "client":
            for r in late: print(f"late: {r['id']} {r['action']} ({r['owner']}, due {r['due']})")
            for r in waiting: print(f"open ask: {r['id']} {r['ask']} (asked {r['asked_on']} by {r['asked_by']}; {r['status']})")
    if a.code: fact(a.code, f"Changes merged {span}: {len(merges)}", "client")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "kind", "where", "dated", "audience", "says"])
        for n, (where, says, audience) in enumerate(facts, 1): w.writerow([f"WK-{n}", "fact", where, end.isoformat(), audience, says])
    print(f"{len(found)} blockers; {len(facts)} facts written to {out / 'facts.csv'}")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
