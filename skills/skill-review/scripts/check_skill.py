"""Checks one skill folder, or every skill in a folder, against the house rules for skills. Reads only.

Run: python scripts/check_skill.py --in <skills folder or one skill> [--config <file>] [--out <folder>] [skill ...]

Prints one line per skill, then its problems (which fail it) and notes (which do not). With --out it also
writes skill_check.csv (skill, level, problem). Exit 0 all pass, 1 a skill fails, 2 could not run.

--config is a JSON file; every key is optional:
  categories     allowed metadata.category values ([] = any)
  sections       the '## ' headings a body must hold, in order
  forbid         words or regular expressions no file in a skill may contain (matched as whole words,
                 any case); the 'origin' line of SKILL.md is exempt. Empty by default.
  known          names of skills that exist outside this folder, so hand-offs to them are not noted
  max_skill_bytes, max_reference_bytes, max_description   size limits
"""
import argparse, csv, json, pathlib, re, sys

DEFAULTS = {
    "categories": ["AI Transformation", "Plan & organise", "Explore & profile", "Structure & model", "Validate", "Clean",
                   "Protect privacy", "Analyse", "Review & assure", "Report & publish", "Delivery",
                   "Docs & diagrams", "Bids & proposals", "Marketing", "Research & discovery",
                   "Governance & risk", "Operate & support", "Business analysis & reporting",
                   "Authoring skills"],
    "sections": ["## When to use", "## Needs", "## Steps", "## Outputs", "## Rules", "## Flag and go on", "## Next"],
    "forbid": [], "known": [],
    "max_skill_bytes": 8448, "max_reference_bytes": 10240, "max_description": 600,
}
TEXT = (".md", ".py", ".json", ".txt", ".html", ".css", ".js", ".csv")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
# A home folder path, or an address at a real-looking domain. Built from pieces so this file passes its own check.
PRIVATE = re.compile("/" + "Users" + "/|@(?!example\\.com)[a-z0-9-]+\\.(com|org|int|uk)\\b")


