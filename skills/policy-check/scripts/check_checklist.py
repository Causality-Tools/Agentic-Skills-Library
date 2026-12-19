#!/usr/bin/env python3
"""Checks a policy check's checklist against the policy and the material it quotes. Read-only but for --record.

    python3 -I scripts/check_checklist.py --in governance/policy-checks/<check> [--record --policy <file>] [--on YYYY-MM-DD]

--in      the check's folder: sources/, text/ (plain-text copies), sources.csv, checklist.csv
--record  the only write: adds each file in sources/ and text/ not yet in sources.csv, with its SHA-256, size,
          the date (--on, default today) and its role: policy for the file named by --policy (and its plain-text
          copy), subject for the rest. A person may change a role to evidence. Lines already there are kept.

Without --record it reports: a recorded file changed or gone, a file not recorded; every numbered clause in the
policy (a line opening with a number like 2.1) with no row; a clause whose words, outside any [bracketed subject],
are not in the policy in that order; a status or
basis not in the lists; met from silence; met or partly with no quote, or no file in where; a quote not found in
the file named in where; evidence taken from the policy itself; not-met or n/a with no reason; a gap with no owner
(an owner written "to be named by <role>" is accepted, and counted). A sign-off in report.md naming a stand-in
or test signer (STAND-IN or TEST) stops the run: STOP stand-in-signer.
Quotes are matched after joining white space and straightening quote marks and dashes; nothing else is forgiven.
It prints ids and refs, never quoted text. Standard library only. Exit 0 no blockers, 1 blockers, 2 could not run.
"""
import argparse, csv, datetime as dt, hashlib, re, sys
from pathlib import Path

COLUMNS = ["id", "ref", "strength", "clause", "status", "basis", "evidence", "where", "reason", "owner"]
SOURCES = ["file", "role", "sha256", "bytes", "received_on"]
STRENGTHS, ROLES = ["must", "should", "may", "scope"], ["policy", "subject", "evidence"]
BASIS = {"met": ["evidence"], "partly": ["evidence"], "not-met": ["contradicted", "silent", "evidence"], "n/a": ["out-of-scope", "scope", "not-used"]}
TEXT = (".md", ".txt", ".csv")
STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
REF = re.compile(r"^\s*(?:[#>*-]+\s*)?\**([0-9]+(?:\.[0-9]+)+)[.)]?\**\s", re.M)


def fail(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def flat(text):
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text.replace("\u2013", "-").replace("\u2014", "-")).strip()


def in_order(clause, policy):
    """The clause's words outside [brackets], each run of 3 words or more, found in the policy, in order."""
    at = 0
    for part in (flat(x) for x in re.split(r"\[[^\]]*\]", clause)):
        if not part: continue
        if len(part.split()) < 3: return False
        i = policy.find(part, at)
        if i < 0: return False
        at = i + len(part)
    return at > 0


def files(folder):
    return sorted(p for sub in ("sources", "text") if (folder / sub).is_dir() for p in (folder / sub).rglob("*") if p.is_file())


def read_csv(path, columns):
    with open(path, newline="", encoding="utf-8-sig") as f: rows = list(csv.reader(f))
    if not rows or [c.strip() for c in rows[0]] != columns:
        fail(f"{path.name} must have exactly these columns, in this order: {','.join(columns)}")
    return [dict(zip(columns, [c.strip() for c in r] + [""] * len(columns))) for r in rows[1:] if any(c.strip() for c in r)]


