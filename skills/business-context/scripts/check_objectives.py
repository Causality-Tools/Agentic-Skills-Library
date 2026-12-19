"""Checks a project's objectives - each with a measure that names what is counted, a baseline, a numeric target, a
by date, a named owner and a status that agrees with the latest value - and, with --record, writes facts.csv so a
report cites the numbers instead of retyping them. Read-only unless --record. Run from the project folder.

    python3 check_objectives.py --in analysis/context [--people project/people.csv] [--log project/log]
                                [--on YYYY-MM-DD] [--audience client|internal] [--record]

objectives.csv: id,objective,measure,baseline,target,by,owner,current,current_on,source,status
  id O-1, O-2...; baseline a number or "Not measured" (then source names the ACT- action that will measure it);
  target a number (a unit, % or currency sign may stand beside it); by and current_on YYYY-MM-DD;
  status On track, At risk, Off track, Met or Not started.
Rules (BLOCKER unless marked note):
  columns   a column missing; an id that is not O-<n> or is used twice
  measure   blank, or naming no unit or count (days, hours, %, number of, score, a currency...)
  baseline  neither a number nor "Not measured"; "Not measured" with no ACT- action in source, or none in the log
  target    not a number, or the same as the baseline
  by        not a date; past and not Met (note)
  owner     blank, or not in people.csv
  current   a value with no date, a date after --on, or not a number
  status    not one of the five; Met while the value falls short; not Met once the value reaches the target;
            On track while the value is worse than the baseline
  source    blank
--record writes <in>/facts.csv (OBJ-n for O-n, and OBJ-0 the count by status) only when there are no blockers.
--audience (client unless set) is the audience written on each fact: internal when the objectives are not shared.
STOP received   --record and --in is inside a received/ folder.
Exit 0 no blockers, 1 blockers, 2 could not run. The last line gives counts.
"""
import argparse, csv, datetime, pathlib, re, sys
from decimal import Decimal, InvalidOperation

COLS = ["id", "objective", "measure", "baseline", "target", "by", "owner", "current", "current_on", "source", "status"]
STATUS = ["On track", "At risk", "Off track", "Met", "Not started"]
UNIT = re.compile(r"(?i)\b(days?|hours?|minutes?|weeks?|months?|years?|per ?cent|percentage|share|proportion|number|count|"
                  r"score|rate|ratio|cost|spend|per|times?)\b|[%£$€\d]")
NUMBER = re.compile(r"^[£$€]?\s*(-?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:%|[A-Za-z][A-Za-z ]{0,24})?$")


def num(s):
    m = NUMBER.match((s or "").strip())
    if not m: return None
    try: return Decimal(m.group(1).replace(",", ""))
    except InvalidOperation: return None


def date(s):
    try: return datetime.date.fromisoformat((s or "").strip())
    except ValueError: return None


