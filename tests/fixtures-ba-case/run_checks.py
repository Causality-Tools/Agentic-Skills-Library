"""Runs the business-context, business-case and facilitated-workshop scripts, and plain-report's checks on a filled
draft of each of their templates, on invented material and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-ba-case/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/, changes one thing, runs a script twice, and expects the same output
both times, a given exit code and given words. The fixture itself is never written to. Prints one line a case and
a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, csv, json, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
HAND = HERE / "handover"
SKILLS = HERE.parent.parent / "skills"
OBJ = SKILLS / "business-context/scripts/check_objectives.py"
CASE = SKILLS / "business-case/scripts/appraise.py"
READ = SKILLS / "facilitated-workshop/scripts/read_transcript.py"
FACTS, STYLE, BUILD = (SKILLS / "plain-report/scripts" / n for n in ("check_facts.py", "check_style.py", "build_docx.py"))
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
WS = "analysis/workshops/2027-02-17-target-process"
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def case(name, script, args, cwd, want_code, *want_words, absent=()):
    a, b = run(script, *args, cwd=cwd), run(script, *args, cwd=cwd)
    problems = []
    if a != b: problems.append("second run differed")
    if a[0] != want_code: problems.append(f"exit {a[0]}, wanted {want_code}")
    problems += [f"missing '{w}'" for w in want_words if w not in a[1]]
    problems += [f"{p} should not exist" for p in absent if (cwd / p).exists()]
    results.append((name, problems, a[1]))


def check(name, ok, detail=""):
    results.append((name, [] if ok else [detail or "check failed"], ""))


def project(work, name):
    """A project folder: people, a log with one action, the objectives and the business case as handed over."""
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    (root / "project/log").mkdir(parents=True)
    shutil.copy(HAND / "people.csv", root / "project/people.csv")
    shutil.copy(HAND / "log/actions.csv", root / "project/log/actions.csv")
    shutil.copy(HAND / "log/decisions.csv", root / "project/log/decisions.csv")
    shutil.copytree(HAND / "context", root / "analysis/context")
    shutil.copytree(HAND / "case", root / "analysis/business-case")
    return root


def sub(path, old, new):
    t = path.read_text(encoding="utf-8"); assert old in t, (path.name, old)
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def draft(name, root, md, where, sources, template, extra=()):
    """Copy a filled draft into place and run plain-report's fact check, style check and Word build on it."""
    shutil.copy(HAND / "drafts" / md, root / where / md)
    if sources: shutil.copy(HAND / "drafts" / sources, root / where / "sources.csv")
    srcs = ([f"{where}/sources.csv"] if sources else []) + list(extra)
    log = ["--log", "project/log"] if (root / "project/log").is_dir() else []
    case(f"{name}: facts", FACTS, ["--in", f"{where}/{md}", "--sources", *srcs, *log, "--people", "project/people.csv"], root, 0, "0 blockers")
    case(f"{name}: style", STYLE, ["--in", f"{where}/{md}", "--template", template], root, 0, "0 blockers")
    docx = f"{where}/{md[:-3]}.docx"
    case(f"{name}: Word", BUILD, ["--in", f"{where}/{md}", "--out", docx], root, 0, "wrote")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve(); work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()): sys.exit("--work must be an empty folder")
    on, ctx = ["--on", "2027-02-14"], ["--in", "analysis/context", "--people", "project/people.csv", "--log", "project/log"]

    # business-context: check_objectives.py
    root = project(work, "objectives-good")
    case("objectives: good, recorded", OBJ, [*ctx, *on, "--record"], root, 0, "0 blockers", "wrote analysis/context/facts.csv: 5 facts")
    facts = {r["id"]: r["says"] for r in csv.DictReader(open(root / "analysis/context/facts.csv", encoding="utf-8"))}
    for fid, words in TRUTH["objectives"]["facts_say"].items():
        check(f"objectives: {fid} says '{words}'", words in facts.get(fid, ""), facts.get(fid, "(no fact)"))
    broken = [("measure with no unit", "Days from request to first answer,12", "Better service,12", "names no unit or count"),
              ("target not a number", ",12,5,2027-06-30", ",12,much faster,2027-06-30", "target 'much faster' is not a number"),
              ("not measured, no action", ",Cy Sample,,,ACT-3,", ",Cy Sample,,,S-3,", "must name the ACT- action"),
              ("not measured, action not in log", ",Cy Sample,,,ACT-3,", ",Cy Sample,,,ACT-9,", "ACT-9 is not in the log's actions"),
              ("owner not in people", ",Cy Sample,", ",Cy Sampel,", "owner 'Cy Sampel' is not in people.csv"),
              ("Met while short", "2027-01-31,S-1,On track\nO-2", "2027-01-31,S-1,Met\nO-2", "status Met but current 9 falls short of 5"),
              ("reached but not Met", ",50,2027-01-31", ",85,2027-01-31", "current 85 reaches the target 80: status is Met"),
              ("worse than baseline, On track", ",9,2027-01-31", ",14,2027-01-31", "On track but current 14 is worse than the baseline 12"),
              ("value with no date", ",50,2027-01-31", ",50,", "current value has no date"),
              ("status word", "S-1,On track\nO-2", "S-1,Green\nO-2", "status 'Green'"),
              ("by not a date", ",5,2027-06-30", ",5,June", "by 'June' is not a date"),
              ("id used twice", "O-2,", "O-1,", "id used twice")]
    for name, old, new, words in broken:
        root = project(work, "objectives-" + name.replace(" ", "-").replace(",", ""))
        sub(root / "analysis/context/objectives.csv", old, new)
        case(f"objectives: {name}", OBJ, [*ctx, *on], root, 1, words)
    root = project(work, "objectives-record-blocked")
    sub(root / "analysis/context/objectives.csv", "S-1,On track\nO-2", "S-1,Met\nO-2")
    case("objectives: facts not written with blockers", OBJ, [*ctx, *on, "--record"], root, 1, "facts.csv not written", absent=["analysis/context/facts.csv"])
    case("objectives: value dated after --on", OBJ, [*ctx, "--on", "2027-01-15"], project(work, "objectives-future"), 1, "is not a date on or before 2027-01-15")
    root = project(work, "objectives-columns")
    sub(root / "analysis/context/objectives.csv", ",current_on,", ",when,")
    case("objectives: a column missing", OBJ, [*ctx, *on], root, 1, "objectives.csv lacks current_on")
    root = project(work, "objectives-received")
    shutil.move(root / "analysis/context", root / "analysis/received")
    case("objectives: never writes in received/", OBJ, ["--in", "analysis/received", *on, "--record"], root, 1, "STOP received")
    case("objectives: no such folder", OBJ, ["--in", "analysis/nowhere", *on], root, 2, "could not run")

    # business-case: appraise.py
    bc = ["--in", "analysis/business-case", "--people", "project/people.csv"]
    root = project(work, "case-good")
    case("case: good appraisal", CASE, bc, root, 0, *TRUTH["case"]["prints"], "0 blockers")
    rows = {r["option"]: r for r in csv.DictReader(open(root / "analysis/business-case/appraisal.csv", encoding="utf-8"))}
    for opt, want in TRUTH["case"]["appraisal"].items():
        got = {k: rows.get(opt, {}).get(k) for k in want}
        check(f"case: {opt} appraisal matches the hand-worked figures", got == want, f"got {got}")
    facts = {r["id"]: r["says"] for r in csv.DictReader(open(root / "analysis/business-case/facts.csv", encoding="utf-8"))}
    check("case: facts for the basis, 3 options and 3 benefits", sorted(facts) == ["BC-0", "BC-1", "BC-2", "BC-3", "BEN-1", "BEN-2", "BEN-3"], str(sorted(facts)))
    gates = [("unconfirmed", '"confirmed": true', '"confirmed": false', "STOP case-unconfirmed"),
             ("no confirmer", '"Dee Client"', '""', "STOP case-unconfirmed"),
             ("confirmed by a stand-in", '"Dee Client"', '"Stand-in Sponsor"', "STOP stand-in-confirmer"),
             ("confirmed by TEST", '"Dee Client"', '"TEST"', "STOP stand-in-confirmer")]
    for name, old, new, words in gates:
        root = project(work, "case-" + name.replace(" ", "-"))
        sub(root / "analysis/business-case/case.json", old, new)
        case(f"case: {name}", CASE, bc, root, 1, words, absent=["analysis/business-case/appraisal.csv", "analysis/business-case/facts.csv"])
    broken = [("options.csv", "OP-1,Do nothing,", "OP-1,Carry on,", "no 'Do nothing' option"),
              ("costs.csv", "OP-2,Set up rules and template,one-off,1,15000,S-5\n", "", ""),
              ("benefits.csv", ",Staff hours a month spent re-keying,160,40,", ",,160,40,", "B-2: no measure"),
              ("benefits.csv", ",2028-03-31,Fay Sample,45000", ",2028-03-31,,45000", "B-2: no owner"),
              ("benefits.csv", ",5,2027-06-30,Ben Sample", ",5,,Ben Sample", "B-3: no by"),
              ("benefits.csv", "Fay Sample,45000,2,S-2", "Fay Sample,,2,S-2", "a cash benefit needs amount_per_year"),
              ("benefits.csv", "Fay Sample,45000", "Fay Sampel,45000", "owner 'Fay Sampel' is not in people.csv"),
              ("costs.csv", "Form service,yearly,1,12000,S-6", "Form service,yearly,1,12000,", "Form service has no source"),
              ("costs.csv", "OP-3,Form service", "OP-9,Form service", "option 'OP-9' is not in options.csv"),
              ("costs.csv", "Form service,yearly", "Form service,monthly", "kind 'monthly'"),
              ("costs.csv", "Form service,yearly,1,", "Form service,yearly,7,", "year '7' is not 1 to 5")]
    for n, (f, old, new, words) in enumerate(broken):
        root = project(work, f"case-broken-{n}")
        sub(root / "analysis/business-case" / f, old, new)
        if f == "costs.csv" and not new:   # take away all of Do minimum's costs
            t = root / "analysis/business-case/costs.csv"
            t.write_text("".join(l for l in t.read_text(encoding="utf-8").splitlines(True) if not l.startswith("OP-2,")), encoding="utf-8")
            words = "Do minimum has no cost"
        case(f"case: {words}", CASE, bc, root, 1, words, absent=["analysis/business-case/facts.csv"])
    root = project(work, "case-check")
    case("case: --check writes nothing", CASE, [*bc, "--check"], root, 0, "nothing written (--check)", absent=["analysis/business-case/appraisal.csv"])
    root = project(work, "case-review")
    rv = TRUTH["case"]["review"]
    case("case: benefits review in July 2027", CASE, [*bc, "--review", "--option", "OP-3", "--on", "2027-07-15"], root, 0, *rv["prints"])
    rf = {r["id"]: r["says"] for r in csv.DictReader(open(root / "analysis/business-case/review-facts.csv", encoding="utf-8"))}
    check("case: review facts BR-0 counts", rv["br0"] in rf.get("BR-0", ""), rf.get("BR-0", "(none)"))
    case("case: review after the by date", CASE, [*bc, "--review", "--on", "2028-04-30"], root, 1, *rv["late_prints"])
    root = project(work, "case-received")
    case("case: never writes in received/", CASE, [*bc, "--out", "analysis/business-case/received"], root, 1, "STOP received")

    # facilitated-workshop: the transcript reader is meeting-follow-up's, byte for byte
    mine, theirs = READ.read_bytes(), (SKILLS / "meeting-follow-up/scripts/read_transcript.py").read_bytes()
    check("workshop: read_transcript.py is identical to meeting-follow-up's", mine == theirs, "the two copies differ")
    root = project(work, "workshop")
    (root / WS / "received").mkdir(parents=True)
    shutil.copy(HAND / "workshop/transcript.vtt", root / WS / "received/transcript.vtt")
    case("workshop: transcript read, misheard name and AI line marked", READ, ["--in", f"{WS}/received/transcript.vtt", "--out", WS,
         "--people", "project/people.csv"], root, 1, *TRUTH["workshop"]["prints"])

    # plain-report on a filled draft of each template
    root = project(work, "drafts")
    run(OBJ, *ctx, *on, "--record", cwd=root)
    draft("business context", root, "business-context.md", "analysis/context", "", SKILLS / "business-context/assets/business-context.md",
          extra=["analysis/context/sources.csv", "analysis/context/facts.csv"])
    run(CASE, *bc, cwd=root)
    draft("business case", root, "business-case.md", "analysis/business-case", "case-sources.csv", SKILLS / "business-case/assets/business-case.md",
          extra=["analysis/business-case/facts.csv"])
    run(CASE, *bc, "--review", "--option", "OP-3", "--on", "2027-07-15", cwd=root)
    shutil.copy(HAND / "drafts/review-sources.csv", root / "analysis/business-case/review-sources.csv")
    draft("benefits review", root, "benefits-review.md", "analysis/business-case", "", SKILLS / "business-case/assets/benefits-review.md",
          extra=["analysis/business-case/review-sources.csv", "analysis/business-case/review-facts.csv"])
    (root / WS / "received").mkdir(parents=True)
    shutil.copy(HAND / "workshop/transcript.vtt", root / WS / "received/transcript.vtt")
    draft("workshop plan", root, "workshop-plan.md", WS, "plan-sources.csv", SKILLS / "facilitated-workshop/assets/workshop-plan.md")
    run(READ, "--in", f"{WS}/received/transcript.vtt", "--out", WS, "--people", "project/people.csv", cwd=root)
    for f in ("actions.csv", "decisions.csv"): shutil.copy(HAND / "workshop/log" / f, root / "project/log" / f)
    draft("workshop record", root, "workshop-record.md", WS, "record-sources.csv", SKILLS / "facilitated-workshop/assets/workshop-record.md")
    sub(root / WS / "workshop-record.md", "| Fay Sample | 3 Mar", "| Fay Sample | 4 Mar")
    case("workshop record: a due date that differs from the log", FACTS, ["--in", f"{WS}/workshop-record.md", "--sources", f"{WS}/sources.csv",
         "--log", "project/log", "--people", "project/people.csv"], root, 1, "ACT-5 due is '4 Mar' here and 2027-03-03 in the log")
    for skill, template in (("business-context", "business-context.md"), ("business-case", "business-case.md"), ("business-case", "benefits-review.md"),
                            ("facilitated-workshop", "workshop-plan.md"), ("facilitated-workshop", "workshop-record.md")):
        t = SKILLS / skill / "assets" / template
        case(f"template {template} unfilled: leftovers caught", STYLE, ["--in", t, "--template", t], root, 1, "leftover")

    failed = 0
    for name, problems, out in results:
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {name}" + "".join(f"\n       - {p}" for p in problems)
              + ("\n" + "\n".join("       | " + l for l in out.splitlines()[-8:]) if problems else ""))
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