def record(folder, policy, on):
    path = folder / "sources.csv"
    rows = read_csv(path, SOURCES) if path.is_file() else []
    known, added = {r["file"] for r in rows}, 0
    for p in files(folder):
        rel = p.relative_to(folder).as_posix()
        if rel in known: continue
        role = "policy" if policy and p.stem == Path(policy).stem else "subject"
        rows.append(dict(file=rel, role=role, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=str(p.stat().st_size), received_on=on))
        added += 1
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SOURCES, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print(f"recorded {added} new file(s); {len(rows)} in sources.csv; policy files: {sum(r['role'] == 'policy' for r in rows)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--record", action="store_true")
    ap.add_argument("--policy"); ap.add_argument("--on")
    a = ap.parse_args()
    folder = Path(a.folder)
    if not (folder / "sources").is_dir(): fail(f"{folder / 'sources'} is not there")
    on = a.on or dt.date.today().isoformat()
    if a.record:
        if not a.policy: fail("--record needs --policy <file name>")
        return record(folder, a.policy, on)
    if not (folder / "sources.csv").is_file(): fail("sources.csv is not there: run with --record --policy <file> first")
    if not (folder / "checklist.csv").is_file(): fail("checklist.csv is not there")
    report = folder / "report.md"
    signed = re.findall(r"(?m)^Signed by:(.*)$", report.read_text(encoding="utf-8")) if report.is_file() else []
    if any(STAND_IN.search(s.split(",")[0]) for s in signed):   # the name, before the role
        print("STOP stand-in-signer: report.md's sign-off is a stand-in or test approval; only a real signer's words go there")
        sys.exit(1)
    sources, rows = read_csv(folder / "sources.csv", SOURCES), read_csv(folder / "checklist.csv", COLUMNS)
    found = []
    add = lambda severity, where, what: found.append((severity, where, what))
    role, text = {}, {}
    for s in sources:
        p = folder / s["file"]
        if s["role"] not in ROLES: add("blocker", s["file"], f"role must be one of: {', '.join(ROLES)}")
        if not p.is_file(): add("blocker", s["file"], "recorded in sources.csv but gone"); continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]: add("blocker", s["file"], "changed since it was recorded")
        role[p.name] = s["role"]
        if p.suffix.lower() in TEXT: text[p.name] = flat(p.read_text(encoding="utf-8", errors="replace"))
    for p in files(folder):
        if p.relative_to(folder).as_posix() not in {s["file"] for s in sources}: add("major", p.name, "a file not recorded in sources.csv")
    policy = " ".join(t for n, t in text.items() if role.get(n) == "policy")
    if not policy: fail("no plain-text policy file is recorded: give the policy, or a plain-text copy in text/, the role policy")
    raw_policy = "\n".join((folder / s["file"]).read_text(encoding="utf-8", errors="replace") for s in sources
                           if s["role"] == "policy" and (folder / s["file"]).suffix.lower() in TEXT and (folder / s["file"]).is_file())
    seen_ids, refs = set(), {re.sub(r"[a-z]+$", "", r["ref"]) for r in rows}
    for ref in dict.fromkeys(REF.findall(raw_policy)):
        if ref not in refs: add("blocker", ref, "a numbered clause in the policy with no row in the checklist")
    for n, r in enumerate(rows, 2):
        at = f"{r['id'] or 'line ' + str(n)} ({r['ref']})"
        if not re.fullmatch(r"C-[0-9]{2,}", r["id"]): add("blocker", at, "id must look like C-01")
        if r["id"] in seen_ids: add("blocker", at, "id is used twice")
        seen_ids.add(r["id"])
        if r["strength"] not in STRENGTHS: add("blocker", at, f"strength must be one of: {', '.join(STRENGTHS)}")
        if not r["clause"]: add("blocker", at, "no clause words")
        elif flat(r["clause"]) not in policy and not in_order(r["clause"], policy):
            add("blocker", at, "the clause's words are not in the policy: quote it, do not paraphrase")
        if r["status"] not in BASIS: add("blocker", at, f"status must be one of: {', '.join(BASIS)}"); continue
        if r["basis"] not in BASIS[r["status"]]:
            add("blocker", at, "met from silence: silence is never compliance" if r["status"] == "met" and r["basis"] == "silent"
                else f"basis for {r['status']} must be one of: {', '.join(BASIS[r['status']])}")
        if r["status"] != "met" and not r["reason"]: add("blocker", at, f"{r['status']} with no reason")
        if r["status"] in ("partly", "not-met") and not r["owner"]: add("major", at, "a gap with no owner role: name one, or write 'to be named by <role>'")
        quoting = r["status"] in ("met", "partly") or r["basis"] in ("contradicted", "evidence")
        if not quoting: continue
        quotes = [q for q in (flat(x) for x in r["evidence"].split(" | ")) if q]
        name = Path(r["where"].split()[0]).name if r["where"].split() else ""
        if not quotes: add("blocker", at, f"{r['status']} with no quoted evidence"); continue
        if not name: add("blocker", at, "no file named in where"); continue
        if name not in role: add("blocker", at, f"where names {name}, which is not recorded in sources.csv"); continue
        if role[name] == "policy": add("blocker", at, "evidence taken from the policy itself"); continue
        if name not in text: add("blocker", at, f"{name} is not plain text: quote from its copy in text/"); continue
        for i, q in enumerate(quotes, 1):
            if q not in text[name]: add("blocker", at, f"quote {i} is not in {name}")
    order = {"blocker": 0, "major": 1}
    for severity, where, what in sorted(found, key=lambda f: (order[f[0]], f[1], f[2])): print(f"{severity}: {where}: {what}")
    count = lambda s: sum(f[0] == s for f in found)
    by = {s: sum(r["status"] == s for r in rows) for s in BASIS}
    print(f"\nclauses: {len(rows)}; " + ", ".join(f"{s} {c}" for s, c in by.items()) + f"; must not met: {sum(r['strength'] == 'must' and r['status'] == 'not-met' for r in rows)}")
    gaps = [r for r in rows if r["status"] in ("partly", "not-met")]
    print(f"gaps: {len(gaps)}; owner to be named: {sum(r['owner'].lower().startswith('to be named by ') for r in gaps)}")
    print(f"blockers: {count('blocker')}, major: {count('major')}")
    sys.exit(1 if count("blocker") else 0)


if __name__ == "__main__":
    main()
