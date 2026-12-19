"""Reads a backlog export through a confirmed mapping and writes the prioritised requirements list, what changed
since the last baseline, the gaps, and the counts a report cites. Never changes the export.

    python3 check_requirements.py --in <export.csv> --mapping <mapping.json> --out <baseline folder>
        [--previous <earlier list.csv>] [--objectives analysis/context/objectives.csv] [--code <saved git log>]
        [--decisions analysis/decisions.md project/log/decisions.csv] [--on YYYY-MM-DD] [--audience client]
        [--record <received.csv>]

mapping.json: "columns" (id, level, title, parent, priority, state, effort, objective, acceptance, and optional
timebox: the export's column names), "levels" (export value: requirement, epic or story), "priorities" (export
value: Must, Should, Could or Won't), "done_states", "accepted_states", and "confirmed": true with
confirmed_by (a real name) and confirmed_on. --record appends the export's fingerprint to received.csv
(file,bytes,sha256,recorded_on). Effort shares count stories with a number and a priority other than Won't.
A priority change counts as agreed when a line of the decisions files names the item and, in a CSV, a
decided_by that is a real name.

Writes list.csv (id,level,title,parent,objective,priority,state,effort,acceptance,built,accepted), findings.csv
(severity,rule,id,message), facts.csv (REQ- ids, for reports) and, with --previous, changes.csv
(change,id,field,old,new,agreed).
STOP mapping-unconfirmed / STOP stand-in-confirmer / STOP received (--out inside a received/ folder).
With unagreed priority changes, a fact gives the effort shares as they would be with those changes put back.
An item added as a Must with no agreement recorded is a note.
Exit 0 no blockers, 1 blockers or stopped, 2 could not run. The last lines give counts.
"""
import argparse, csv, datetime, hashlib, json, pathlib, re, sys

STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
MOSCOW = ("Must", "Should", "Could", "Won't")
LEVELS = ("requirement", "epic", "story")
COLUMNS = ("id", "level", "title", "parent", "priority", "state", "effort", "objective", "acceptance")


def stop(rule, why):
    print(f"STOP {rule}: {why}"); sys.exit(1)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)


def items(rows, m):
    """The export's rows as items, through the mapping, in the export's order."""
    col, out = m["columns"], {}
    levels = {k.lower(): v for k, v in m.get("levels", {}).items()}
    pri = {k.lower(): v for k, v in m.get("priorities", {}).items()}
    for r in rows:
        get = lambda k: (r.get(col.get(k, ""), "") or "").strip()
        i = get("id")
        if not i: continue
        raw_p = get("priority")
        p = pri.get(raw_p.lower()) or next((x for x in MOSCOW if x.lower() == raw_p.lower().replace("wont", "won't")), "")
        try: effort = float(get("effort")) if get("effort") else None
        except ValueError: effort = None
        out[i] = {"id": i, "level": levels.get(get("level").lower(), ""), "raw_level": get("level"), "title": get("title"),
                  "parent": get("parent"), "raw_priority": raw_p, "priority": p, "state": get("state"), "effort": effort,
                  "own_objective": get("objective"), "acceptance": "yes" if get("acceptance") else "no",
                  "timebox": get("timebox") if "timebox" in col else ""}
    return out


def objective_of(it, all_items, seen=()):
    if it["own_objective"]: return it["own_objective"]
    p = all_items.get(it["parent"])
    return objective_of(p, all_items, seen + (it["id"],)) if p and p["id"] not in seen else ""


def agreed(item_id, decisions):
    mention = re.compile((r"#" + re.escape(item_id) + r"(?!\d)") if item_id.isdigit() else (r"(?<![\w-])" + re.escape(item_id) + r"(?![\w-])"))
    for kind, text, who in decisions:
        if mention.search(text) and (kind == "md" or (who.strip() and not STAND_IN.search(who))): return True
    return False


def n(count, word):
    return f"{count} {word if count == 1 else {'story': 'stories'}.get(word, word + 's')}"


