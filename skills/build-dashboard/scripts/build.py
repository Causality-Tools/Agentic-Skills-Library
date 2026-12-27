"""Builds one self-contained dashboard file from a template, a stylesheet, a script and a file of aggregates.

Run: python scripts/build.py --in <folder> --out <folder> [--config <file>] [--check] [--public]

<folder> holds template.html, style.css, app.js and data.json (start from this skill's assets/ folder).
Writes <out>/dashboard.html, or with --public <out>/dashboard-public.html, which holds only the 'meta' and
'publication' blocks of the data: the figures cleared for release and nothing else.

Refuses to build (exit 1, nothing written) when:
  - the data holds a column the config marks personal, a '_row' column, or text that looks like an email address
  - the data is not aggregates: more cells than 'max_cells', a cell row of the wrong length, a negative count,
    or a share whose numerator is larger than its denominator
  - the page would not reproduce the generator's own figures: 'expect' is missing or disagrees with the cells
  - 'meta.synthetic' is not stated as true or false, or the title or data-to date is missing
  - anything would be loaded from outside the file: an http(s) or // address in a src, href, url() or
    @import, any network call in the script, an address inside the script, or a missing content security policy
  - the page links out with <a href="http..."> and the config does not say "allow_links": true
An address that only appears as text (a source citation) is allowed and counted.

--config (JSON, all optional): {"personal": [column names], "allow_links": false, "max_cells": 20000, "name": "dashboard",
"accept": [stop rules]}
Stop rules (SKILL.md, Flag and go on): build-refused (any refusal above), small-cells (more than 20% of cells below the
minimum count), file-too-large (over 5 MB). One that fires puts its name on the first line and nothing is written. The
last two may be listed under "accept", by a person; a refusal never.
--check runs every test and writes nothing. Exit 0 built, 1 stopped by a rule, 2 could not run. Same inputs, same file.
"""
import argparse, contextlib, io, json, math, pathlib, re, sys

Z = {90: 1.644854, 95: 1.959964, 99: 2.575829}
ADDRESS = r"(?:https?:)?//[A-Za-z0-9]"
LOADS = [  # (which part, what it means, pattern)
    ("template", "a resource loaded by address", r"<(?!a\b)[a-z][^>]*\b(?:src|srcset|href|poster|action|formaction|data|manifest)\s*=\s*[\"']?\s*" + ADDRESS),
    ("template", "a frame, embedded object or base address", r"<(?:iframe|object|embed|base|frame)\b"),
    ("style", "a stylesheet address", r"url\(\s*[\"']?\s*" + ADDRESS + r"|@import"),
    ("script", "a network call", r"\b(?:fetch|importScripts|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b|\bimport\s*\(|\bimport\s+[^;]*\bfrom\b|new\s+(?:Shared)?Worker\b"),
    ("script", "an address inside the script", r"[\"'`]\s*" + ADDRESS),
]


def wilson(k, n, z):
    """The same formula as app.js. Keep the two identical."""
    if not n:
        return 0.0, 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def walk(x, keys, strings):
    if isinstance(x, dict):
        for k, v in x.items():
            keys.add(k)
            walk(v, keys, strings)
    elif isinstance(x, list):
        for v in x:
            walk(v, keys, strings)
    elif isinstance(x, str):
        strings.append(x)


STOPS, ACCEPTED = [], []                                             # stop rules that fired: not accepted, and accepted by a person


def stop_rule(rule, fired, what, cfg):
    """A 'Flag and go on' rule of SKILL.md. Fired, it ends the run unless the config's "accept" list names it."""
    if fired and rule in (cfg.get("accept") or []):
        ACCEPTED.append(rule)
        print(f"accepted by a person in the config: {rule}: {what}")
    elif fired:
        STOPS.append(f"STOP {rule}: {what}")


