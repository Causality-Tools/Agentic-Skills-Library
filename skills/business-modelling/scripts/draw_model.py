"""Draws a process (swimlanes) or a context diagram as a plain draw.io file, from a CSV a person can read.

    python3 draw_model.py --kind process --in analysis/models/<name>/current.csv --out <file.drawio> [--title "..."]
    python3 draw_model.py --kind context --in analysis/models/<name>/context.csv --out <file.drawio> --system "<name>"

process CSV: id,lane,step,kind,next,pain,source. kind is start, task, decision or end; next lists the ids that
follow, separated by ';', each optionally 'id:label' ("S4:Yes;S6:No"). A step with a pain gets a numbered red
badge, numbered in file order (P1, P2...), and the legend says so. Lanes are columns across the page in the order they
first appear, steps flow down in rows by how far they are from the start, so a process fits a portrait page;
a step that loops back is routed down the right of its lane.
context CSV: entity,flow_in,flow_out,source. The system sits in the centre; each entity's flows into and out of
it are labelled arrows (30 characters a line at most).
Blockers, nothing written (exit 1): a repeated id, a kind outside its words, a next naming no step, no start or
no end, an end with a next, a start or task with no next, a decision with fewer than 2, a step no start reaches,
a context row with no flow. Exit 0 written, 2 could not run. The last line gives counts.
"""
import argparse, csv, html, pathlib, sys

KINDS = ("start", "task", "decision", "end")
BOX = "whiteSpace=wrap;html=1;fontFamily=Helvetica;fontSize=12;fontColor=#333333;"
SHAPE = {"start": "ellipse;fillColor=#DAE8FC;strokeColor=#6C8EBF;", "end": "ellipse;fillColor=#DAE8FC;strokeColor=#6C8EBF;",
         "task": "rounded=1;absoluteArcSize=1;arcSize=12;fillColor=#FFFFFF;strokeColor=#666666;",
         "decision": "rhombus;fillColor=#FFF2CC;strokeColor=#D6B656;"}
ZONE = "rounded=0;fillColor=none;strokeColor=#C9C9C9;html=1;"
TEXT = "text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontFamily=Helvetica;fontSize=11;fontColor=#666666;"
EDGE = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontFamily=Helvetica;fontSize=10;fontColor=#666666;strokeColor=#666666;"
        "endArrow=block;endFill=1;labelBackgroundColor=#FFFFFF;")
W, GAP = 150, 64


def rows_for(text, room, per):
    n, used = 1, 0.0
    for w in text.split():
        if used and used + per + len(w) * per > room: n, used = n + 1, len(w) * per
        else: used += (per if used else 0) + len(w) * per
    return n


def need(kind, text):
    factor = {"decision": 0.5, "start": 0.7, "end": 0.7}.get(kind, 1)
    return int(rows_for(text, (W - 8) * factor, 12 * (0.5 if kind == "decision" else 0.56)) * 14.4 + 16)


def cell(cid, value, style, x, y, w, h):
    return (f'<mxCell id="{cid}" value="{html.escape(value, quote=True)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')


def edge(cid, src, dst, label, hints, points):
    pts = "".join(f'<mxPoint x="{x:.0f}" y="{y:.0f}"/>' for x, y in points)
    return (f'<mxCell id="{cid}" value="{html.escape(label, quote=True)}" style="{EDGE}{hints}" edge="1" parent="1" source="{src}" '
            f'target="{dst}"><mxGeometry relative="1" as="geometry">{"<Array as=" + chr(34) + "points" + chr(34) + ">" + pts + "</Array>" if pts else ""}'
            "</mxGeometry></mxCell>")


def wrap30(text):
    out, line = [], ""
    for w in text.split():
        if line and len(line) + 1 + len(w) > 30: out.append(line); line = w
        else: line = f"{line} {w}".strip()
    return "<br>".join(out + [line])


