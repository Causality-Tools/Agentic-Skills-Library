"""Checks .drawio files against the mechanical rules of the draw-diagram skill. Read-only.

Run: python scripts/check_drawio.py --in <file.drawio or folder> [--in ...]

Rules, per page:
  compressed  the page holds a literal <mxGraphModel>, not an encoded payload
  stencil     no shape library (shape=mxgraph.*, stencil(...)) and no embedded image
  id          every cell has an id, and no id is used twice on a page
  flat        every cell sits on a layer (parent "1"), with absolute geometry
  end         each connector end is a cell that exists, or a fixed point of its own
  overlap     no two boxes overlap; a zone (fillColor=none) may hold boxes whole
  label       a label fits its box by the rough rule below; a connector label is short
  legend      when anything is dashed, a cell with an id starting "legend" explains it
  through     a connector's straight runs (fixed ends and waypoints) cross no other box

Rough label rule: a character is half the font size wide (0.56 when bold), a line is 1.2
times the font size high, a box keeps 4 px clear on each side. Words wrap when the style
has whiteSpace=wrap. A diamond has half the room of a rectangle, an ellipse 0.7 of it, a
slanted or six-sided box 0.8. A connector label has at most 30 characters a line, and on a
straight run between two fixed ends it is no wider than the run less 20 px. The rule errs
on the side of "too long"; the exported picture decides.

Exit 0 no findings, 1 findings, 2 could not run. Last lines: counts only.
"""
import argparse, html, math, pathlib, re, sys
import xml.etree.ElementTree as ET

CHAR, BOLD, LINE, PAD, EDGE_LABEL = 0.5, 0.56, 1.2, 4, 30
ROOM = {"rhombus": 0.5, "ellipse": 0.7, "parallelogram": 0.8, "hexagon": 0.8}


def style_of(cell):
    out = {}
    for part in (cell.get("style") or "").split(";"):
        key, _, val = part.partition("=")
        if key: out[key.strip()] = val.strip()
    return out


def num(s, default=0.0):
    try: return float(s)
    except (TypeError, ValueError): return default


def label_lines(value):
    """A label as (text, bold) lines: tags stripped first, entities unescaped second."""
    lines = []
    for raw in re.split(r"(?i)<\s*(?:br|hr|/p|/div|/li)\s*/?\s*>", value or ""):
        bold = bool(re.search(r"(?i)<\s*(b|strong)\b", raw))
        lines.append((html.unescape(re.sub(r"<[^>]*>", "", raw)).strip(), bold))
    while lines and not lines[-1][0]: lines.pop()
    return lines


def rows_needed(text, per_char, room, wrap):
    """How many rows the text takes in `room` px, and the widest unbreakable piece."""
    if not text: return 1, 0.0
    if not wrap: return 1, len(text) * per_char
    rows, used, widest = 1, 0.0, 0.0
    for word in text.split():
        w = len(word) * per_char
        widest = max(widest, w)
        if used and used + per_char + w > room: rows, used = rows + 1, w
        else: used = used + (per_char if used else 0) + w
    return rows, widest


def check_label(cid, cell, st, box, zone):
    lines = label_lines(cell.get("value"))
    if not lines: return []
    size = num(st.get("fontSize"), 12)
    all_bold = int(num(st.get("fontStyle"), 0)) & 1
    x, y, w, h = box
    room = w - 2 * PAD - num(st.get("spacingLeft")) - num(st.get("spacingRight"))
    room *= next((f for k, f in ROOM.items() if k in st or st.get("shape") == k), 1)
    wrap = st.get("whiteSpace") == "wrap" and not zone
    rows, widest = 0, 0.0
    for text, bold in lines:
        r, wd = rows_needed(text, size * (BOLD if bold or all_bold else CHAR), room, wrap)
        rows, widest = rows + r, max(widest, wd)
    out = []
    if widest > room:
        out.append(f"label: '{cid}' has a line or word about {widest:.0f} px wide in {room:.0f} px of room")
    need = rows * size * LINE + 2 * PAD
    if not zone and need > h:
        out.append(f"label: '{cid}' needs about {need:.0f} px of height for {rows} rows and has {h:.0f}")
    return out


