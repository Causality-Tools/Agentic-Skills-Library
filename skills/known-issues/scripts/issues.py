#!/usr/bin/env python3
"""Counts a product's known faults, from Markdown tables. Reads only.

    python3 -I scripts/issues.py --in <page or folder> ...              how many are open, by how bad, and rows to put right
                                 --backlog <wiki folder>                the same for each epic, beside how much of it is built
                                 --list Harm                            the open ones of one kind; or of one story or epic, by its number or name
                                 --prefix BUG                           only rows with these letters, when a page has other tables

A fault is a table row that starts with its number, such as BUG-012. How bad it is comes from the column headed How bad, Level,
Severity or Priority. Its state comes from the column headed State or Status: Open, or empty, is open. With no such column, a
row is open when its last cell starts with Open, or when it is under a heading that says Open. Its story is any story's number in
the row; the first in the column headed Story counts, if there is one. The epics are read by the wiki-backlog skill, beside this one.
Not checked: whether a fault is real, how bad it truly is, or whether it was mended.
Exit 0 counted; 1 some rows are to be put right; 2 could not run.
"""
import argparse, importlib.util, re, sys
from collections import Counter
from pathlib import Path

NUM = r"[A-Z][A-Z0-9]{0,9}-[0-9]{1,6}"
ROW = re.compile(rf"^[*_~`\[]*({NUM})\b")
OPEN = re.compile(r"[*_]*(open|new|to do|reopened|in progress)\b", re.I)
ORDER = ("harm", "critical", "blocker", "serious", "high", "major", "wrong", "medium", "rough", "minor", "low", "small", "test")
HEADS = {"level": r"how bad|level|severity|priority", "state": r"state|status", "story": r"story|stories"}


def stop(why): print(f"could not run: {why}"); sys.exit(2)
def bare(cell): return re.sub(r"[*_`]", "", cell).strip()
def natural(n): return (re.sub(r"\d+$", "", n), int(re.search(r"\d+$", n)[0]))
def weight(level): return next((i for i, w in enumerate(ORDER) if level.lower().startswith(w)), len(ORDER))