def show(d):
    return format(d.normalize(), "f") if d is not None else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--people"); ap.add_argument("--log")
    ap.add_argument("--on"); ap.add_argument("--audience", default="client", choices=["client", "internal"])
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    folder = pathlib.Path(a.folder)
    on = date(a.on) if a.on else datetime.date.today()
    if a.record and "received" in folder.resolve().parts:
        print("STOP received: facts are never written inside a received/ folder"); sys.exit(1)
    try:
        with open(folder / "objectives.csv", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f); rows = list(reader); header = reader.fieldnames or []
        people = {r["name"].strip() for r in csv.DictReader(open(a.people, newline="", encoding="utf-8"))} if a.people else None
        actions = None
        if a.log and (pathlib.Path(a.log) / "actions.csv").is_file():
            actions = {r["id"].strip() for r in csv.DictReader(open(pathlib.Path(a.log) / "actions.csv", newline="", encoding="utf-8"))}
    except (OSError, KeyError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    if on is None: print("could not run: --on is not a date (YYYY-MM-DD)"); sys.exit(2)
    found = []
    def add(sev, oid, msg): found.append((sev, oid, msg))
    missing = [c for c in COLS if c not in header]
    if missing:
        print(f"BLOCKER columns: objectives.csv lacks {', '.join(missing)}"); print("1 blockers, 0 notes; 0 objectives"); sys.exit(1)
    seen, facts, count = set(), [], {s: 0 for s in STATUS}
    for r in rows:
        r = {k: (v or "").strip() for k, v in r.items()}
        oid = r["id"]
        if not re.fullmatch(r"O-\d+", oid): add("BLOCKER", oid or "(blank)", "id is not O-<n>")
        if oid in seen: add("BLOCKER", oid, "id used twice")
        seen.add(oid)
        if not r["measure"]: add("BLOCKER", oid, "no measure: say what is counted")
        elif not UNIT.search(r["measure"]): add("BLOCKER", oid, f"measure '{r['measure']}' names no unit or count (days, %, number of...)")
        base, target, cur = num(r["baseline"]), num(r["target"]), num(r["current"])
        unmeasured = r["baseline"].lower() == "not measured"
        if base is None and not unmeasured: add("BLOCKER", oid, f"baseline '{r['baseline']}' is neither a number nor Not measured")
        if unmeasured:
            acts = re.findall(r"ACT-\d+", r["source"])
            if not acts: add("BLOCKER", oid, "baseline Not measured: source must name the ACT- action that will measure it")
            elif actions is not None and not set(acts) & actions: add("BLOCKER", oid, f"{', '.join(acts)} is not in the log's actions")
        if target is None: add("BLOCKER", oid, f"target '{r['target']}' is not a number")
        elif base is not None and target == base: add("BLOCKER", oid, "target is the same as the baseline")
        by = date(r["by"])
        if by is None: add("BLOCKER", oid, f"by '{r['by']}' is not a date (YYYY-MM-DD)")
        if not r["owner"]: add("BLOCKER", oid, "no owner")
        elif people is not None and r["owner"] not in people: add("BLOCKER", oid, f"owner '{r['owner']}' is not in people.csv")
        if not r["source"]: add("BLOCKER", oid, "no source")
        if r["status"] not in STATUS: add("BLOCKER", oid, f"status '{r['status']}': use one of {', '.join(STATUS)}")
        else: count[r["status"]] += 1
        when = date(r["current_on"])
        if r["current"] and cur is None: add("BLOCKER", oid, f"current '{r['current']}' is not a number")
        if r["current"] and not r["current_on"]: add("BLOCKER", oid, "current value has no date (current_on)")
        if r["current_on"] and (when is None or when > on): add("BLOCKER", oid, f"current_on '{r['current_on']}' is not a date on or before {on}")
        if by and by < on and r["status"] != "Met": add("note", oid, f"by {by} has passed and it is not Met")
        progress = ""
        if None not in (cur, target):
            up = target > base if base is not None else None
            if up is None: add("note", oid, "no baseline yet, so the direction and progress cannot be judged")
            else:
                reached = cur >= target if up else cur <= target
                worse = cur < base if up else cur > base
                if reached and r["status"] != "Met": add("BLOCKER", oid, f"current {show(cur)} reaches the target {show(target)}: status is Met")
                if r["status"] == "Met" and not reached: add("BLOCKER", oid, f"status Met but current {show(cur)} falls short of {show(target)}")
                if worse and r["status"] == "On track": add("BLOCKER", oid, f"On track but current {show(cur)} is worse than the baseline {show(base)}")
                progress = f"; moved {show(abs(cur - base))} of {show(abs(target - base))} towards the target"
        elif r["status"] == "Met": add("BLOCKER", oid, "status Met with no current value")
        cur_text = f"current {r['current']} on {r['current_on']}" if r["current"] else "no current value yet"
        facts.append([f"OBJ-{oid[2:]}", "fact", f"{folder.as_posix()}/objectives.csv#{oid}", r["current_on"] or on.isoformat(), a.audience,
                      f"{oid} {r['objective']}: {r['measure']}; baseline {r['baseline']}; target {r['target']} by {r['by']}; "
                      f"{cur_text}{progress}; status {r['status']}; owner {r['owner']}"])
    facts.insert(0, ["OBJ-0", "fact", f"{folder.as_posix()}/objectives.csv", on.isoformat(), a.audience,
                     f"Objectives: {len(rows)}; " + "; ".join(f"{s} {n}" for s, n in count.items())])
    for sev, oid, msg in sorted(found, key=lambda f: (f[0] != "BLOCKER", f[1])):
        print(f"{sev} {oid}: {msg}")
    blockers = sum(1 for f in found if f[0] == "BLOCKER")
    if a.record:
        if blockers: print(f"facts.csv not written: {blockers} blockers; any facts.csv already there is out of date")
        else:
            with open(folder / "facts.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "kind", "where", "dated", "audience", "says"]); w.writerows(facts)
            print(f"wrote {folder.as_posix()}/facts.csv: {len(facts)} facts")
    print(f"{blockers} blockers, {len(found) - blockers} notes; {len(rows)} objectives, " + ", ".join(f"{n} {s}" for s, n in count.items()))
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
