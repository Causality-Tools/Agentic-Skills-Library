"""Compares a timebox's plan with what it delivered, by priority, from two backlog exports read through a
confirmed mapping. With only --start it gives the plan's balance (for the next timebox). Never changes an export.

    python3 timebox_status.py --start <export at the start> [--end <export at the end>] --mapping <mapping.json>
        --timebox <timebox.json> --out project/timeboxes/<name> [--prefix TBX] [--audience client]

mapping.json: as requirements-list's ("columns" with id, level, title, priority, state, effort and the field
the scope uses; "levels", "priorities", "done_states", "accepted_states", optional "removed_states"), confirmed.
timebox.json: name, start, end, goal, scope ({"field": "<mapping key>", "value": "<value>"} or {"ids": [...]}),
and "confirmed": true with confirmed_by (a real name) and confirmed_on: the plan as the team agreed it.
Only stories count when the mapping has a story level. Planned: in scope in the start export. Delivered: in a
done or accepted state at the end. Dropped: removed, Won't, or gone from the export. Moved out: planned and
neither delivered nor dropped. Added: in scope at the end, not at the start. Counts use the start's priority.

Writes items.csv (id,title,priority_start,priority_end,effort,state_end,outcome,reprioritised) and facts.csv
(<prefix>- ids, for reports). --prefix keeps two timeboxes' facts apart (NEXT for the next one's plan).
STOP mapping-unconfirmed / STOP plan-unconfirmed / STOP stand-in-confirmer / STOP received.
Exit 0 done, 1 blockers or stopped, 2 could not run. The last lines give counts.
"""
import argparse, csv, json, pathlib, re, sys

STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
MOSCOW = ("Must", "Should", "Could", "Won't")


def stop(rule, why):
    print(f"STOP {rule}: {why}"); sys.exit(1)


def gate(cfg, name, rule):
    who = str(cfg.get("confirmed_by") or "").strip()
    if cfg.get("confirmed") is not True or not who or not str(cfg.get("confirmed_on") or "").strip():
        stop(rule, f'{name} needs "confirmed": true, the person\'s name in confirmed_by and confirmed_on')
    if STAND_IN.search(who): stop("stand-in-confirmer", f"{name}'s confirmed_by '{who}' is a test or stand-in; a real person must confirm")


def read(path, m):
    col = m["columns"]
    levels = {k.lower(): v for k, v in m.get("levels", {}).items()}
    pri = {k.lower(): v for k, v in m.get("priorities", {}).items()}
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    need = [k for k in ("id", "title", "priority", "state", "effort") if col.get(k) not in (rows[0] if rows else {})]
    if need: raise KeyError(f"{path} has no column for {', '.join(need)}")
    out = {}
    for r in rows:
        g = {k: (r.get(c, "") or "").strip() for k, c in col.items()}
        if not g["id"]: continue
        raw = g["priority"]
        g["moscow"] = pri.get(raw.lower()) or next((x for x in MOSCOW if x.lower() == raw.lower()), "")
        g["level_is"] = levels.get(g.get("level", "").lower(), "")
        try: g["points"] = float(g["effort"]) if g["effort"] else None
        except ValueError: g["points"] = None
        out[g["id"]] = g
    if any(v == "story" for v in levels.values()): out = {k: v for k, v in out.items() if v["level_is"] == "story"}
    return out


def in_scope(it, scope):
    if "ids" in scope: return it["id"] in [str(i) for i in scope["ids"]]
    return it.get(scope.get("field", ""), "") == scope.get("value")


def pct(a, b):
    return f"{round(100 * a / b)}%" if b else "0%"