def end_point(cell, st, geo, boxes, which):
    """Where a connector end is fixed: (x, y), or None when the router decides."""
    ref = cell.get("source" if which == "exit" else "target")
    if ref in boxes and f"{which}X" in st and f"{which}Y" in st:
        x, y, w, h = boxes[ref]
        return (x + num(st[f"{which}X"]) * w, y + num(st[f"{which}Y"]) * h)
    if not ref and geo is not None:
        p = geo.find(f"mxPoint[@as='{'sourcePoint' if which == 'exit' else 'targetPoint'}']")
        if p is not None: return (num(p.get("x")), num(p.get("y")))
    return None


def crosses(a, b, box):
    """True when the axis-aligned run a-b passes through the inside of the box."""
    x, y, w, h = box
    (x1, y1), (x2, y2) = a, b
    if abs(x1 - x2) < 1: return x + 1 < x1 < x + w - 1 and min(y1, y2) < y + h - 1 and max(y1, y2) > y + 1
    if abs(y1 - y2) < 1: return y + 1 < y1 < y + h - 1 and min(x1, x2) < x + w - 1 and max(x1, x2) > x + 1
    return False


def check_page(model):
    out, seen, cells = [], set(), []
    root = model.find("root")
    for c in (root.iter("mxCell") if root is not None else []):
        cid = c.get("id")
        if not cid: out.append("id: a cell has no id")
        elif cid in seen: out.append(f"id: '{cid}' is used more than once")
        seen.add(cid or "")
        cells.append(c)
    layers = {c.get("id") for c in cells if c.get("parent") == "0"}
    boxes, zones, edges, dashed = {}, set(), [], False
    for c in cells:
        cid, st, geo = c.get("id") or "?", style_of(c), c.find("mxGeometry")
        if c.get("parent") in (None, "0"): continue
        low = (c.get("style") or "").lower()
        if "mxgraph." in low or "stencil(" in low or "image=" in low or st.get("shape") == "image":
            out.append(f"stencil: '{cid}' uses a shape library or an embedded image")
        if c.get("parent") not in layers: out.append(f"flat: '{cid}' sits inside '{c.get('parent')}', not on the page")
        if st.get("dashed") == "1": dashed = True
        if c.get("vertex") == "1":
            if geo is None or geo.get("relative") == "1":
                out.append(f"flat: '{cid}' has no absolute geometry"); continue
            boxes[cid] = (num(geo.get("x")), num(geo.get("y")), num(geo.get("width")), num(geo.get("height")))
            if st.get("fillColor") == "none" and "text" not in st: zones.add(cid)
        elif c.get("edge") == "1": edges.append((c, st, geo))
    for c in cells:
        cid = c.get("id") or "?"
        if cid in boxes: out += check_label(cid, c, style_of(c), boxes[cid], cid in zones)
    ids = sorted(boxes)
    for i, a in enumerate(ids):
        ax, ay, aw, ah = boxes[a]
        for b in ids[i + 1:]:
            bx, by, bw, bh = boxes[b]
            if min(ax + aw, bx + bw) - max(ax, bx) <= 0.5 or min(ay + ah, by + bh) - max(ay, by) <= 0.5: continue
            a_in_b = bx <= ax and by <= ay and ax + aw <= bx + bw and ay + ah <= by + bh
            b_in_a = ax <= bx and ay <= by and bx + bw <= ax + aw and by + bh <= ay + ah
            if (a_in_b and b in zones) or (b_in_a and a in zones): continue
            out.append(f"overlap: '{a}' and '{b}' overlap")
    for c, st, geo in edges:
        cid = c.get("id") or "?"
        for attr, point in (("source", "sourcePoint"), ("target", "targetPoint")):
            ref = c.get(attr)
            if ref and ref not in seen: out.append(f"end: '{cid}' has {attr} '{ref}', which is not on the page")
            elif not ref and (geo is None or geo.find(f"mxPoint[@as='{point}']") is None):
                out.append(f"end: '{cid}' has no {attr} and no {point}")
        longest = max((len(t) for t, _ in label_lines(c.get("value"))), default=0)
        if longest > EDGE_LABEL:
            out.append(f"label: connector '{cid}' has a label line of {longest} characters (limit {EDGE_LABEL})")
        way = [(num(p.get("x")), num(p.get("y"))) for p in geo.findall("Array[@as='points']/mxPoint")] if geo is not None else []
        path = [end_point(c, st, geo, boxes, "exit")] + way + [end_point(c, st, geo, boxes, "entry")]
        if len(path) == 2 and None not in path and longest:
            (x1, y1), (x2, y2) = path
            run, wide = abs(x1 - x2) + abs(y1 - y2), longest * num(st.get("fontSize"), 11) * CHAR
            if abs(y1 - y2) < 1 and wide > run - 20:
                out.append(f"label: connector '{cid}' has a label about {wide:.0f} px wide on a run of {run:.0f} px")
        for a, b in zip(path, path[1:]):
            if a is None or b is None: continue
            for bid in ids:
                if bid in zones or bid in (c.get("source"), c.get("target")): continue
                if crosses(a, b, boxes[bid]): out.append(f"through: connector '{cid}' runs through '{bid}'")
    if dashed and not any((c.get("id") or "").lower().startswith("legend") for c in cells):
        out.append("legend: something is dashed and no cell has an id starting 'legend'")
    return out, len(boxes), len(edges)


