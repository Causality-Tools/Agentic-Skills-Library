#!/usr/bin/env python3
"""Checks a risk register against its agreed scale, its actions and its history. Read-only.

    python3 -I scripts/check_register.py --in governance [--on YYYY-MM-DD]

--in   the folder holding risks.csv, actions.csv, risk-history.csv and risk-scale.json
--on   the date to judge reviews and actions at (default: today)

It reports: a scale not confirmed (STOP scale-unconfirmed), or confirmed by a stand-in or test name (STOP
stand-in-confirmer); wrong columns; an id badly formed, used twice, or not
matching its kind; a missing cause, event or effect; no owner, or an owner not in the scale's roles; ratings off
the scale or a score that is not the scale's rule; an open risk past its review date, or reviewed less often than
its band allows; an open risk to reduce, avoid or transfer with no open or done action; an action with no owner or
date, or overdue; a score that differs from the last score in the history (changed with no reason), or a history
line with no reason or no "by"; an id in the history or the actions that is not in the register (deleted); a
closed risk with no date or reason. A closed row restored after a deletion may hold [to supply] in fields the
history does not give: a note, not a blocker; on an open row it is a blocker. The history is compared field by
field (score, likelihood, impact, owner, status, response) with the register; a line with no reason is answered by
a later line with field "reason" and old "line <n>". It prints ids, fields and roles, never free text.
Standard library only. Exit 0 no blockers, 1 blockers found or stopped, 2 could not run.
"""
import argparse, csv, datetime as dt, json, re, sys
from pathlib import Path

RISKS = ["id", "kind", "title", "cause", "event", "effect", "owner", "likelihood", "impact", "score", "response",
         "raised_on", "last_reviewed", "review_by", "status", "closed_on", "closed_reason"]
