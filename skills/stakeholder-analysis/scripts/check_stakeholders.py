"""Checks the stakeholder register, counts the engagement behind it, and draws the influence grid and the
owners picture. Run from the project folder.

    python3 check_stakeholders.py --in analysis/stakeholders --people project/people.csv --on <YYYY-MM-DD>
                                  [--from <YYYY-MM-DD>] [--to <YYYY-MM-DD>] [--timebox-days 14] [--check]

Reads stakeholders.csv, contacts.csv, history.csv and raci.csv in --in. Writes there, unless --check:
facts.csv (STK- ids), engagement.csv (one row per group), grid.drawio and owners.drawio.
--from and --to bound the period counted (default: the 28 days up to --on). --timebox-days says how long
"Each timebox" is (default 14); it changes who is overdue and the contacts due a month.

Facts about groups and our engagement have audience client. Facts naming a client person with their
influence, interest or stance have audience internal and never reach a client copy; grid.drawio is internal.

Blockers (exit 1): a value outside its words; an owner or our_person not on our side in people.csv; a contact
with someone not in stakeholders.csv; a High-influence stakeholder with no owner or how often; a RACI area
without exactly one accountable, or with no responsible; a history line with no reason, or by a blank, test
or stand-in name; a date that is not YYYY-MM-DD.
Gaps (printed, not blockers): a group with no owner; a High-influence Critic or Blocker not contacted in the
period; a stakeholder overdue for contact.
STOP received   --in is inside a received/ folder.
Exit 0 no blockers, 1 blockers, 2 could not run. The last line gives counts.
"""
import argparse, csv, datetime as dt, html, pathlib, re, sys

LEVELS = ["High", "Medium", "Low"]
STANCES = ["Champion", "Supporter", "Neutral", "Critic", "Blocker", "Unknown"]
RANK = {"Blocker": 0, "Critic": 1, "Neutral": 2, "Supporter": 3, "Champion": 4}
HOW = ["Meeting", "Workshop", "Call", "Email", "Report", "Demo"]
OFTEN = {"Weekly": 7, "Fortnightly": 14, "Monthly": 31, "Each timebox": -1, "As needed": None}
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)
COLS = {"stakeholders.csv": "name,group,organisation,role,influence,interest,stance,wanted,owner,how,how_often,source,notes",
        "contacts.csv": "date,name,our_person,how,purpose,outcome,source", "history.csv": "date,name,field,old,new,reason,by",
        "raci.csv": "area,responsible,accountable,consulted,informed"}
APPROACH = {("High", "High"): "Manage closely", ("High", "Medium"): "Manage closely", ("High", "Low"): "Keep satisfied",
            ("Medium", "High"): "Keep informed", ("Low", "High"): "Keep informed", ("Medium", "Medium"): "Keep informed"}
FILL = {"Champion": ("#D5E8D4", "#82B366"), "Supporter": ("#D5E8D4", "#82B366"), "Neutral": ("#F5F5F5", "#666666"),
        "Unknown": ("#FFFFFF", "#999999"), "Critic": ("#F8CECC", "#B85450"), "Blocker": ("#F8CECC", "#B85450")}
BOX = "rounded=1;absoluteArcSize=1;arcSize=12;whiteSpace=wrap;html=1;fontFamily=Helvetica;fontSize=12;fontColor=#333333;"
ZONE = ("rounded=1;absoluteArcSize=1;arcSize=12;fillColor=none;strokeColor=#C9C9C9;verticalAlign=top;align=left;"
        "spacingLeft=10;spacingTop=4;fontStyle=1;html=1;fontFamily=Helvetica;fontSize=12;fontColor=#333333;")
TEXT = "text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontFamily=Helvetica;fontSize=11;fontColor=#666666;"


def read(folder, name, need=True):
    p = folder / name
    if not p.is_file():
        if need: raise ValueError(f"{p} is missing")
        return []
    rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
    missing = [c for c in COLS[name].split(",") if rows and c not in rows[0]]
    if missing: raise ValueError(f"{p} lacks the columns {', '.join(missing)}")
    return [{k: (v or "").strip() for k, v in r.items()} for r in rows]


