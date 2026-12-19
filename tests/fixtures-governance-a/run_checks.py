"""Runs the risk-register and policy-check scripts on the invented material and on broken copies, against truth.json.

    python3 -I tests/fixtures-governance-a/run_checks.py --work <an empty scratch folder>

Each case copies the given material into <work>/<case>/, changes one thing, runs a script twice and expects the
same output both times, an exit code, and given words in the output. The fixture itself is never written to.
Prints one line a case and a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, csv, hashlib, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
REGISTER, CHECKLIST = SKILLS / "risk-register/scripts/check_register.py", SKILLS / "policy-check/scripts/check_checklist.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
ON = TRUTH["as_of"]
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def digest(folder):
    return hashlib.sha256(b"".join(p.as_posix().encode() + p.read_bytes() for p in sorted(pathlib.Path(folder).rglob("*")) if p.is_file())).hexdigest()


def edit_csv(path, change, columns=None):
    with open(path, newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    cols = columns or list(rows[0]); rows = change(rows) or rows
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)


def where(rows, key, value): return next(r for r in rows if r[key] == value)


def case(name, script, args, root, exit_code, has=(), lacks=(), first_line=None):
    before = digest(root)
    one, two = run(script, *args, cwd=root), run(script, *args, cwd=root)
    why = []
    if one != two: why.append("two runs differ")
    if one[0] != exit_code: why.append(f"exit {one[0]}, expected {exit_code}")
    why += [f"missing: {h}" for h in has if h not in one[1]] + [f"unexpected: {x}" for x in lacks if x in one[1]]
    if first_line and not one[1].startswith(first_line): why.append(f"first line is not '{first_line}'")
    if digest(root) != before: why.append("the folder changed")
    results.append(not why)
    print(f"{'ok  ' if not why else 'FAIL'} {name}" + "".join(f"\n       - {w}" for w in why) + ("\n" + one[1] if why else ""))


def register(work):
    def project(name):
        root = work / name; shutil.rmtree(root, ignore_errors=True)
        shutil.copytree(HERE / TRUTH["risk_register"]["folder"], root / "governance"); return root, root / "governance"
    args = ["--in", "governance", "--on", ON]
    root, g = project("register-given")
    case("register as given: every planted fault", REGISTER, args, root, 1, has=[
        "blocker: R-003: no owner", "blocker: R-004: score is 20 but the history last records 8",
        "blocker: R-007: in the history or the actions but not in the register", "blocker: R-009: score 9 is not",
        "major: D-001: review_by is 61 days", "major: M-002: action for R-002 overdue", "major: R-002: review overdue",
        "major: R-005: owner is not one of the roles", "major: R-008: response is reduce but no mitigation",
        "major: risk-history.csv line 7", "major: risk-history.csv line 8", "blockers: 4, major: 7"],
        lacks=["R-001:", "I-001:", "A-001:", "R-006:", "M-009"])
    def put_right(name):
        """What a person would agree, written as the skill says: every change has a history line, appended only."""
        root, g = project(name)
        D, S = ON, "[to supply]"
        def fix(rows):
            where(rows, "id", "R-002").update(last_reviewed=D, review_by="2027-04-14")
            where(rows, "id", "R-003").update(owner="Technical lead")
            where(rows, "id", "R-005").update(owner="Finance lead")
            where(rows, "id", "R-009").update(score="12")
            where(rows, "id", "D-001").update(review_by="2027-03-31")
            rows.insert(6, dict(id="R-007", kind="risk", title=S, cause=S, event=S, effect=S, owner=S, likelihood=S, impact=S, score="6",
                                response=S, raised_on="2026-10-20", last_reviewed="", review_by="", status="closed", closed_on="2027-01-15",
                                closed_reason="passed: the old print service was switched off on 2027-01-12"))
        edit_csv(g / "risks.csv", fix)
        edit_csv(g / "actions.csv", lambda rows: [where(rows, "id", "M-002").update(due="2027-04-30")] and rows + [
            dict(id="M-011", risk="R-008", action="Book the accessibility audit for March", owner="Product owner", due="2027-03-29", status="open", done_on="")])
        added = [("R-002", "reason", "line 7", "", "the feed owner confirmed the new format is planned", "Technical lead"),
                 ("R-002", "reason", "line 8", "", "the feed owner confirmed the new format is planned", "Technical lead"),
                 ("R-002", "last_reviewed", "2027-01-10", D, "reviewed at the March risk meeting", "Technical lead"),
                 ("R-002", "review_by", "2027-02-09", "2027-04-14", "next review within the medium band's 30 days", "Technical lead"),
                 ("R-002", "M-002.due", "2027-02-28", "2027-04-30", "the feed owner will send a sample in April", "Technical lead"),
                 ("R-003", "owner", "", "Technical lead", "named at the March risk meeting", "Delivery lead"),
                 ("R-004", "score", "8", "20", "the contractor gave notice and the handover has not started", "Delivery lead"),
                 ("R-005", "owner", "[a name]", "Finance lead", "an owner is a role; the finance lead takes it", "Delivery lead"),
                 ("R-007", "restored", "", "closed", "row deleted from the register; restored from the history and the actions", "Delivery lead"),
                 ("R-008", "action", "", "M-011", "the audit is booked to find faults early", "Product owner"),
                 ("R-009", "score", "9", "12", "score corrected to the scale's rule, 3 x 4", "Technical lead"),
                 ("D-001", "review_by", "2027-05-01", "2027-03-31", "review within the medium band's 30 days", "Delivery lead")]
        given = (g / "risk-history.csv").read_text(encoding="utf-8")
        with open(g / "risk-history.csv", "a", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows([D, *a] for a in added)
        assert (g / "risk-history.csv").read_text(encoding="utf-8").startswith(given), "the history must only be added to"
        return root, g
    root, g = put_right("register-fixed")
    case("register put right, history only added to: nothing found", REGISTER, args, root, 0,
         has=["blockers: 0, major: 0", "note: R-007: restored: fields for the register's owner to supply: title, cause, event, effect, owner, likelihood, impact, response",
              "open rows with no role as owner, or no mitigation: 0 of 10"])
    root, g = put_right("register-open-to-supply")
    edit_csv(g / "risks.csv", lambda rows: [where(rows, "id", "R-008").update(effect="[to supply]")] and rows)
    case("[to supply] on an open row", REGISTER, args, root, 1, has=["blocker: R-008: open with fields still to supply: effect"])
    root, g = put_right("register-owner-unlogged")
    edit_csv(g / "risks.csv", lambda rows: [where(rows, "id", "R-003").update(owner="Product owner")] and rows)
    case("an owner changed with no history line", REGISTER, args, root, 1,
         has=["blocker: R-003: owner is Product owner but the history last records Technical lead"])
    root, g = put_right("register-reason-forward")
    with open(g / "risk-history.csv", "a", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerow([ON, "R-006", "reason", "line 99", "", "a reason", "Supplier manager"])
    case("a reason line that names no earlier line", REGISTER, args, root, 0, has=["a reason line must name an earlier line", "blockers: 0, major: 1"])
    root, g = project("register-unconfirmed")
    s = json.loads((g / "risk-scale.json").read_text()); s["confirmed"] = False
    (g / "risk-scale.json").write_text(json.dumps(s, indent=1))
    case("scale not confirmed: stops", REGISTER, args, root, 1, first_line="STOP scale-unconfirmed:", lacks=["blocker:"])
    for label, who in (("STAND-IN", "STAND-IN for the delivery lead"), ("TEST", "Test approver (Delivery lead)")):
        root, g = project("register-confirmer-" + label.lower())
        s = json.loads((g / "risk-scale.json").read_text()); s["confirmed_by"] = who
        (g / "risk-scale.json").write_text(json.dumps(s, indent=1))
        case(f"scale confirmed by a {label} name: stops", REGISTER, args, root, 1, first_line="STOP stand-in-confirmer:", lacks=["blocker:"])
    root, g = project("register-columns")
    lines = (g / "risks.csv").read_text(encoding="utf-8").split("\n")
    (g / "risks.csv").write_text("\n".join([lines[0].replace(",closed_reason", "")] + lines[1:]), encoding="utf-8")
    case("register with a column missing: cannot run", REGISTER, args, root, 2, has=["could not run"])


def policy(work):
    pc = TRUTH["policy_check"]
    def project(name, change=None):
        root = work / name; shutil.rmtree(root, ignore_errors=True)
        check = root / "governance/policy-checks/change-policy"; (check / "sources").mkdir(parents=True)
        for k in ("policy", "subject"): shutil.copy(HERE / pc[k], check / "sources")
        code, out = run(CHECKLIST, "--in", check.relative_to(root), "--record", "--policy", pathlib.Path(pc["policy"]).name, "--on", ON, cwd=root)
        assert "recorded 2 new file(s)" in out and "policy files: 1" in out, out
        rows = [dict(r) for r in pc["expected_checklist"]]
        if change: rows = change(rows) or rows
        with open(check / "checklist.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, pc["expected_checklist_columns"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
        return root, ["--in", check.relative_to(root)]
    root, args = project("policy-record")
    case("recording again adds nothing", CHECKLIST, args + ["--record", "--policy", "x.md", "--on", ON], root, 0, has=["recorded 0 new file(s)"])
    root, args = project("policy-good")
    case("checklist as the truth has it: nothing found", CHECKLIST, args, root, 0,
         has=["clauses: 15; met 7, partly 2, not-met 3, n/a 3; must not met: 2", "gaps: 5; owner to be named: 0", "blockers: 0, major: 0"])
    broken = [
        ("met from silence", lambda r: where(r, "ref", "4.3").update(status="met"), 1, "C-10 (4.3): met from silence"),
        ("a paraphrased clause", lambda r: where(r, "ref", "2.2").update(clause="Change requests need an owner, a service and a rollback plan."), 1, "C-04 (2.2): the clause's words are not in the policy"),
        ("an invented quote", lambda r: where(r, "ref", "4.1").update(evidence="No change is released until every test passes."), 1, "C-08 (4.1): quote 1 is not in release-process.md"),
        ("a clause left out", lambda r: [x for x in r if x["ref"] != "6.2"], 1, "blocker: 6.2: a numbered clause in the policy with no row"),
        ("evidence from the policy", lambda r: where(r, "ref", "2.1").update(where="change-and-release-policy.md 2.1", evidence="Every change must be recorded as a change request before work on it starts."), 1, "C-03 (2.1): evidence taken from the policy itself"),
        ("n/a with no reason", lambda r: where(r, "ref", "3.3").update(reason=""), 1, "C-07 (3.3): n/a with no reason"),
        ("a gap with no owner", lambda r: where(r, "ref", "6.2").update(owner=""), 0, "major: C-14 (6.2): a gap with no owner role"),
        ("an owner to be named by the signer", lambda r: where(r, "ref", "6.2").update(owner="to be named by Head of Engineering"), 0, "gaps: 5; owner to be named: 1\nblockers: 0, major: 0"),
        ("a bracket that hides a changed word", lambda r: where(r, "ref", "3.2").update(clause="[A normal change] must be approved by its author before it is released."), 1, "C-06 (3.2): the clause's words are not in the policy"),
        ("a split row quoted with its subject in brackets", lambda r: where(r, "ref", "5.1b").update(clause="[Emergency changes] must be reviewed within 5 working days of release."), 0, "blockers: 0, major: 0"),
        ("a may row not used", lambda r: where(r, "ref", "5.1a").update(status="n/a", basis="not-used", evidence="", where="", reason="the page does not use this permission"), 0, "blockers: 0, major: 0"),
        ("n/a for a must with the wrong basis", lambda r: where(r, "ref", "4.3").update(status="n/a", basis="silent", reason="not mentioned"), 1, "C-10 (4.3): basis for n/a must be one of"),
    ]
    for name, change, code, words in broken:
        root, args = project("policy-" + re.sub(r"[^a-z]+", "-", name), change)
        case(name, CHECKLIST, args, root, code, has=[words])
    for label, who, code, words in (("stand-in", "STAND-IN, Head of Engineering", 1, "STOP stand-in-signer:"),
                                    ("test", "Test signer, Head of Engineering", 1, "STOP stand-in-signer:"),
                                    ("real", "B. Example, Head of Engineering", 0, "blockers: 0, major: 0")):
        root, args = project("policy-signer-" + label)
        (root / args[1] / "report.md").write_text(f'# Policy check\n\n## Sign-off\n\nSigned by: {who}, on 2027-03-16, in these words: "Signed."\n', encoding="utf-8")
        case(f"a sign-off by a {label} signer", CHECKLIST, args, root, code, **({"first_line": words} if code else {"has": [words]}))
    root, args = project("policy-changed-source")
    src = root / "governance/policy-checks/change-policy/sources/release-process.md"
    src.write_text(src.read_text(encoding="utf-8") + "\nA reviewer may be anyone.\n", encoding="utf-8")
    case("a source changed after it was recorded", CHECKLIST, args, root, 1, has=["release-process.md: changed since it was recorded"])
    root, args = project("policy-no-checklist")
    (root / "governance/policy-checks/change-policy/checklist.csv").unlink()
    case("no checklist: cannot run", CHECKLIST, args, root, 2, has=["could not run"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve()
    if HERE in work.parents or work == HERE: sys.exit("--work must be outside the fixture")
    work.mkdir(parents=True, exist_ok=True)
    before = digest(HERE)
    register(work); policy(work)
    if digest(HERE) != before: results.append(False); print("FAIL the fixture itself changed")
    print(f"{len(results)} cases, {results.count(False)} FAIL")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