def rows_in(text, page):
    """Every fault on a page, in the order written. A row in a code block or a comment is an example."""
    text = re.sub(r"<!--[\s\S]*?-->", lambda m: re.sub(r"[^\n]", "", m[0]), re.sub(r"\r\n?", "\n", text))
    lines, fence, head, under, before = text.split("\n"), False, {}, "", None
    for i, line in enumerate(lines):
        if re.match(r"\s{0,3}(```|~~~)", line): fence = not fence; continue
        if fence: continue
        if re.match(r"#{1,6}\s", line): under = line
        elif re.match(r"(=+|-{3,})\s*$", line) and i and lines[i - 1].strip() and "|" not in lines[i - 1]: under = lines[i - 1]
        if not line.lstrip().startswith("|"): head = {}; before = None; continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", re.sub(r"^\s*\||\|\s*$", "", line))]
        if all(re.fullmatch(r":?-+:?", c) for c in cells) and before:
            head = {k: next((n for n, c in enumerate(before) if re.fullmatch(p, bare(c), re.I)), None) for k, p in HEADS.items()}
        before = cells
        m = ROW.match(cells[0])
        if not m or len(cells) < 2: continue
        at = lambda k: cells[head[k]] if head.get(k) is not None and head[k] < len(cells) else None
        state = at("state")
        is_open = (not bare(state) or bool(OPEN.match(state))) if state is not None else bool(OPEN.match(cells[-1])) or bool(re.search(r"\bopen\b", under, re.I))
        first = [n for n in re.findall(rf"\b{NUM}\b", at("story") or "")]
        yield dict(id=m[1], level=bare(at("level") or ""), open=is_open, page=page, line=i + 1, named=at("story"),
                   numbers=first + [n for n in re.findall(rf"\b{NUM}\b", " ".join(cells[1:])) if n not in first], says=bare(re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", next((c for n, c in enumerate(cells) if n and n not in head.values()), ""))))


def backlog(folder):
    """The stories, where each stands and the epics, as wiki-backlog reads them."""
    script = Path(__file__).resolve().parents[2] / "wiki-backlog/scripts/check_backlog.py"
    if not script.is_file(): stop("--backlog needs the wiki-backlog skill beside this one")
    spec = importlib.util.spec_from_file_location("check_backlog", script); it = importlib.util.module_from_spec(spec); sys.dont_write_bytecode = True; spec.loader.exec_module(it)
    mine = it.read(it.load(folder))
    (all_, _, _, _, groups), also = it.across(folder, mine) if hasattr(it, "across") else (mine, [])
    if not all_: stop(f"no story could be read in {folder}: check it with the wiki-backlog skill")
    return all_, {n: it.stands(s, all_)[0] for n, s in all_.items()}, groups, also


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="pages", type=Path, nargs="+", required=True); ap.add_argument("--backlog", type=Path)
    ap.add_argument("--list"); ap.add_argument("--prefix", nargs="+")
    a = ap.parse_args()
    files = [f for p in a.pages for f in (sorted(p.rglob("*.md")) if p.is_dir() else [p])]
    if not files or not all(f.is_file() for f in files): stop("there is no such page")
    all_, where, groups, also = backlog(a.backlog) if a.backlog else ({}, {}, [], [])
    found, bad = {}, []
    for f in files:
        for r in rows_in(f.read_text(encoding="utf-8", errors="replace"), f.name):
            if r["id"] in all_ or a.prefix and r["id"].split("-")[0] not in a.prefix: continue
            if r["id"] in found: bad.append(f"{r['id']} is on two rows: {found[r['id']]['page']} line {found[r['id']]['line']}, and {r['page']} line {r['line']}")
            else: found[r["id"]] = r
    if not found: stop("no fault was found: one is a table row that starts with its number, such as | BUG-012 |")
    own = {n.split("-")[0] for n in found}
    for r in found.values():
        r["stories"] = [n for n in r["numbers"] if (n in all_ if all_ else n.split("-")[0] not in own)]
        r["story"] = next(iter(r["stories"]), None)
    waiting = sorted((r for r in found.values() if r["open"]), key=lambda r: (weight(r["level"]), natural(r["id"])))
    def top(at):
        while at is not None and groups[at][2] is not None: at = groups[at][2]
        return at
    epic = lambda r: top(all_[r["story"]]["group"]) if r["story"] in all_ else next((i for i, g in enumerate(groups) if g[2] is None and r["named"] and bare(r["named"]).lower() == g[1].lower()), None)
    kinds = lambda rs: ", ".join(f"{n} {k or 'not said'}" for k, n in sorted(Counter(r["level"] for r in rs).items(), key=lambda c: weight(c[0])))
    if a.list:
        want = a.list.lower()
        those = [r for r in waiting if want in (r["level"].lower(), (r["story"] or "").lower()) or groups and epic(r) is not None and groups[epic(r)][1].lower() == want]
        for r in those: print(f"{r['id']} | {r['level'] or 'not said'} | {r['story'] or 'no story'} | {r['says'][:160]} ({r['page']}, line {r['line']})")
        print(f"{len(those)} open"); return 0
    print(f"{len(found)} faults, {len(waiting)} open" + (f": {kinds(waiting)}" if waiting else ""))
    if groups:
        for i, (_, name, within) in enumerate(groups):
            if within is not None: continue
            those = [n for n, s in all_.items() if top(s["group"]) == i]; built = [n for n in those if where[n] in ("Done", "In test")]
            mine = [r for r in waiting if epic(r) == i]
            if those: print(f"{name}: {len(built)} of {len(those)} built, {len(mine)} open" + (f" ({kinds(mine)})" if mine else "") + (" - every story is built" if len(built) == len(those) else ""))
        loose = [r for r in waiting if epic(r) is None]
        if loose: print(f"In no epic: {len(loose)} open ({kinds(loose)})")
        if also: print(f"With stories on {', '.join(also)} that the wiki's folder does not have yet")
    bad += [f"{r['id']} does not say how bad it is" for r in waiting if not r["level"]] + [f"{r['id']} names no story" for r in waiting if not r["story"] and not (groups and epic(r) is not None)]
    for b in bad: print(f"WRONG {b}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