def front(text):
    """(front matter as a flat dict with 'parent.child' keys, body), or (None, text) when there is none."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if end is None:
        return None, text
    out, parent = {}, None
    for l in lines[1:end]:
        m = re.match(r"^(\s*)([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", l)
        if not m:
            continue
        ind, key, val = m.groups()
        val = val.strip()
        if ind and parent:
            out[f"{parent}.{key}"] = val.strip("\"'")
        else:
            parent = key if not val else None
            out[key] = val.strip("\"'")
    return out, "\n".join(lines[end + 1:])


def check(d, cfg):
    """(problems, notes) for the skill folder d."""
    bad, notes, f = [], [], d / "SKILL.md"
    if not f.is_file():
        return ["no SKILL.md"], notes
    text = f.read_text(encoding="utf-8")
    fm, body = front(text)
    if fm is None:
        return ["no front matter"], notes
    if fm.get("name") != d.name:
        bad.append(f"name '{fm.get('name')}' is not the folder name")
    if not ID.match(d.name):
        bad.append("folder name is not lowercase letters, digits and hyphens")
    desc = fm.get("description", "")
    if not desc:
        bad.append("no description")
    if "Use when" not in desc:
        bad.append("description has no 'Use when'")
    if len(desc) > cfg["max_description"]:
        bad.append(f"description is {len(desc)} characters (limit {cfg['max_description']})")
    if ": " in desc:
        bad.append("description has a colon followed by a space")
    if cfg["categories"] and fm.get("metadata.category") not in cfg["categories"]:
        bad.append(f"category '{fm.get('metadata.category')}' is not one of the {len(cfg['categories'])}")
    if not fm.get("metadata.origin"):
        bad.append("no metadata.origin")
    if not fm.get("metadata.version"):
        bad.append("no metadata.version")
    size = len(text.encode())
    if size > cfg["max_skill_bytes"]:
        bad.append(f"SKILL.md is {size} bytes (limit {cfg['max_skill_bytes']})")
    if "\nAnswers: **" not in body:
        bad.append("no 'Answers:' line")
    at = -1
    for s in cfg["sections"]:
        i = body.find("\n" + s)
        if i < 0:
            bad.append(f"missing section '{s}'")
        elif i < at:
            bad.append(f"section '{s}' is out of order")
        at = max(at, i)
    forbid = re.compile(r"\b(" + "|".join(cfg["forbid"]) + r")\b", re.I) if cfg["forbid"] else None
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.suffix not in TEXT:
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(d)
        if p.name == "SKILL.md":
            t = re.sub(r"(?m)^\s*origin:.*$", "", t)
        if forbid:
            for w in sorted(set(x.group(0).lower() for x in forbid.finditer(t))):
                bad.append(f"{rel}: forbidden word '{w}'")
        if p.parent.name == "references" and len(t.encode()) > cfg["max_reference_bytes"]:
            bad.append(f"{rel} is over {cfg['max_reference_bytes'] // 1024} KB")
        if PRIVATE.search(t):
            bad.append(f"{rel}: a home path or a real-looking address")
        if p.suffix == ".py" and t.count("\n") > 250:
            notes.append(f"{rel} is {t.count(chr(10))} lines (aim: under 250)")
    for ref in re.findall(r"\((references/[^)#]+|scripts/[^)#]+)\)", body):
        if not (d / ref).exists():
            bad.append(f"links to {ref}, which is not there")
    # Notes: worth a look, but a judgement, so they never fail a skill.
    for ref in sorted(set(re.findall(r"`((?:scripts|references|assets)/[A-Za-z0-9_./-]+)`", body))):
        if not (d / ref).exists():
            notes.append(f"names {ref}, which is not there")
    stop = re.search(r"\n## Flag and go on\n(.*?)(?=\n## |\Z)", body, re.S)
    if stop and not re.search(r"\d", stop.group(1)):
        notes.append("'Flag and go on' holds no number")
    others = {p.name for p in d.parent.iterdir() if p.is_dir()} | set(cfg["known"])
    handover = desc + "".join(m.group(1) for h in ("When to use", "Next") for m in re.finditer(rf"\n## {h}\n(.*?)(?=\n## |\Z)", body, re.S))
    for n in sorted(set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", handover)) - others):
        notes.append(f"hands over to `{n}`, which is not beside this skill")
    if size < 2048:
        notes.append(f"SKILL.md is only {size} bytes: are the steps all there?")
    return bad, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of skills, or one skill folder")
    ap.add_argument("--config", help="JSON file of rules (see above)")
    ap.add_argument("--out", help="folder for skill_check.csv")
    ap.add_argument("--check", action="store_true", help="accepted for uniformity: this script never changes anything")
    ap.add_argument("skills", nargs="*", help="only these skills")
    a = ap.parse_args()
    cfg = dict(DEFAULTS)
    try:
        if a.config:
            cfg.update(json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")))
        for w in cfg["forbid"]:
            re.compile(w)
    except (OSError, ValueError, re.error) as e:
        print(f"cannot use config {a.config}: {e}")
        sys.exit(2)
    root = pathlib.Path(a.src)
    if not root.is_dir():
        print(f"not a folder: {root}")
        sys.exit(2)
    dirs = [root] if (root / "SKILL.md").is_file() else sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    if a.skills:
        dirs = [p for p in dirs if p.name in a.skills]
    if not dirs:
        print(f"no skill folders in {root}")
        sys.exit(2)
    rows, failed, noted = [], 0, 0
    for d in dirs:
        bad, notes = check(d, cfg)
        failed += bool(bad)
        noted += len(notes)
        print(f"{'FAIL' if bad else 'ok  '} {d.name}" + "".join(f"\n       - {b}" for b in bad) + "".join(f"\n       . note: {n}" for n in notes))
        rows += [(d.name, "problem", b) for b in bad] + [(d.name, "note", n) for n in notes]
    if a.out:
        out = pathlib.Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "skill_check.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["skill", "level", "problem"])
            w.writerows(rows)
    print(f"{len(dirs)} skills, {failed} FAIL, {noted} notes")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
