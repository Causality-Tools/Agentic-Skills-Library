#!/usr/bin/env python3
"""Print the catalogue section of README.md from the skills' own front matter, so the two cannot drift.

    python3 -I tests/make_readme.py            # prints the catalogue as Markdown
    python3 -I tests/make_readme.py --write    # replaces the text between the catalogue markers in README.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
def order() -> list[str]:
    """The category list, from its one home in CONVENTIONS.md."""
    t = (ROOT / "CONVENTIONS.md").read_text(encoding="utf-8")
    block = t[t.index("<!-- categories:start -->"):t.index("<!-- categories:end -->")]
    return re.findall(r"^\s*- `([^`]+)`", block, re.M)


ORDER = order()
START, END = "<!-- catalogue:start -->", "<!-- catalogue:end -->"


def front(text: str) -> dict[str, str]:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out: dict[str, str] = {}
    for line in (m.group(1) if m else "").splitlines():
        k = re.match(r"\s*([a-z]+):\s*(.*)$", line)
        if k:
            out[k.group(1)] = k.group(2).strip().strip('"')
    return out


def catalogue() -> str:
    by: dict[str, list[tuple[str, str, int, int]]] = {c: [] for c in ORDER}
    for d in sorted((ROOT / "skills").iterdir()):
        f = d / "SKILL.md"
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        fm = front(text)
        answers = re.search(r"^Answers:\s*\*\*(.+?)\*\*", text, re.M | re.S)  # the question may wrap
        scripts = len(list((d / "scripts").glob("*.py"))) if (d / "scripts").is_dir() else 0
        by.setdefault(fm.get("category", "?"), []).append(
            (d.name, " ".join(answers.group(1).split()) if answers else "", scripts, len(text.encode()))
        )
    lines: list[str] = []
    for cat, rows in by.items():
        if not rows:
            continue
        lines += [f"### {cat}", "", "| Skill | Answers | Scripts |", "| --- | --- | --- |"]
        lines += [f"| [`{n}`](skills/{n}/SKILL.md) | {a} | {s or ''} |" for n, a, s, _ in rows]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    cat = catalogue()
    if "--write" in sys.argv:
        p = ROOT / "README.md"
        t = p.read_text(encoding="utf-8")
        a, b = t.index(START) + len(START), t.index(END)
        p.write_text(t[:a] + "\n" + cat + t[b:], encoding="utf-8")
        print("README.md catalogue rewritten")
    else:
        print(cat)