def check_file(path):
    """Findings for one file, with counts; raises ValueError when it cannot be read as a diagram."""
    try: tree = ET.parse(path)
    except (ET.ParseError, OSError, UnicodeError) as e: raise ValueError(f"cannot read as XML ({e})")
    top = tree.getroot()
    if top.tag == "mxGraphModel": pages = [("page 1", top, None)]
    elif top.tag == "mxfile": pages = [(d.get("name") or f"page {i}", d.find("mxGraphModel"), d) for i, d in enumerate(top.findall("diagram"), 1)]
    else: raise ValueError(f"top element is <{top.tag}>, not <mxfile>")
    if not pages: raise ValueError("no <diagram> page in the file")
    out, boxes, edges = [], 0, 0
    for name, model, d in pages:
        if model is None:
            why = "compressed: the page is an encoded payload, not plain XML" if (d.text or "").strip() else "compressed: the page is empty"
            out.append(f"[{name}] {why}"); continue
        found, b, e = check_page(model)
        out += [f"[{name}] {f}" for f in found]; boxes += b; edges += e
    return out, len(pages), boxes, edges


def main():
    ap = argparse.ArgumentParser(description="Check .drawio files against the draw-diagram rules. Read-only.")
    ap.add_argument("--in", dest="inp", action="append", required=True, help="a .drawio file, or a folder of them")
    args = ap.parse_args()
    files = []
    for raw in args.inp:
        p = pathlib.Path(raw)
        if p.is_dir(): files += sorted(p.rglob("*.drawio"))
        elif p.is_file(): files.append(p)
        else: print(f"could not run: {raw} is not a file or folder"); return 2
    if not files: print("could not run: no .drawio file found"); return 2
    total = pages = boxes = edges = bad = unread = 0
    for f in files:
        try: found, p, b, e = check_file(f)
        except ValueError as err:
            print(f"{f}: could not run: {err}"); unread += 1; continue
        for line in found: print(f"{f}: {line}")
        total += len(found); pages += p; boxes += b; edges += e; bad += bool(found)
    print(f"files {len(files)}, pages {pages}, boxes {boxes}, connectors {edges}")
    print(f"findings {total} in {bad} file(s), unreadable {unread}")
    return 2 if unread else (1 if total else 0)


if __name__ == "__main__":
    sys.exit(main())