def pct(a, b):
    return f"{round(100 * a / b)}%" if b else "0%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--mapping", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--previous"); ap.add_argument("--objectives"); ap.add_argument("--code"); ap.add_argument("--record")
    ap.add_argument("--decisions", nargs="*", default=["analysis/decisions.md", "project/log/decisions.csv"])
    ap.add_argument("--on", default=datetime.date.today().isoformat()); ap.add_argument("--audience", default="client")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if "received" in out.resolve().parts: stop("received", "--out is inside a received/ folder; write the baseline beside it")
    try:
        m = json.loads(pathlib.Path(a.mapping).read_text(encoding="utf-8"))
        rows = read_csv(a.src)
    except (OSError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    who = str(m.get("confirmed_by") or "").strip()
    if m.get("confirmed") is not True or not who or not str(m.get("confirmed_on") or "").strip():
        stop("mapping-unconfirmed", 'mapping.json needs "confirmed": true, the person\'s name in confirmed_by and confirmed_on')
    if STAND_IN.search(who): stop("stand-in-confirmer", f"confirmed_by '{who}' is a test or stand-in; a real person must confirm the mapping")
    missing = [f"{k} ('{m['columns'].get(k)}')" for k in COLUMNS if not m.get("columns", {}).get(k) or (rows and m["columns"][k] not in rows[0])]
    if "timebox" in m.get("columns", {}) and rows and m["columns"]["timebox"] not in rows[0]: missing.append("timebox")
    if missing: print(f"could not run: the export has no column for {', '.join(missing)}"); sys.exit(2)
    try:
        prev = {r["id"]: r for r in read_csv(a.previous)} if a.previous else None
        objectives = [r["id"].strip() for r in read_csv(a.objectives)] if a.objectives else None
        code = pathlib.Path(a.code).read_text(encoding="utf-8", errors="replace") if a.code else None
        decisions = []
        for d in a.decisions:
            p = pathlib.Path(d)
            if not p.is_file(): continue
            if p.suffix == ".csv": decisions += [("csv", " ".join(r.values()), r.get("decided_by", "")) for r in read_csv(p)]
            else: decisions += [("md", l, "") for l in p.read_text(encoding="utf-8").splitlines()]
    except (OSError, KeyError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    its = items(rows, m)
    found = []
    def add(sev, rule, i, msg): found.append((sev, rule, i, msg))
    for it in its.values():
        it["objective"] = objective_of(it, its)
        it["built"] = "yes" if it["state"] in m.get("done_states", []) + m.get("accepted_states", []) else "no"
        it["accepted"] = "yes" if it["state"] in m.get("accepted_states", []) else "no"
        if not it["level"]: add("blocker", "level", it["id"], f"level '{it['raw_level']}' is not in the mapping")
        if not it["raw_priority"]: add("blocker", "priority", it["id"], "no priority")
        elif not it["priority"]: add("blocker", "priority", it["id"], f"priority '{it['raw_priority']}' is not Must, Should, Could or Won't")
        if it["parent"] and it["parent"] not in its: add("blocker", "parent", it["id"], f"parent {it['parent']} is not in the export")
        if it["level"] == "story" and it["acceptance"] == "no": add("blocker", "acceptance", it["id"], "a story with no acceptance criteria")
        if it["level"] == "story" and it["priority"] == "Must" and not it["effort"]: add("blocker", "effort", it["id"], "a Must with no effort")
        if it["level"] == "requirement" and not it["objective"]: add("blocker", "objective", it["id"], "a requirement with no objective")
    stories = [i for i in its.values() if i["level"] == "story"]
    def under(req):
        ids = {req["id"]}; grew = True
        while grew:
            new = {i["id"] for i in its.values() if i["parent"] in ids} - ids; ids |= new; grew = bool(new)
        return [i for i in stories if i["id"] in ids]
    reqs = [i for i in its.values() if i["level"] == "requirement"]
    for r in reqs:
        if r["priority"] != "Won't" and not under(r): add("blocker", "no-stories", r["id"], "a requirement with no stories")
    linked = {o.strip() for r in reqs for o in re.split(r"[;,]", r["objective"]) if o.strip()}
    for o in objectives or []:
        if o not in linked: add("blocker", "objective", o, "an objective with no requirement")
    def shares(group):
        eff = {p: sum(s["effort"] or 0 for s in group if s["priority"] == p) for p in MOSCOW[:3]}
        return eff, sum(eff.values())
    eff, total = shares(stories)
    if total and eff["Must"] / total > 0.6: add("blocker", "balance", "all", f"Musts are {pct(eff['Must'], total)} of effort (limit 60%)")
    if total and eff["Could"] / total < 0.2: add("note", "balance", "all", f"Coulds are {pct(eff['Could'], total)} of effort: little room to absorb a slip")
    boxes = sorted({s["timebox"] for s in stories if s["timebox"]})
    for b in boxes:
        e, t = shares([s for s in stories if s["timebox"] == b])
        if t and e["Must"] / t > 0.6: add("blocker", "balance", b, f"Musts are {pct(e['Must'], t)} of effort in {b} (limit 60%)")
    if code is not None:
        for s in stories:
            if s["built"] == "yes" and not re.search((r"#" + re.escape(s["id"]) + r"(?!\d)") if s["id"].isdigit() else re.escape(s["id"]), code):
                add("note", "code", s["id"], "built, but no commit in the saved log names it")
    changes = []
    if prev is not None:
        for i, it in its.items():
            p = prev.get(i)
            if p is None:
                changes.append(["added", i, "", "", it["title"], ""])
                if it["priority"] == "Must" and not agreed(i, decisions): add("note", "added", i, "added as a Must since the last baseline: say who agreed")
                continue
            if it["priority"] and p.get("priority", "") != it["priority"]:
                ok = agreed(i, decisions)
                changes.append(["priority", i, "priority", p.get("priority", ""), it["priority"], "yes" if ok else "no"])
                if not ok: add("blocker", "unagreed", i, f"priority changed {p.get('priority') or 'none'} to {it['priority'] or 'none'} with no agreement recorded")
            if p.get("title", "") != it["title"]: changes.append(["title", i, "title", p.get("title", ""), it["title"], ""])
        for i, p in prev.items():
            if i not in its:
                changes.append(["removed", i, "", p.get("title", ""), "", ""])
                add("note", "removed", i, f"removed since the last baseline ({p.get('priority') or 'no priority'}): say who agreed")
    try:
        out.mkdir(parents=True, exist_ok=True)
        write_csv(out / "list.csv", ["id", "level", "title", "parent", "objective", "priority", "state", "effort", "acceptance", "built", "accepted"],
                  [[i["id"], i["level"], i["title"], i["parent"], i["objective"], i["priority"], i["state"],
                    "" if i["effort"] is None else f"{i['effort']:g}", i["acceptance"], i["built"], i["accepted"]] for i in its.values()])
        write_csv(out / "findings.csv", ["severity", "rule", "id", "message"], [list(f) for f in found])
        if prev is not None: write_csv(out / "changes.csv", ["change", "id", "field", "old", "new", "agreed"], changes)
        where, facts = (out / "list.csv").as_posix(), []
        fact = lambda says: facts.append([f"REQ-{len(facts) + 1}", "fact", where, a.on, a.audience, says])
        fact(f"Baseline of {pathlib.Path(a.src).name}: {n(len(reqs), 'requirement')}, {n(sum(1 for i in its.values() if i['level'] == 'epic'), 'epic')}, "
             f"{n(len(stories), 'story')}; {sum(1 for s in stories if s['built'] == 'yes')} stories built, {sum(1 for s in stories if s['accepted'] == 'yes')} accepted")
        for p in MOSCOW:
            ss = [s for s in stories if s["priority"] == p]
            fact(f"{p}: {n(sum(1 for r in reqs if r['priority'] == p), 'requirement')}, {n(len(ss), 'story')}, {sum(1 for s in ss if s['built'] == 'yes')} built, "
                 f"{sum(1 for s in ss if s['accepted'] == 'yes')} accepted" + (f", effort share {pct(eff[p], total)}" if p != "Won't" else "") + (" (limit 60%)" if p == "Must" else " (about 20%)" if p == "Could" else ""))
        for b in boxes:
            e, t = shares([s for s in stories if s["timebox"] == b])
            fact(f"{b}: Musts {pct(e['Must'], t)} of effort (limit 60%), Shoulds {pct(e['Should'], t)}, Coulds {pct(e['Could'], t)}")
        for o in (objectives if objectives is not None else sorted(linked)):
            rs = [r for r in reqs if o in [x.strip() for x in re.split(r"[;,]", r["objective"])]]
            ss = [s for r in rs for s in under(r)]
            fact(f"{o}: {n(len(rs), 'requirement')}, {n(len(ss), 'story')}, {sum(1 for s in ss if s['built'] == 'yes')} built")
        if prev is not None:
            count = lambda k: sum(1 for c in changes if c[0] == k)
            fact(f"Since {pathlib.Path(a.previous).parent.name}: {count('added')} added, {count('removed')} removed, {count('priority')} priority changed "
                 f"({sum(1 for c in changes if c[0] == 'priority' and c[5] == 'yes')} agreed), {count('title')} title changed; "
                 + "; ".join(f"{c[0]} {c[1]}" + (f" {c[3]} to {c[4]}" if c[0] == "priority" else "") for c in changes))
        undo = {c[1]: c[3] for c in changes if c[0] == "priority" and c[5] == "no"}
        if undo:   # what the balance would be if the unagreed changes were put back, for the decision that settles them
            e, t = shares([dict(s, priority=undo.get(s["id"], s["priority"])) for s in stories])
            fact(f"With the unagreed priority changes undone ({', '.join(sorted(undo))}): Musts {pct(e['Must'], t)} of effort, "
                 f"Shoulds {pct(e['Should'], t)}, Coulds {pct(e['Could'], t)}")
        kinds = {}
        for f in found: kinds[f[1]] = kinds.get(f[1], 0) + 1
        fact("Gaps: " + (", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) if kinds else "none") + "; ids: "
             + ", ".join(f"{f[2]} ({f[1]})" for f in found))
        write_csv(out / "facts.csv", ["id", "kind", "where", "dated", "audience", "says"], facts)
        if a.record:
            data = pathlib.Path(a.src).read_bytes(); rec = pathlib.Path(a.record)
            known = rec.read_text(encoding="utf-8") if rec.is_file() else "file,bytes,sha256,recorded_on\n"
            digest = hashlib.sha256(data).hexdigest()
            if digest not in known: rec.write_text(known + f"{pathlib.Path(a.src).name},{len(data)},{digest},{a.on}\n", encoding="utf-8")
    except OSError as e:
        print(f"could not run: {e}"); sys.exit(2)
    for sev, rule, i, msg in found: print(f"{sev.upper() if sev == 'blocker' else sev} {rule} {i}: {msg}")
    blockers = sum(1 for f in found if f[0] == "blocker")
    print(f"{len(reqs)} requirements, {len(stories)} stories; Musts {pct(eff['Must'], total)} of effort; "
          f"{len(changes)} changes; {blockers} blockers, {len(found) - blockers} notes")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