def page(name, cells):
    return (f'<mxfile host="app.diagrams.net" type="device"><diagram name="{html.escape(name, quote=True)}" id="model">'
            '<mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" page="1" pageScale="1" background="#FFFFFF"><root>'
            '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")


def check_process(rows):
    ids, nexts = [r["id"] for r in rows], {}
    bad = [f"id '{d}' is used more than once" for d in sorted({i for i in ids if ids.count(i) > 1})]
    for r in rows:
        if r["kind"] not in KINDS: bad.append(f"{r['id']}: kind '{r['kind']}' is not one of {'/'.join(KINDS)}")
        nexts[r["id"]] = [(n.split(":", 1)[0].strip(), n.split(":", 1)[1].strip() if ":" in n else "") for n in r["next"].split(";") if n.strip()]
        for n, _ in nexts[r["id"]]:
            if n not in ids: bad.append(f"{r['id']}: next '{n}' is not a step")
        k, n = r["kind"], len(nexts[r["id"]])
        if k == "end" and n: bad.append(f"{r['id']}: an end has no next")
        if k in ("start", "task") and not n: bad.append(f"{r['id']}: a {k} needs a next")
        if k == "decision" and n < 2: bad.append(f"{r['id']}: a decision needs 2 or more next steps")
    starts = [r["id"] for r in rows if r["kind"] == "start"]
    if not starts: bad.append("no start")
    if not any(r["kind"] == "end" for r in rows): bad.append("no end")
    seen, todo = set(), list(starts)
    while todo:
        u = todo.pop()
        if u in seen: continue
        seen.add(u); todo += [n for n, _ in nexts.get(u, []) if n in ids]
    bad += [f"{i}: no start reaches it" for i in ids if starts and i not in seen]
    return bad, nexts


def process(rows, nexts, title):
    """Lanes side by side across the page, steps flowing down, so a process fits a portrait page."""
    by = {r["id"]: r for r in rows}
    lanes = list(dict.fromkeys(r["lane"] for r in rows))
    state, back = {}, set()
    def dfs(u):
        state[u] = 1
        for v, _ in nexts[u]:
            if state.get(v) == 1: back.add((u, v))
            elif v not in state: dfs(v)
        state[u] = 2
    for r in rows:
        if r["kind"] == "start" and r["id"] not in state: dfs(r["id"])
    preds = {u: [p for p in by for v, _ in nexts[p] if v == u and (p, u) not in back] for u in by}
    order, done = [], set()
    while len(order) < len(by):
        u = next(i for i in by if i not in done and all(p in done for p in preds[i]))
        order.append(u); done.add(u)
    row, taken = {}, set()
    for u in order:
        r = max((row[p] + 1 for p in preds[u]), default=0)
        while (by[u]["lane"], r) in taken: r += 1
        row[u] = r; taken.add((by[u]["lane"], r))
    h = max([60] + [need(r["kind"], r["step"]) for r in rows])
    lane_w, top, left = W + 96, 50, 40
    pains = [r["id"] for r in rows if r["pain"]]
    height = 40 + (max(row.values()) + 1) * (h + GAP) - GAP + 30
    cells = [cell("t_title", f"<b>{html.escape(title)}</b>", TEXT.replace("fontSize=11", "fontSize=13"), left, 10, max(300, len(lanes) * lane_w), 30)]
    for k, lane in enumerate(lanes):
        cells.append(cell(f"z_lane{k}", "", ZONE, left + k * lane_w, top, lane_w, height))
        cells.append(cell(f"t_lane{k}", f"<b>{html.escape(lane)}</b>", TEXT.replace("fontColor=#666666", "fontColor=#333333"), left + k * lane_w + 8, top + 6, lane_w - 16, 28))
    pos = {u: (left + lanes.index(by[u]["lane"]) * lane_w + 26, top + 40 + row[u] * (h + GAP)) for u in by}
    for r in rows:
        x, y = pos[r["id"]]
        label = html.escape(r["step"]) if r["kind"] == "decision" else f"<b>{html.escape(r['step'])}</b>"
        cells.append(cell(f"n_{r['id']}", label, SHAPE[r["kind"]] + BOX, x, y, W, h))
        if r["pain"]:
            cells.append(cell(f"n_pain_{r['id']}", f"<b>P{pains.index(r['id']) + 1}</b>", "ellipse;html=1;fillColor=#F8CECC;strokeColor=#B85450;"
                              "fontFamily=Helvetica;fontSize=10;fontColor=#9C0006;", x + W + 6, y, 30, 22))
    edges, used = [], {}
    occupied = {(lanes.index(by[u]["lane"]), row[u]) for u in by}
    for r in rows:
        u = r["id"]
        for i, (v, label) in enumerate(nexts[u]):
            (xs, ys), (xt, yt) = pos[u], pos[v]
            lu, lv = lanes.index(by[u]["lane"]), lanes.index(by[v]["lane"])
            between = any((k, row[v]) in occupied for k in range(min(lu, lv) + 1, max(lu, lv)))
            if row[v] == row[u] + 1 and (u, v) not in back and not between:
                yg = ys + h + GAP / 2 + (i - (len(nexts[u]) - 1) / 2) * 8
                hints = "exitX=0.5;exitY=1;entryX=0.5;entryY=0;"
                pts = [] if lu == lv else [(xs + W / 2, yg), (xt + W / 2, yg)]
            elif row[v] > row[u] and (u, v) not in back:
                slot = used.get((lu, "left"), 0); used[(lu, "left")] = slot + 1
                xc = left + lu * lane_w + 8 + 5 * (slot % 3)
                hints, pts = "exitX=0;exitY=0.5;entryX=0.5;entryY=0;", [(xc, ys + h / 2), (xc, yt - GAP / 2), (xt + W / 2, yt - GAP / 2)]
            else:
                slot = used.get((lu, "right"), 0); used[(lu, "right")] = slot + 1
                xc, yc = left + (lu + 1) * lane_w - 8 - 5 * (slot % 3), yt - GAP / 2 - 8 - 5 * (slot % 3)
                hints, pts = "exitX=1;exitY=0.5;entryX=0.5;entryY=0;", [(xc, ys + h / 2), (xc, yc), (xt + W / 2, yc)]
            edges.append(edge(f"e_{u}_{v}", f"n_{u}", f"n_{v}", label, hints, pts))
    cells += edges
    ly = top + height + 20
    cells.append(cell("legend", "", ZONE.replace("rounded=0", "rounded=1"), left, ly, 640, 56))
    items = [("legend_start", "Start or end", SHAPE["start"]), ("legend_task", "Step", SHAPE["task"]), ("legend_decision", "Choice", SHAPE["decision"])]
    for k, (cid, word, style) in enumerate(items):
        cells.append(cell(cid, word, style + BOX.replace("fontSize=12", "fontSize=10"), left + 12 + k * 130, ly + 10, 118, 36))
    if pains:
        cells.append(cell("legend_pain", "<b>P1</b>", "ellipse;html=1;fillColor=#F8CECC;strokeColor=#B85450;fontFamily=Helvetica;fontSize=10;fontColor=#9C0006;", left + 408, ly + 17, 30, 22))
        cells.append(cell("legend_pain_text", "Pain point, as numbered in the table", TEXT, left + 442, ly + 10, 190, 36))
    return page(title, cells), len(edges), len(pains), len(lanes)


def context(rows, system, title):
    left, right = rows[0::2], rows[1::2]
    eh, gap = 70, 100
    n = max(len(left), len(right))
    sh = n * gap - (gap - eh)
    sx = 40 + 170 + 200
    cells = [cell("t_title", f"<b>{html.escape(title)}</b>", TEXT.replace("fontSize=11", "fontSize=13"), 40, 10, 940, 30),
             cell("n_system", f"<b>{html.escape(system)}</b>", "rounded=1;absoluteArcSize=1;arcSize=12;fillColor=#D5E8D4;strokeColor=#82B366;" + BOX, sx, 60, 200, sh)]
    flows = 0
    for side, group in (("l", left), ("r", right)):
        x = 40 if side == "l" else sx + 200 + 200
        for k, r in enumerate(group):
            y, cid = 60 + k * gap, f"n_{side}{k}"
            cells.append(cell(cid, f"<b>{html.escape(r['entity'])}</b>", "rounded=1;absoluteArcSize=1;arcSize=12;fillColor=#F8CECC;strokeColor=#B85450;" + BOX, x, y, 170, eh))
            for frac, flow, inward in ((0.3, r["flow_in"], True), (0.7, r["flow_out"], False)):
                if not flow: continue
                rel = (y + frac * eh - 60) / sh
                ent_x, sys_x = (1, 0) if side == "l" else (0, 1)
                if inward: hints, s, t = f"exitX={ent_x};exitY={frac};entryX={sys_x};entryY={rel:.4f};", cid, "n_system"
                else: hints, s, t = f"exitX={sys_x};exitY={rel:.4f};entryX={ent_x};entryY={frac};", "n_system", cid
                cells.append(edge(f"e_{s}_{t}", s, t, wrap30(flow), hints, [])); flows += 1
    ly = 60 + sh + 30
    cells += [cell("legend", "", ZONE.replace("rounded=0", "rounded=1"), 40, ly, 600, 56),
              cell("legend_system", "The system", "rounded=1;fillColor=#D5E8D4;strokeColor=#82B366;" + BOX.replace("fontSize=12", "fontSize=10"), 52, ly + 10, 120, 36),
              cell("legend_entity", "Outside it, owned by others", "rounded=1;fillColor=#F8CECC;strokeColor=#B85450;" + BOX.replace("fontSize=12", "fontSize=10"), 184, ly + 10, 150, 36),
              cell("legend_arrow", "An arrow: what flows, and which way", TEXT, 346, ly + 10, 280, 36)]
    return page(title, cells), flows, len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=("process", "context"), required=True); ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--title"); ap.add_argument("--system")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if "received" in out.resolve().parts: print("STOP received: draw beside the received material, not in it"); sys.exit(1)
    try:
        rows = [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(open(a.src, newline="", encoding="utf-8"))]
        need_cols = ("id", "lane", "step", "kind", "next", "pain") if a.kind == "process" else ("entity", "flow_in", "flow_out")
        if not rows or any(c not in rows[0] for c in need_cols): raise ValueError(f"{a.src} needs the columns {','.join(need_cols)}")
        if a.kind == "context" and not a.system: raise ValueError("--system names the system at the centre")
    except (OSError, ValueError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    title = a.title or pathlib.Path(a.src).stem.replace("-", " ").capitalize()
    if a.kind == "process":
        bad, nexts = check_process(rows)
    else:
        bad, nexts = [f"{r['entity'] or '(no name)'}: no flow in or out" for r in rows if not (r["flow_in"] or r["flow_out"])], None
    if bad:
        for b in bad: print(f"BLOCKER {b}")
        print(f"{len(bad)} blockers; nothing written"); sys.exit(1)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.kind == "process":
        xml, n_edges, n_pains, n_lanes = process(rows, nexts, title)
        summary = f"{len(rows)} steps in {n_lanes} lanes, {n_edges} connectors, {n_pains} pains"
    else:
        xml, flows, ents = context(rows, a.system, title)
        summary = f"{ents} entities, {flows} flows"
    out.write_text(xml, encoding="utf-8")
    print(f"0 blockers; {summary}; wrote {out}")


if __name__ == "__main__":
    main()
