"""Checks a drafted data protection impact assessment folder. Read-only.

    python check_dpia.py --in governance/privacy-impact/<system>

Reads sources.csv, inventory.csv, flows.csv, risks.csv, dpia.md and, if present, matrix.json. Prints one line per
blocker, then counts. A blocker is anything that stops the assessment being signed: a value no one stated
(GAP), a special-category item with no condition, a stated_by that is a stand-in or a file,
a controller with no sharing agreement, a transfer abroad with no safeguard, a rating that does not
follow the matrix, a high residual risk (the regulator question), an email or phone shape in a file.
Exit 0 no blockers, 1 blockers found, 2 could not run.
"""
import argparse, csv, json, pathlib, re, sys

COLS = {
    "sources.csv": "id,source,what,owner,dated",
    "inventory.csv": "item,whose,category,children,source_ids,purpose,lawful_basis,condition,stated_by,retention,stored_in,notes",
    "flows.csv": "flow,items,from,to,recipient_role,country,safeguard,contract,source_ids",
    "risks.csv": "risk,people,harm,likelihood,severity,rating,measures,residual_likelihood,residual_severity,residual_rating,owner",
}
MATRIX = {"likelihood": ["remote", "possible", "probable"], "severity": ["minimal", "significant", "severe"],
          "bands": {"low": [1, 2], "medium": [3, 4], "high": [6, 9]}}
