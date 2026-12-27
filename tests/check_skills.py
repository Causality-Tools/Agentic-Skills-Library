"""Checks every skill in skills/ against CONVENTIONS.md. Run: python3 -I tests/check_skills.py [skill ...]

Prints one line per problem and a count; exit 1 if any skill fails.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
def categories():
    """The one home of the category list: the marked block in CONVENTIONS.md."""
    t = (ROOT / "CONVENTIONS.md").read_text(encoding="utf-8")
    block = t[t.index("<!-- categories:start -->"):t.index("<!-- categories:end -->")]
    return re.findall(r"^\s*- `([^`]+)`", block, re.M)


CATEGORIES = categories()
SECTIONS = ["## When to use", "## Needs", "## Steps", "## Outputs", "## Rules", "## Flag and go on", "## Next"]
# Field words from the sources that a general-purpose skill must not carry (origin lines are exempt).
FIELD = r"\b(outbreak|epidemi\w*|linelist|line list|pathogen|infect\w*|vaccin\w*|sitrep|case fatality|cfr|serosurvey|incubation|go\.data|hackathon|scenario [ab])\b"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def front(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---": return None, text
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if end is None: return None, text
    out, parent = {}, None
    for l in lines[1:end]:
        m = re.match(r"^(\s*)([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", l)
        if not m: continue
        ind, key, val = m.groups(); val = val.strip()
        if ind and parent: out[f"{parent}.{key}"] = val.strip("\"'")
        else:
            parent = key if not val else None
            out[key] = val.strip("\"'")
    return out, "\n".join(lines[end + 1:])


def check(d):
    bad, f = [], d / "SKILL.md"
    if not f.is_file(): return ["no SKILL.md"]
    text = f.read_text(encoding="utf-8")
    fm, body = front(text)
    if fm is None: return ["no front matter"]
    if fm.get("name") != d.name: bad.append(f"name '{fm.get('name')}' is not the folder name")
    if not ID.match(d.name): bad.append("folder name is not lowercase letters, digits and hyphens")
    desc = fm.get("description", "")
    if not desc: bad.append("no description")
    if "Use when" not in desc: bad.append("description has no 'Use when'")
    if len(desc) > 600: bad.append(f"description is {len(desc)} characters (limit 600)")
    if ": " in desc: bad.append("description has a colon followed by a space")
    if fm.get("metadata.category") not in CATEGORIES: bad.append(f"category '{fm.get('metadata.category')}' is not one of the {len(CATEGORIES)} in CONVENTIONS")
    if not fm.get("metadata.origin"): bad.append("no metadata.origin")
    if not fm.get("metadata.version"): bad.append("no metadata.version")
    size = len(text.encode())
    if size > 8448: bad.append(f"SKILL.md is {size} bytes (limit 8448)")
    if "\nAnswers: **" not in body: bad.append("no 'Answers:' line")
    at = -1
    for s in SECTIONS:
        i = body.find("\n" + s)
        if i < 0: bad.append(f"missing section '{s}'")
        elif i < at: bad.append(f"section '{s}' is out of order")
        at = max(at, i)
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.suffix not in (".md", ".py", ".json", ".txt", ".html", ".css", ".js", ".csv"): continue
        t = p.read_text(encoding="utf-8", errors="replace")
        if p.name == "SKILL.md": t = re.sub(r"(?m)^\s*origin:.*$", "", t)
        for m in set(x.group(0).lower() for x in re.finditer(FIELD, t, re.I)): bad.append(f"{p.relative_to(d)}: field word '{m}'")
        if p.parent.name == "references" and len(t.encode()) > 10240: bad.append(f"{p.relative_to(d)} is over 10 KB")
        if re.search(r"/Users/|@(?!example\.com)[a-z0-9-]+\.(com|org|int|uk)\b", t): bad.append(f"{p.relative_to(d)}: a home path or a real-looking address")
    for ref in re.findall(r"\((references/[^)#]+|scripts/[^)#]+)\)", body):
        if not (d / ref).exists(): bad.append(f"links to {ref}, which is not there")
    return bad


def main():
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()) if (ROOT / "skills").is_dir() else []
    if sys.argv[1:]: skills = [p for p in skills if p.name in sys.argv[1:]]
    failed = 0
    for d in skills:
        bad = check(d)
        failed += bool(bad)
        print(f"{'FAIL' if bad else 'ok  '} {d.name}" + "".join(f"\n       - {b}" for b in bad))
    if not sys.argv[1:]:
        for rel in ("skills/skill-author/references/house-rules.md", "skills/skill-author/assets/SKILL-template.md",
                    "skills/skill-review/scripts/check_skill.py"):
            f = ROOT / rel
            t = re.sub(r"\s+", " ", f.read_text(encoding="utf-8")) if f.is_file() else ""
            missing = [c for c in CATEGORIES if c not in t]
            if missing:
                failed += 1
                print(f"FAIL {rel}\n       - its copy of the category list lacks: {', '.join(missing)}")
    print(f"{len(skills)} skills, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