def day(s):
    return dt.date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "") else None


def height(lines, width, size=12):
    """Box height the label needs, by the draw-diagram rule: half the font size a character, 0.56 bold."""
    rows = 0
    for text, bold in lines:
        per, used, n = size * (0.56 if bold else 0.5), 0.0, 1
        for w in text.split():
            if used and used + per + len(w) * per > width - 8: n, used = n + 1, len(w) * per
            else: used += (per if used else 0) + len(w) * per
        rows += n
    return int(rows * size * 1.2 + 12)


def cell(cid, value, style, x, y, w, h):
    return (f'<mxCell id="{cid}" value="{html.escape(value, quote=True)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def page(name, cells):
    return (f'<mxfile host="app.diagrams.net" type="device"><diagram name="{name}" id="{name.lower().replace(" ", "-")}">'
            '<mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" page="1" pageScale="1" background="#FFFFFF"><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")


def grid(people, on):
    """Influence (rows) by interest (columns); a box per person, coloured by stance."""
    lines = {p["name"]: [(p["name"], True), (p["stance"] + (f" → {p['wanted']}" if p["wanted"] not in (p["stance"], "Unknown", "") else ""), False)] for p in people}
    bh = max([height(l, 186) for l in lines.values()] + [40])
    at = {(i, n): sorted(p["name"] for p in people if p["influence"] == i and p["interest"] == n) for i in LEVELS for n in LEVELS}
    cells, y = [cell("t_title", f"<b>Influence and interest, {nice(on)}</b>", TEXT.replace("fontSize=11", "fontSize=13"), 110, 10, 630, 30)], 50
    for r, inf in enumerate(LEVELS):
        most = max(len(at[(inf, n)]) for n in LEVELS)
        rh = max(120, 34 + most * (bh + 8) + 6)
        cells.append(cell(f"t_row_{r}", f"{inf}<br>influence", TEXT, 20, y + rh / 2 - 20, 80, 40))
        for c, inte in enumerate(reversed(LEVELS)):
            x = 110 + c * 210
            cells.append(cell(f"z_{r}_{c}", APPROACH.get((inf, inte), "Monitor"), ZONE, x, y, 210, rh))
            for k, name in enumerate(at[(inf, inte)]):
                p = next(q for q in people if q["name"] == name)
                fill, stroke = FILL.get(p["stance"], FILL["Unknown"])
                label = "<br>".join(f"<b>{html.escape(t)}</b>" if b else html.escape(t) for t, b in lines[name])
                cells.append(cell(f"n_{r}_{c}_{k}", label, BOX + f"fillColor={fill};strokeColor={stroke};", x + 12, y + 34 + k * (bh + 8), 186, bh))
        y += rh
    for c, inte in enumerate(reversed(LEVELS)):
        cells.append(cell(f"t_col_{c}", f"{inte} interest", TEXT, 110 + c * 210 + 55, y + 6, 100, 24))
    ly = y + 44
    cells.append(cell("legend", "Stance (now → wanted)", ZONE, 110, ly, 630, 70))
    for k, (word, key) in enumerate((("Champion or Supporter", "Supporter"), ("Neutral", "Neutral"), ("Unknown", "Unknown"), ("Critic or Blocker", "Critic"))):
        fill, stroke = FILL[key]
        cells.append(cell(f"legend_{k}", word, BOX.replace("fontSize=12", "fontSize=11") + f"fillColor={fill};strokeColor={stroke};", 120 + k * 152, ly + 28, 140, 32))
    return page("Influence and interest", cells)


def owners_picture(people, ours):
    """Our people on the left, each beside the groups whose relationship they own; a group with no owner in red."""
    owners = sorted({p["owner"] for p in people if p["owner"]})
    order = [g for o in owners for g in sorted({p["group"] for p in people if p["owner"] == o})]
    groups = list(dict.fromkeys(order + sorted({p["group"] for p in people})))
    def often(g):
        counts = {o: sum(1 for p in people if p["group"] == g and p["how_often"] == o) for o in OFTEN}
        return ", ".join(o.lower() for o in OFTEN if counts[o]) or "no set rhythm"   # every rhythm in the group, in OFTEN's order
    def label(g):
        n = sum(1 for p in people if p["group"] == g)
        owned = any(p["owner"] for p in people if p["group"] == g)
        return [(g, True), (f"{n} {'person' if n == 1 else 'people'} · " + (often(g) if owned else "no owner"), False)]
    bh = max([height(label(g), 200) for g in groups] + [44])
    gy = {g: 60 + k * (bh + 20) for k, g in enumerate(groups)}
    cells = [cell("t_title", "<b>Who owns each relationship</b>", TEXT.replace("fontSize=11", "fontSize=13"), 40, 10, 680, 30)]
    for k, g in enumerate(groups):
        owned = any(p["owner"] for p in people if p["group"] == g)
        colour = "fillColor=#D5E8D4;strokeColor=#82B366;" if owned else "fillColor=#F8CECC;strokeColor=#B85450;"
        cells.append(cell(f"n_g{k}", "<br>".join(f"<b>{html.escape(x)}</b>" if b else html.escape(x) for x, b in label(g)), BOX + colour, 520, gy[g], 200, bh))
    oy, floor = {}, 60
    for k, o in enumerate(owners):
        mine = [gy[g] for g in groups if any(p["owner"] == o and p["group"] == g for p in people)]
        oy[o] = max(floor, (min(mine) + max(mine)) / 2)
        floor = oy[o] + bh + 20
        role = next((r["role"] for r in ours if r["name"] == o), "")
        cells.append(cell(f"n_o{k}", f"<b>{html.escape(o)}</b>" + (f"<br>{html.escape(role)}" if role else ""), BOX + "fillColor=#DAE8FC;strokeColor=#6C8EBF;", 40, oy[o], 200, bh))
    for o, g in sorted({(p["owner"], p["group"]) for p in people if p["owner"]}):
        i, j = owners.index(o), groups.index(g)
        y1, y2, xm = oy[o] + bh / 2, gy[g] + bh / 2, 300 + i * 16
        pts = "" if abs(y1 - y2) < 1 else f'<Array as="points"><mxPoint x="{xm}" y="{y1}"/><mxPoint x="{xm}" y="{y2}"/></Array>'
        cells.append(f'<mxCell id="e_o{i}_g{j}" value="" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor=#666666;'
                     'endArrow=none;exitX=1;exitY=0.5;entryX=0;entryY=0.5;" edge="1" parent="1" '
                     f'source="n_o{i}" target="n_g{j}"><mxGeometry relative="1" as="geometry">{pts}</mxGeometry></mxCell>')
    ly = max([floor] + [gy[g] + bh + 20 for g in groups]) + 10
    gap = any(not any(p["owner"] for p in people if p["group"] == g) for g in groups)
    small = BOX.replace("fontSize=12", "fontSize=11")
    cells.append(cell("legend", "Key", ZONE, 40, ly, 680, 70))
    cells.append(cell("legend_ours", "Our person", small + "fillColor=#DAE8FC;strokeColor=#6C8EBF;", 52, ly + 28, 130, 32))
    cells.append(cell("legend_group", "Stakeholder group", small + "fillColor=#D5E8D4;strokeColor=#82B366;", 194, ly + 28, 130, 32))
    if gap: cells.append(cell("legend_gap", "Group with no owner", small + "fillColor=#F8CECC;strokeColor=#B85450;", 336, ly + 28, 140, 32))
    cells.append(cell("legend_line", "A line: owns that relationship", TEXT, 488 if gap else 336, ly + 28, 220, 32))
    return page("Who owns each relationship", cells)


def nice(d):
    return f"{d.day} {d:%b %Y}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--people", required=True)
    ap.add_argument("--on", required=True); ap.add_argument("--from", dest="start"); ap.add_argument("--to", dest="end")
    ap.add_argument("--timebox-days", type=int, default=14); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); folder = pathlib.Path(a.folder)
    if "received" in folder.resolve().parts: print("STOP received: the register is kept beside received material, not in it"); sys.exit(1)
    try:
        on = dt.date.fromisoformat(a.on)
        end = dt.date.fromisoformat(a.end) if a.end else on
        start = dt.date.fromisoformat(a.start) if a.start else end - dt.timedelta(days=27)
        st, contacts, history, raci = (read(folder, "stakeholders.csv"), read(folder, "contacts.csv", False),
                                       read(folder, "history.csv", False), read(folder, "raci.csv", False))
        everyone = list(csv.DictReader(open(a.people, newline="", encoding="utf-8")))
        ours = [r for r in everyone if (r.get("side") or "").strip() == "ours"]
    except (OSError, ValueError, KeyError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    our_names, names, found = {r["name"].strip() for r in ours}, {p["name"] for p in st}, []
    bad = found.append
    for p in st:
        n = p["name"] or "(no name)"
        for col, words in (("influence", LEVELS), ("interest", LEVELS), ("stance", STANCES), ("wanted", STANCES), ("how", HOW + [""]), ("how_often", list(OFTEN) + [""])):
            if p[col] not in words: bad(f"{n}: {col} '{p[col]}' is not one of {'/'.join(w for w in words if w)}")
        if p["owner"] and p["owner"] not in our_names: bad(f"{n}: owner '{p['owner']}' is not on our side in people.csv")
        if p["influence"] == "High" and not (p["owner"] and p["how_often"]): bad(f"{n}: High influence and no owner or how often")
    for c in contacts:
        if not day(c["date"]): bad(f"contact '{c['date']}': date is not YYYY-MM-DD")
        if c["name"] not in names: bad(f"contact on {c['date']}: '{c['name']}' is not in stakeholders.csv")
        if c["our_person"] not in our_names: bad(f"contact on {c['date']}: '{c['our_person']}' is not on our side in people.csv")
        if c["how"] not in HOW: bad(f"contact on {c['date']}: how '{c['how']}' is not one of {'/'.join(HOW)}")
    for h in history:
        if not day(h["date"]): bad(f"history '{h['date']}': date is not YYYY-MM-DD")
        if not h["reason"]: bad(f"history {h['date']} {h['name']}: no reason")
        if not h["by"] or STAND_IN.search(h["by"]): bad(f"history {h['date']} {h['name']}: 'by' must be the name of the person who judged it")
    for r in raci:
        acc = [x for x in re.split(r";\s*", r["accountable"]) if x]
        if len(acc) != 1: bad(f"RACI '{r['area']}': {len(acc)} accountable (exactly 1)")
        if not r["responsible"]: bad(f"RACI '{r['area']}': no responsible")
    seen = [(day(c["date"]), c) for c in contacts if day(c["date"])]
    last = {n: max((d for d, c in seen if c["name"] == n and d <= on), default=None) for n in names}
    interval = lambda p: a.timebox_days if OFTEN.get(p["how_often"]) == -1 else OFTEN.get(p["how_often"])
    overdue = {p["name"] for p in st if interval(p) and (last[p["name"]] is None or (on - last[p["name"]]).days > interval(p))}
    period = [c for d, c in seen if start <= d <= end]
    groups, gaps = sorted({p["group"] for p in st}), []
    for g in groups:
        if not any(p["owner"] for p in st if p["group"] == g): gaps.append(f"group '{g}' has no owner")
    for p in st:
        if p["influence"] == "High" and p["stance"] in ("Critic", "Blocker") and not any(c["name"] == p["name"] for c in period):
            gaps.append(f"{p['name']}: High influence, {p['stance']}, no contact from {start} to {end}")
    moves = [h for h in history if h["field"] == "stance" and day(h["date"]) and start <= day(h["date"]) <= end]
    toward = sum(1 for h in moves for p in st if p["name"] == h["name"] and h["old"] in RANK and h["new"] in RANK and p["wanted"] in RANK
                 and abs(RANK[h["new"]] - RANK[p["wanted"]]) < abs(RANK[h["old"]] - RANK[p["wanted"]]))
    facts, eng = [], []
    owned = sum(1 for g in groups if any(p["owner"] for p in st if p["group"] == g))
    one_acc = sum(1 for r in raci if len([x for x in re.split(r";\s*", r["accountable"]) if x]) == 1)
    facts.append(("client", f"Stakeholder groups: {len(groups)}; with a named owner: {owned} of {len(groups)}; stakeholders: {len(st)}; contacts from {start} to {end}: {len(period)}"))
    facts.append(("client", f"Areas: {len(raci)}; with exactly one accountable: {one_acc} of {len(raci)}; with a responsible: {sum(1 for r in raci if r['responsible'])} of {len(raci)}"))
    facts.append(("client", f"Overdue for contact on {on}: {len(overdue)} of {len(st)} stakeholders"))
    facts.append(("internal", f"Stance changes from {start} to {end}: {len(moves)}; towards wanted: {toward}"))
    facts.append(("internal", f"High-influence Critic or Blocker with no contact from {start} to {end}: {sum(1 for x in gaps if 'High influence' in x)}"))
    for g in groups:
        mem = [p for p in st if p["group"] == g]
        own = sorted({p["owner"] for p in mem if p["owner"]})
        lc = max((last[p["name"]] for p in mem if last[p["name"]]), default=None)
        cnt, od = sum(1 for c in period if c["name"] in {p["name"] for p in mem}), sum(1 for p in mem if p["name"] in overdue)
        facts.append(("client", f"Group {g}: stakeholders {len(mem)}; owners {', '.join(own) or 'none'}; contacts {cnt}; last contact {lc or 'none'}; overdue {od} of {len(mem)}"))
        eng.append([g, len(mem), "; ".join(own), cnt, lc or "", od, sum(1 for p in mem if p["influence"] == "High")])
    for o in sorted({p["owner"] for p in st if p["owner"]}):
        mine = [p for p in st if p["owner"] == o]
        due = round(sum(30 / interval(p) for p in mine if interval(p)) + 1e-9)
        facts.append(("client", f"Owner {o}: groups {', '.join(sorted({p['group'] for p in mine}))}; relationships {len(mine)}; "
                                f"contacts due a month {due}; contacts from {start} to {end}: {sum(1 for c in period if c['our_person'] == o)}"))
    for p in sorted(st, key=lambda p: p["name"]):
        facts.append(("internal", f"{p['name']} ({p['group']}): influence {p['influence']}, interest {p['interest']}, stance {p['stance']}, wanted {p['wanted']}, last contact {last[p['name']] or 'none'}, overdue {'yes' if p['name'] in overdue else 'no'}"))
    print("".join(f"BLOCKER {m}\n" for m in found) + "".join(f"gap {g}\n" for g in gaps), end="")
    for n in sorted(overdue): print(f"overdue {n}: last contact {last[n] or 'none'}")
    if not a.check:
        with open(folder / "facts.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "kind", "where", "dated", "audience", "says"])
            for k, (aud, says) in enumerate(facts, 1): w.writerow([f"STK-{k}", "fact", f"{folder.as_posix()}/stakeholders.csv", on, aud, says])
        with open(folder / "engagement.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["group", "stakeholders", "owners", "contacts", "last_contact", "overdue", "high_influence"]); w.writerows(eng)
        (folder / "grid.drawio").write_text(grid(st, on), encoding="utf-8")
        (folder / "owners.drawio").write_text(owners_picture(st, ours), encoding="utf-8")
    print(f"{len(found)} blockers, {len(gaps)} gaps, {len(overdue)} overdue; {len(st)} stakeholders in {len(groups)} groups, "
          f"{len(period)} contacts from {start} to {end}" + ("" if a.check else f"; wrote {len(facts)} facts"))
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