def stop_here():
    """Ends the run when a rule fired and was not accepted: exit 1, nothing written."""
    if STOPS:
        print(f'{len(STOPS)} stop rule(s) fired: nothing written. Deal with the cause, or a person adds the rule to "accept" in the config')
        sys.exit(1)


def stops_first(main):
    """Runs main and prints any STOP line before everything else: the first line of a stopped run names the rule."""
    held = io.StringIO()
    try:
        with contextlib.redirect_stdout(held):
            main()
    finally:
        sys.stdout.write("".join(s + "\n" for s in STOPS) + held.getvalue())


def check_data(data, cfg, public):
    """Problems that stop the build, and a few counts for the summary."""
    bad, meta = [], data.get("meta", {})
    for k in ("title", "data_to"):
        if not meta.get(k):
            bad.append(f"meta.{k} is missing")
    if not isinstance(meta.get("synthetic"), bool):
        bad.append("meta.synthetic must be true or false: say whether the data is invented")
    keys, strings = set(), []
    walk(data, keys, strings)
    cells = data.get("cells") or {}
    cols = cells.get("columns", [])
    names = {str(k).lower() for k in keys | set(cols) | set(data.get("dims", {}))}
    private = sorted(names & ({"_row"} | {c.lower() for c in cfg.get("personal", [])}))
    if private:
        bad.append(f"personal or record-level column in the data: {', '.join(private)}")
    emails = sum(bool(re.search(r"[\w.+-]+@[\w-]+\.\w", s)) for s in strings)
    if emails:
        bad.append(f"{emails} text value(s) in the data look like an email address")
    if public:
        pub = data.get("publication") or {}
        if not pub.get("rows") or not pub.get("rules"):
            bad.append("--public needs a 'publication' block with its rows and the rules applied")
        return bad, {"cells": 0, "small": 0, "text_addresses": sum(bool(re.search(ADDRESS, s)) for s in strings)}
    rows, dims, measures = cells.get("rows", []), data.get("dims", {}), data.get("measures", [])
    if not rows or not measures:
        bad.append("no cells or no measures")
        return bad, {}
    if len(rows) > cfg.get("max_cells", 20000):
        bad.append(f"{len(rows)} cells is more than max_cells: this looks like records, not aggregates")
    at = {c: i for i, c in enumerate(cols)}
    if any(len(r) != len(cols) for r in rows) or any(not isinstance(v, (int, float)) or v < 0 for r in rows for v in r):
        bad.append("a cell row has the wrong length, or a value that is not a number of zero or more")
        return bad, {}
    for d in dims:
        if d not in at or any(not (0 <= r[at[d]] < len(dims[d]["values"])) for r in rows):
            bad.append(f"dimension '{d}' is not a cell column, or a cell points outside its values")
            return bad, {}
    floor = data.get("view", {}).get("min_cell", 1)
    for m in measures:
        if m.get("n") not in at or (m["kind"] == "share" and m.get("k") not in at):
            bad.append(f"measure '{m.get('id')}' names a column that is not in the cells")
            return bad, {}
        if m["kind"] == "share" and any(r[at[m["k"]]] > r[at[m["n"]]] for r in rows):
            bad.append(f"measure '{m['id']}': a numerator is larger than its denominator")
            return bad, {}
    small = sum(any(0 < r[at[m["n"]]] < floor for m in measures) for r in rows)
    z, by_id, expect = Z.get(meta.get("interval_level", 95), Z[95]), {m["id"]: m for m in measures}, data.get("expect") or []
    if not {x.get("measure") for x in expect if not x.get("where")} >= set(by_id):
        bad.append("'expect' must hold the generator's own figure for every measure, for the whole dataset")
    for x in expect:
        m, where = by_id.get(x.get("measure")), x.get("where") or {}
        if m is None or any(d not in dims or v not in dims[d]["values"] for d, v in where.items()):
            bad.append(f"an 'expect' entry names an unknown measure, dimension or value: {x.get('measure')} {where}")
            continue
        keep = [r for r in rows if all(r[at[d]] == dims[d]["values"].index(v) for d, v in where.items())]
        n = sum(r[at[m["n"]]] for r in keep)
        got = dict(zip("e lo hi".split(), wilson(sum(r[at[m["k"]]] for r in keep), n, z)), n=n) if m["kind"] == "share" else {"e": n, "n": n}
        off = [k for k in ("e", "lo", "hi", "n") if x.get(k) is not None and k in got and abs(got[k] - x[k]) > 5e-5 * max(1, abs(x[k]))]
        if off:
            bad.append(f"the cells do not add up to the generator's figure for {m['id']} {where or '(all)'}: {', '.join(off)} differ")
    return bad, {"cells": len(rows), "small": small, "text_addresses": sum(bool(re.search(ADDRESS, s)) for s in strings)}