ROLES = {"internal", "processor", "controller", "joint"}
SHAPES = {"email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "phone": re.compile(r"(?<![\w-])\+?\d[\d ()-]{8,}\d(?![\w-])")}
ISO = re.compile(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?(?:Z|[+-]\d{2}:?\d{2})?")   # dates and times, not phones
STANDIN = re.compile(r"(?<![\w-])(STAND-IN|TEST)(?![\w-])")   # decisions.md is free text: a name in capitals
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
FILE = re.compile(r"[/\\]|\.(csv|md|json|xlsx?|docx?|pdf|txt)\b", re.I)


def gap(v):
    return v.strip().upper() in ("", "GAP") or v.strip().upper().startswith("GAP:")


def read(folder, name, problems):
    p = folder / name
    if not p.is_file():
        problems.append(f"{name}: missing"); return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        want = COLS[name].split(",")
        if (r.fieldnames or []) != want:
            problems.append(f"{name}: columns are {','.join(r.fieldnames or [])}; expected {COLS[name]}"); return []
        return [{k: (v or "").strip() for k, v in row.items()} for row in r]


def band(score, bands):
    return next((b for b, (lo, hi) in bands.items() if lo <= score <= hi), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True)
    a = ap.parse_args()
    folder = pathlib.Path(a.folder)
    if not folder.is_dir():
        print(f"cannot run: {folder} is not a folder"); sys.exit(2)
    m = MATRIX
    if (folder / "matrix.json").is_file():
        try: m = json.loads((folder / "matrix.json").read_text(encoding="utf-8"))
        except ValueError as e: print(f"cannot run: matrix.json does not parse ({e})"); sys.exit(2)
    lik = {w: i + 1 for i, w in enumerate(m["likelihood"])}
    sev = {w: i + 1 for i, w in enumerate(m["severity"])}
    blockers, gaps = [], {}

    def gapped(kind, where):
        gaps[kind] = gaps.get(kind, 0) + 1
        blockers.append(f"{where}: {kind} not stated (GAP)")

    sources = read(folder, "sources.csv", blockers)
    ids = {s["id"] for s in sources}
    inv = read(folder, "inventory.csv", blockers)
    flows = read(folder, "flows.csv", blockers)
    risks = read(folder, "risks.csv", blockers)

    def cites(row, where):
        for sid in filter(None, re.split(r"[;, ]+", row.get("source_ids", ""))):
            if sid not in ids: blockers.append(f"{where}: cites {sid}, which is not in sources.csv")

    items, seen = set(), set()
    for r in inv:
        w = f"inventory {r['item']}"
        if r["item"] in seen: blockers.append(f"{w}: listed twice")
        seen.add(r["item"]); items.add(r["item"])
        if r["category"] not in ("ordinary", "special", "criminal"): blockers.append(f"{w}: category '{r['category']}' is not ordinary, special or criminal")
        if r["children"] not in ("yes", "no"): blockers.append(f"{w}: children is '{r['children']}', not yes or no")
        if gap(r["whose"]): gapped("whose data", w)
        if gap(r["purpose"]): gapped("purpose", w)
        if gap(r["lawful_basis"]): gapped("lawful basis", w)
        elif gap(r["stated_by"]): blockers.append(f"{w}: a lawful basis with no stated_by: who said it?")
        elif STAND_IN.search(r["stated_by"]): blockers.append(f"{w}: stated_by is a stand-in, not a person")
        elif FILE.search(r["stated_by"]): blockers.append(f"{w}: stated_by is a file, not a named person")
        if r["category"] in ("special", "criminal") and gap(r["condition"]): gapped("special-category or criminal condition", w)
        if gap(r["retention"]): gapped("retention", w)
        cites(r, w)
    for r in flows:
        w = f"flow {r['flow']}"
        for it in filter(None, (x.strip() for x in r["items"].split(";"))):
            if it not in items: blockers.append(f"{w}: item '{it}' is not in inventory.csv")
        if r["recipient_role"] not in ROLES: blockers.append(f"{w}: recipient_role '{r['recipient_role']}' is not one of {', '.join(sorted(ROLES))}")
        if r["recipient_role"] == "processor" and gap(r["contract"]): gapped("processor contract", w)
        if r["recipient_role"] in ("controller", "joint") and gap(r["contract"]): gapped("sharing agreement", w)
        if gap(r["country"]): gapped("country", w)
        elif r["country"].lower() != "home" and gap(r["safeguard"]): gapped("transfer safeguard", w)
        cites(r, w)
    residual = {}
    for r in risks:
        w = f"risk {r['risk']}"
        pair = []
        for lk, sk, rk in (("likelihood", "severity", "rating"), ("residual_likelihood", "residual_severity", "residual_rating")):
            if r[lk] not in lik or r[sk] not in sev:
                blockers.append(f"{w}: {lk} '{r[lk]}' or {sk} '{r[sk]}' is not on the scale"); pair.append(None); continue
            score = lik[r[lk]] * sev[r[sk]]
            want = band(score, m["bands"])
            if r[rk] != want: blockers.append(f"{w}: {rk} is '{r[rk]}' but {r[lk]} x {r[sk]} = {score} is '{want}'")
            pair.append(score)
        if None not in pair and pair[1] > pair[0]: blockers.append(f"{w}: residual is higher than before the measures")
        if gap(r["owner"]): gapped("risk owner", w)
        residual[r["residual_rating"]] = residual.get(r["residual_rating"], 0) + 1
        if r["residual_rating"] == "high": blockers.append(f"{w}: high residual risk; the regulator must be consulted before processing starts, unless a person reduces it")
    dpia = folder / "dpia.md"
    text = dpia.read_text(encoding="utf-8") if dpia.is_file() else ""
    if not text: blockers.append("dpia.md: missing")
    elif "not legal advice" not in text.lower(): blockers.append("dpia.md: no 'Not legal advice' line")
    for p in sorted(folder.glob("*")):
        if p.suffix in (".csv", ".md"):
            t = p.read_text(encoding="utf-8", errors="replace")
            if p.name == "decisions.md" and STANDIN.search(t):
                blockers.append(f"{p.name}: records STAND-IN or TEST as a person; a yes needs a real name")
            signoff = t.split("## Sign-off", 1)[1] if p.name == "dpia.md" and "## Sign-off" in t else ""
            if any(STAND_IN.search(cells[1]) for cells in re.findall(r"(?m)^\|([^|\n]*)\|([^|\n]*)\|", signoff)):
                blockers.append(f"{p.name}: the sign-off names a test or stand-in; a yes needs a real name")
            t = ISO.sub(" ", t)
            for kind, rx in SHAPES.items():
                n = sum(1 for x in rx.findall(t) if kind == "email" or len(re.sub(r"\D", "", x)) >= 10)
                if n: blockers.append(f"{p.name}: {n} {kind} shape(s); no personal values belong here")
    for b in blockers: print(b)
    print(f"items {len(inv)} (special {sum(r['category'] == 'special' for r in inv)}, criminal {sum(r['category'] == 'criminal' for r in inv)}, children {sum(r['children'] == 'yes' for r in inv)})")
    print(f"flows {len(flows)} (abroad {sum(r['country'].lower() not in ('home', '', 'gap') for r in flows)}), risks {len(risks)} residual " + ", ".join(f"{k or 'blank'} {v}" for k, v in sorted(residual.items())))
    print("gaps " + (", ".join(f"{k} {v}" for k, v in sorted(gaps.items())) or "0"))
    print(f"{len(blockers)} blockers")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