def num(x):
    return f"{x:g}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True); ap.add_argument("--end"); ap.add_argument("--mapping", required=True)
    ap.add_argument("--timebox", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", default="TBX"); ap.add_argument("--audience", default="client")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if "received" in out.resolve().parts: stop("received", "--out is inside a received/ folder; write beside it")
    if not re.fullmatch(r"[A-Z][A-Z0-9]*", a.prefix): print("could not run: --prefix is capital letters and digits"); sys.exit(2)
    try:
        m = json.loads(pathlib.Path(a.mapping).read_text(encoding="utf-8"))
        tb = json.loads(pathlib.Path(a.timebox).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    gate(m, "mapping.json", "mapping-unconfirmed"); gate(tb, "timebox.json", "plan-unconfirmed")
    scope = tb.get("scope", {})
    if "ids" not in scope and scope.get("field") not in m.get("columns", {}):
        print(f"could not run: the scope's field '{scope.get('field')}' is not a column in the mapping"); sys.exit(2)
    try:
        start = read(a.start, m); end = read(a.end, m) if a.end else None
    except (OSError, KeyError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    done = set(m.get("done_states", [])) | set(m.get("accepted_states", [])); removed = set(m.get("removed_states", []))
    planned = [i for i in start.values() if in_scope(i, scope)]
    found, rows = [], []
    for i in planned:
        if not i["moscow"]: found.append(("blocker", f"{i['id']}: priority '{i['priority']}' is not Must, Should or Could"))
        if i["points"] is None: found.append(("note", f"{i['id']}: no effort; it counts as 0 in the shares"))
    for i in planned:
        e = end.get(i["id"]) if end is not None else None
        if end is None: outcome = "planned"
        elif e is None or e["state"] in removed or e["moscow"] == "Won't": outcome = "dropped"
        elif e["state"] in done: outcome = "delivered"
        else: outcome = "moved out"
        rows.append([i["id"], i["title"], i["moscow"], (e or {}).get("moscow", ""), "" if i["points"] is None else num(i["points"]),
                     (e or {}).get("state", ""), outcome, "yes" if e and e["moscow"] != i["moscow"] else "no"])
    added = [e for e in (end or {}).values() if in_scope(e, scope) and e["id"] not in {i["id"] for i in planned}]
    for e in added:
        rows.append([e["id"], e["title"], "", e["moscow"], "" if e["points"] is None else num(e["points"]), e["state"],
                     "added and delivered" if e["state"] in done else "added", "no"])
    eff = {p: sum(i["points"] or 0 for i in planned if i["moscow"] == p) for p in MOSCOW[:3]}
    total = sum(eff.values())
    if total and eff["Must"] / total > 0.6: found.append(("note", f"Musts are {pct(eff['Must'], total)} of the planned effort (aim: about 60% at most)"))
    count = lambda p, o: sum(1 for r in rows if r[2] == p and r[6] == o)
    musts = sum(1 for i in planned if i["moscow"] == "Must"); got = count("Must", "delivered")
    facts, where = [], (out / "items.csv").as_posix()
    fact = lambda says: facts.append([f"{a.prefix}-{len(facts) + 1}", "fact", where, tb.get("end", ""), a.audience, says])
    name, span = tb.get("name", out.name), f"{tb.get('start', '')} to {tb.get('end', '')}"
    if end is None:
        fact(f"{name}, {span}: planned {len(planned)} items, effort {num(total)}")
        for p in MOSCOW[:3]:
            fact(f"{p}: planned {sum(1 for i in planned if i['moscow'] == p)}, effort {num(eff[p])}, effort share {pct(eff[p], total)}" + (" (aim 60% at most)" if p == "Must" else ""))
    else:
        delivered_effort = sum(i["points"] or 0 for i, r in zip(planned, rows) if r[6] == "delivered")
        fact(f"{name}, {span}: {got} of {musts} Musts delivered; planned effort {num(total)}, delivered effort {num(delivered_effort)}")
        for p in MOSCOW[:3]:
            fact(f"{p}: planned {sum(1 for i in planned if i['moscow'] == p)}, delivered {count(p, 'delivered')}, moved out {count(p, 'moved out')}, "
                 f"dropped {count(p, 'dropped')}, added {sum(1 for e in added if e['moscow'] == p)}")
        fact(f"Effort shares of the plan: Musts {pct(eff['Must'], total)} (aim 60% at most), Shoulds {pct(eff['Should'], total)}, Coulds {pct(eff['Could'], total)}")
        re_p = [r for r in rows if r[7] == "yes"]
        fact(f"Re-prioritised: {len(re_p)}" + "".join(f"; {r[0]} {r[2]} to {r[3]}" for r in re_p))
        ids = lambda o: ", ".join(r[0] for r in rows if r[6].startswith(o)) or "none"
        fact(f"Moved out: {ids('moved out')}; dropped: {ids('dropped')}; added: {ids('added')}")
    try:
        out.mkdir(parents=True, exist_ok=True)
        for fname, header, body in (("items.csv", ["id", "title", "priority_start", "priority_end", "effort", "state_end", "outcome", "reprioritised"], rows),
                                    ("facts.csv", ["id", "kind", "where", "dated", "audience", "says"], facts)):
            with open(out / fname, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(body)
    except OSError as e:
        print(f"could not run: {e}"); sys.exit(2)
    for sev, msg in found: print(f"{'BLOCKER' if sev == 'blocker' else 'note'} {msg}")
    if end is not None and got < musts:
        print(f"MINIMUM MISSED: {got} of {musts} Musts delivered. Say so first in the review, with what it means for the date")
    blockers = sum(1 for f in found if f[0] == "blocker")
    summary = f"Musts not delivered: {musts - got}" if end is not None else f"Musts {pct(eff['Must'], total)} of the planned effort"
    print(f"{len(planned)} planned, {len(added)} added; {summary}; {blockers} blockers, {len(found) - blockers} notes")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