ACTIONS = ["id", "risk", "action", "owner", "due", "status", "done_on"]
HISTORY = ["when", "risk", "field", "old", "new", "reason", "by"]
PREFIX = {"risk": "R", "issue": "I", "assumption": "A", "dependency": "D"}
RESPONSES = ["reduce", "avoid", "transfer", "accept"]
TRACKED = ["score", "likelihood", "impact", "owner", "status", "response"]
SUPPLY = "[to supply]"
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def fail(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def day(text):
    try: return dt.date.fromisoformat(text.strip())
    except (ValueError, AttributeError): return None


def table(path, columns):
    if not path.is_file(): fail(f"{path} is not there")
    with open(path, newline="", encoding="utf-8-sig") as f: rows = list(csv.reader(f))
    if not rows or [c.strip() for c in rows[0]] != columns:
        fail(f"{path.name} must have exactly these columns, in this order: {','.join(columns)}")
    return [dict(zip(columns, [c.strip() for c in r] + [""] * len(columns))) for r in rows[1:] if any(c.strip() for c in r)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--on")
    a = ap.parse_args()
    folder, on = Path(a.folder), (day(a.on) if a.on else dt.date.today())
    if on is None: fail("--on must be a date, YYYY-MM-DD")
    try: scale = json.loads((folder / "risk-scale.json").read_text(encoding="utf-8"))
    except FileNotFoundError: fail(f"{folder / 'risk-scale.json'} is not there")
    except json.JSONDecodeError as e: fail(f"risk-scale.json is not valid JSON ({e})")
    if scale.get("confirmed") is not True or not all(str(scale.get(k, "")).strip() for k in ("confirmed_by", "confirmed_on", "words")):
        print("STOP scale-unconfirmed: risk-scale.json is not confirmed by a person, with their name, the date and their words")
        sys.exit(1)
    if STAND_IN.search(str(scale.get("confirmed_by", ""))):
        print("STOP stand-in-confirmer: risk-scale.json's confirmed_by is a stand-in or test approval; a real person must confirm")
        sys.exit(1)
    levels_l, levels_i = set(scale.get("likelihood", {})), set(scale.get("impact", {}))
    bands, roles = scale.get("bands", []), set(scale.get("roles", []))
    if not levels_l or not levels_i or not bands or not roles: fail("risk-scale.json needs likelihood, impact, bands and roles")
    rule = scale.get("score", "likelihood x impact").replace(" ", "").lower()
    if rule not in ("likelihoodximpact", "likelihood*impact", "likelihood+impact"): fail(f"score rule '{scale.get('score')}' is not one this script knows")
    combine = (lambda l, i: l + i) if "+" in rule else (lambda l, i: l * i)
    band_of = lambda s: next((b for b in bands if b["from"] <= s <= b["to"]), None)
    risks, actions, history = (table(folder / n, c) for n, c in
                               (("risks.csv", RISKS), ("actions.csv", ACTIONS), ("risk-history.csv", HISTORY)))
    found = []
    add = lambda severity, where, what: found.append((severity, where, what))
    ids = set()
    for n, r in enumerate(risks, 2):
        at = r["id"] or f"risks.csv line {n}"
        if r["kind"] not in PREFIX: add("blocker", at, f"kind must be one of: {', '.join(PREFIX)}")
        elif not re.fullmatch(PREFIX[r["kind"]] + r"-[0-9]{3,}", r["id"]): add("blocker", at, f"id must look like {PREFIX[r['kind']]}-001 for a {r['kind']}")
        if r["id"] in ids: add("blocker", at, "id is used twice")
        ids.add(r["id"])
        supply = [k for k in RISKS if r[k] == SUPPLY]
        if supply and r["status"] != "closed": add("blocker", at, f"open with fields still to supply: {', '.join(supply)}")
        elif supply: add("note", at, f"restored: fields for the register's owner to supply: {', '.join(supply)}")
        needed = ["cause", "event", "effect"] if r["kind"] == "risk" else ["event", "effect"]
        for k in needed + ["title"]:
            if not r[k]: add("blocker", at, f"no {k}")
        if r["status"] not in ("open", "closed"): add("blocker", at, "status must be open or closed")
        if not r["owner"]: add("blocker", at, "no owner")
        elif r["owner"] not in roles and r["owner"] != SUPPLY: add("major", at, "owner is not one of the roles in the scale: an owner is a named role")
        ok = r["likelihood"] in levels_l and r["impact"] in levels_i
        if SUPPLY in (r["likelihood"], r["impact"]) and r["status"] == "closed": pass
        elif not ok: add("blocker", at, "likelihood or impact is not a level on the scale")
        elif r["score"] != str(combine(int(r["likelihood"]), int(r["impact"]))):
            add("blocker", at, f"score {r['score'] or '(blank)'} is not {scale.get('score')} ({r['likelihood']}, {r['impact']})")
        for k in ("raised_on", "last_reviewed", "review_by", "closed_on"):
            if r[k] and not day(r[k]): add("blocker", at, f"{k} is not a date, YYYY-MM-DD")
        if r["status"] == "closed":
            if not r["closed_on"] or not r["closed_reason"]: add("blocker", at, "closed with no closed_on or closed_reason")
            continue
        if r["response"] not in RESPONSES: add("blocker", at, f"response must be one of: {', '.join(RESPONSES)}")
        review, last = day(r["review_by"]), day(r["last_reviewed"]) or day(r["raised_on"])
        if not review: add("blocker", at, "open with no review_by")
        elif review < on: add("major", at, f"review overdue since {r['review_by']}")
        band = band_of(int(r["score"])) if r["score"].isdigit() else None
        if band and review and last and (review - last).days > band["review_days"]:
            add("major", at, f"review_by is {(review - last).days} days after the last review; a {band['name']} score allows {band['review_days']}")
        if r["response"] in ("reduce", "avoid", "transfer") and not any(m["risk"] == r["id"] and m["status"] in ("open", "done") for m in actions):
            add("major", at, f"response is {r['response']} but no mitigation is recorded")
    for n, m in enumerate(actions, 2):
        at = m["id"] or f"actions.csv line {n}"
        if not re.fullmatch(r"M-[0-9]{3,}", m["id"]): add("blocker", at, "id must look like M-001")
        if m["status"] not in ("open", "done", "dropped"): add("blocker", at, "status must be open, done or dropped")
        if not m["owner"]: add("blocker", at, f"action for {m['risk']} has no owner")
        elif m["owner"] not in roles: add("major", at, "owner is not one of the roles in the scale")
        if not day(m["due"]): add("blocker", at, f"action for {m['risk']} has no due date, YYYY-MM-DD")
        elif m["status"] == "open" and day(m["due"]) < on: add("major", at, f"action for {m['risk']} overdue since {m['due']}")
    last, missing, answered = {}, {}, set()
    for n, h in enumerate(history, 2):
        last[(h["risk"], h["field"])] = h["new"]
        at = f"risk-history.csv line {n}"
        if not day(h["when"]): add("blocker", at, f"{h['risk']}: 'when' is not a date")
        if not h["reason"] or not h["by"]: missing[n] = h["risk"]
        if h["field"] == "reason":
            m = re.fullmatch(r"line ([0-9]+)", h["old"])
            if m and int(m.group(1)) in missing and h["reason"] and h["by"]: answered.add(int(m.group(1)))
            elif not m or int(m.group(1)) >= n: add("major", at, f"{h['risk']}: a reason line must name an earlier line, as 'line <n>'")
    for n, risk in missing.items():
        if n not in answered: add("major", f"risk-history.csv line {n}", f"{risk}: a change with no reason or no 'by'")
    for r in risks:
        if (r["id"], "score") not in last: add("major", r["id"], "no score line in the history")
        for k in TRACKED:
            if (r["id"], k) in last and last[(r["id"], k)] != r[k] and not (k == "owner" and last[(r["id"], k)] == "[a name]"):
                add("blocker", r["id"], f"{k} is {r[k] or '(blank)'} but the history last records {last[(r['id'], k)] or '(blank)'}: changed with no recorded reason")
    for gone in sorted(({h["risk"] for h in history} | {m["risk"] for m in actions}) - ids):
        add("blocker", gone, "in the history or the actions but not in the register: deleted; restore it as closed")
    order = {"blocker": 0, "major": 1, "note": 2}
    for severity, where, what in sorted(found, key=lambda f: (order[f[0]], f[1], f[2])): print(f"{severity}: {where}: {what}")
    count = lambda s: sum(f[0] == s for f in found)
    open_rows = [r for r in risks if r["status"] == "open"]
    print(f"\nregister: {len(risks)} rows, {len(open_rows)} open; actions: {len(actions)}; history lines: {len(history)}; judged at {on.isoformat()}")
    weak = [r for r in open_rows if r["owner"] not in roles or (r["response"] != "accept" and not any(
        m["risk"] == r["id"] and m["status"] in ("open", "done") for m in actions))]
    print(f"open rows with no role as owner, or no mitigation: {len(weak)} of {len(open_rows)}")
    print(f"blockers: {count('blocker')}, major: {count('major')}, notes: {count('note')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