def check_page(parts, cfg):
    bad = []
    for part, what, rx in LOADS:
        hits = re.findall(rx, parts[part], re.I if part != "script" else 0)
        if hits:
            bad.append(f"{part}: {what} ({len(hits)}), for example: {str(hits[0])[:60]}")
    if not re.search(r"Content-Security-Policy[^>]*default-src 'none'", parts["template"]):
        bad.append("template: no content security policy with default-src 'none'")
    links = re.findall(r"<a\b[^>]*\bhref\s*=\s*[\"']?\s*" + ADDRESS, parts["template"] + parts["script"], re.I)
    if links and cfg.get("allow_links") is not True:
        bad.append(f"{len(links)} link(s) lead outside the file: write the address as text, or set \"allow_links\": true")
    for mark in ("/*__CSS__*/", "/*__JS__*/", "/*__DATA__*/null"):
        if parts["template"].count(mark) != 1:
            bad.append(f"template: the marker {mark} must appear exactly once")
    return bad, len(links)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--public", action="store_true")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    try:
        cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")) if a.config else {}
        parts = {k: (src / f).read_text(encoding="utf-8") for k, f in (("template", "template.html"), ("style", "style.css"), ("script", "app.js"))}
        data = json.loads((src / "data.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"could not run: {e}")
        sys.exit(2)
    where = out.resolve().parts
    if any(x == "data" and y == "raw" for x, y in zip(where, where[1:])):
        print("refusing to write inside data/raw/")
        sys.exit(2)
    bad, counts = check_data(data, cfg, a.public)
    page_bad, links = check_page(parts, cfg)
    bad += page_bad
    if a.public:
        data = {"meta": data.get("meta", {}), "publication": data.get("publication")}
    blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    page = parts["template"].replace("/*__CSS__*/", parts["style"]).replace("/*__JS__*/", parts["script"]).replace("/*__DATA__*/null", blob)
    target = out / f"{cfg.get('name', 'dashboard')}{'-public' if a.public else ''}.html"
    for b in bad:
        print(f"REFUSED: {b}")
    cells, small, size = counts.get("cells", 0), counts.get("small", 0), len(page.encode())
    stop_rule("build-refused", bool(bad), f"{len(bad)} problem(s): correct the generator or the page, never the check", {})
    stop_rule("small-cells", small > 0.2 * cells, f"{small} of {cells} cells fall below the minimum count, over 20%: use fewer or coarser dimensions", cfg)
    stop_rule("file-too-large", size > 5_000_000, f"the file would be {size / 1e6:.1f} MB, over 5 MB", cfg)
    bad = bad or STOPS
    if not bad and not a.check:
        out.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    verb = "refused" if bad else "check only, would build" if a.check else "built"
    print(f"{verb} {target.name}: {len(page.encode()) // 1024} KB, {counts.get('cells', 0)} cells, {counts.get('small', 0)} below the minimum count (shown as too few), "
          f"{links} outside links, {counts.get('text_addresses', 0)} addresses as text only, {len(bad)} problems")
    stop_here()


if __name__ == "__main__":
    stops_first(main)
