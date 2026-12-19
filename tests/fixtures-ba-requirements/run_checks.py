"""Runs requirements-list's and timebox-review's scripts on the invented backlog and on broken copies of it, then
checks the two worked reports with plain-report and builds them. Compares with truth.json.

    python3 -I tests/fixtures-ba-requirements/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/, changes one thing, runs a script twice, and expects the same output
both times, a given exit code and given words. The fixture itself is never written to. Prints one line a case and
a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, csv, json, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
GIVEN, WORKED, SKILLS = HERE / "given", HERE / "worked", HERE.parent.parent / "skills"
REQ = SKILLS / "requirements-list/scripts/check_requirements.py"
TBX = SKILLS / "timebox-review/scripts/timebox_status.py"
FACTS, STYLE, DOCX = (SKILLS / "plain-report/scripts" / s for s in ("check_facts.py", "check_style.py", "build_docx.py"))
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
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
    problems += [f"should not say '{w}'" for w in absent if w in a[1]]
    results.append((name, problems, a[1]))
    return a


def check(name, ok, detail=""):
    results.append((name, [] if ok else [detail or "not as expected"], ""))


def project(work, name):
    """A project folder with the backlog, the last baseline, the objectives, the log and the people."""
    root = work / name
    r = root / "analysis/requirements"
    (r / "received").mkdir(parents=True); (r / "2026-11-28").mkdir(); (root / "analysis/context").mkdir()
    (root / "project/log").mkdir(parents=True); (root / "project/timeboxes/received").mkdir(parents=True)
    for f in ("backlog-2026-12-19.csv", "git-log.txt"): shutil.copy(GIVEN / f, r / "received")
    shutil.copy(GIVEN / "2026-11-28/list.csv", r / "2026-11-28"); shutil.copy(GIVEN / "mapping.json", r)
    shutil.copy(GIVEN / "objectives.csv", root / "analysis/context"); shutil.copy(GIVEN / "decisions.csv", root / "project/log")
    shutil.copy(GIVEN / "people.csv", root / "project")
    for f in ("tb4-start.csv", "tb4-end.csv", "timebox-4.json", "timebox-5.json"): shutil.copy(GIVEN / f, root / "project/timeboxes/received")
    return root


def sub(path, old, new):
    t = path.read_text(encoding="utf-8")
    assert old in t, f"{old!r} not in {path.name}"
    path.write_text(t.replace(old, new), encoding="utf-8")


def mapping(root, **change):
    p = root / "analysis/requirements/mapping.json"
    m = json.loads(p.read_text(encoding="utf-8")); m.update(change); p.write_text(json.dumps(m), encoding="utf-8")


EXPORT = "analysis/requirements/received/backlog-2026-12-19.csv"
BASE = ["--in", EXPORT, "--mapping", "analysis/requirements/mapping.json", "--out", "analysis/requirements/2026-12-19",
        "--objectives", "analysis/context/objectives.csv", "--code", "analysis/requirements/received/git-log.txt", "--on", "2026-12-19"]
FULL = BASE + ["--previous", "analysis/requirements/2026-11-28/list.csv"]
TB = "project/timeboxes/received/"
TB4 = ["--start", TB + "tb4-start.csv", "--end", TB + "tb4-end.csv", "--mapping", "analysis/requirements/mapping.json",
       "--timebox", TB + "timebox-4.json", "--out", "project/timeboxes/timebox-4"]
TB5 = ["--start", TB + "tb4-end.csv", "--mapping", "analysis/requirements/mapping.json", "--timebox", TB + "timebox-5.json",
       "--out", "project/timeboxes/timebox-5", "--prefix", "NEXT"]


def says(path):
    return [r["says"] for r in csv.DictReader(open(path, newline="", encoding="utf-8"))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work); work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()): sys.exit("--work must be an empty folder")
    rt = TRUTH["requirements"]

    # requirements-list, as its step 3 runs it.
    root = project(work, "baseline")
    case("baseline, as step 3 runs it", REQ, FULL + ["--record", "analysis/requirements/received.csv"], root, 1,
         *rt["blockers"], *rt["notes"], rt["summary"])
    out = root / "analysis/requirements/2026-12-19"
    check("baseline facts match the hand count", says(out / "facts.csv") == rt["facts"], "facts.csv differs from truth.json")
    check("changes match the hand count", [r for r in csv.reader(open(out / "changes.csv"))][1:] == rt["changes"])
    lst = {r["id"]: r for r in csv.DictReader(open(out / "list.csv", newline="", encoding="utf-8"))}
    check("objective inherited from the requirement", lst["115"]["objective"] == "O-1" and lst["212"]["objective"] == "O-2")
    check("built and accepted from the states", lst["112"]["built"] == "yes" and lst["112"]["accepted"] == "yes" and lst["211"]["built"] == "no")
    rec = (root / "analysis/requirements/received.csv").read_text(encoding="utf-8").splitlines()
    check("export fingerprinted once over two runs", len(rec) == 2 and rec[1].startswith("backlog-2026-12-19.csv,"))
    (root / "analysis/decisions.md").write_text("# Decisions\n\n- 2026-12-19 Cara Sample agreed #301 Text reminder moves from "
                                                "Could to Should. Her words: \"Yes, texts matter more.\"\n", encoding="utf-8")
    case("an agreement in decisions.md settles the change", REQ, FULL, root, 1, "8 blockers", absent=("unagreed 301",))

    # Each rule on its own.
    root = project(work, "stand-in-decision")
    sub(root / "project/log/decisions.csv", "Cara Sample,2026-12-10", "TEST,2026-12-10")
    case("a decision by a stand-in is not an agreement", REQ, FULL, root, 1, "BLOCKER unagreed 113")
    root = project(work, "commit-boundary")
    sub(root / "analysis/requirements/received/git-log.txt", "b2c3d4e AB#112 confirmation page\n", "")
    case("#1120 is not a commit for 112", REQ, BASE, root, 1, "note code 112")
    root = project(work, "level")
    sub(root / EXPORT, "402,User Story,", "402,Bug,")
    case("an item type the mapping does not place", REQ, BASE, root, 1, "BLOCKER level 402: level 'Bug' is not in the mapping")
    root = project(work, "clean")
    e = root / EXPORT
    lines = [l for l in e.read_text(encoding="utf-8").splitlines() if not l.startswith(("400,", "401,", "402,", "450,"))]
    e.write_text("\n".join(lines) + "\n", encoding="utf-8")
    sub(e, "115,User Story,Slot rules,110,Must,New,,", "115,User Story,Slot rules,110,Must,New,1,")
    sub(e, "213,User Story,Change confirmation,210,Should,New,2,,,", "213,User Story,Change confirmation,210,Should,New,2,,Email after a change,")
    sub(e, "212,User Story,Change the time,210,Must,", "212,User Story,Change the time,210,Should,")
    sub(root / "analysis/context/objectives.csv", "O-3,Managers see bookings by site each week,Weekly report available,No,Yes,2027-09-30,Dan Sample\n", "")
    case("a clean backlog", REQ, BASE, root, 0, "0 blockers", "note balance all: Coulds are 13% of effort", "Musts 45% of effort")
    m = json.loads((root / "analysis/requirements/mapping.json").read_text()); del m["columns"]["timebox"]
    (root / "analysis/requirements/mapping.json").write_text(json.dumps(m))
    sub(e, "213,User Story,Change confirmation,210,Should,New,2,", "213,User Story,Change confirmation,210,Must,New,8.5,")
    case("Musts at exactly 60% of effort are within the limit", REQ, BASE, root, 0, "Musts 60% of effort", absent=("BLOCKER balance",))
    sub(e, "213,User Story,Change confirmation,210,Must,New,8.5,", "213,User Story,Change confirmation,210,Must,New,12,")
    case("Musts over 60% of effort", REQ, BASE, root, 1, "BLOCKER balance all: Musts are 63% of effort (limit 60%)")

    # The mapping is a person's decision.
    for label, change, words in (("unconfirmed", {"confirmed": False}, "STOP mapping-unconfirmed"),
                                 ("no name", {"confirmed_by": ""}, "STOP mapping-unconfirmed"),
                                 ("no date", {"confirmed_on": ""}, "STOP mapping-unconfirmed"),
                                 ("a stand-in", {"confirmed_by": "Stand-in Reviewer"}, "STOP stand-in-confirmer"),
                                 ("lower-case test", {"confirmed_by": "test"}, "STOP stand-in-confirmer")):
        root = project(work, "gate-" + label.replace(" ", "-"))
        mapping(root, **change)
        case(f"mapping confirmed by {label}", REQ, BASE, root, 1, words)
        check(f"nothing written when {label}", not (root / "analysis/requirements/2026-12-19").exists())
    root = project(work, "gate-surname")
    mapping(root, confirmed_by="Jo Standing")
    case("a surname like Standing is a person", REQ, BASE, root, 1, rt["blockers"][0], absent=("STOP",))
    root = project(work, "received")
    case("--out inside received/", REQ, ["--in", EXPORT, "--mapping", "analysis/requirements/mapping.json", "--out",
         "analysis/requirements/received/out"], root, 1, "STOP received")
    root = project(work, "no-column")
    m = json.loads((root / "analysis/requirements/mapping.json").read_text()); m["columns"]["effort"] = "Size"
    (root / "analysis/requirements/mapping.json").write_text(json.dumps(m))
    case("a mapped column the export lacks", REQ, BASE, root, 2, "could not run: the export has no column for effort ('Size')")

    # timebox-review.
    tt = TRUTH["timebox"]
    root = project(work, "timebox")
    case("timebox 4, as step 3 runs it", TBX, TB4, root, 0, tt["minimum"], tt["summary"], "note Musts are 64% of the planned effort")
    check("timebox facts match the hand count", says(root / "project/timeboxes/timebox-4/facts.csv") == tt["facts"])
    items = {r["id"]: r for r in csv.DictReader(open(root / "project/timeboxes/timebox-4/items.csv", newline="", encoding="utf-8"))}
    check("each item's outcome", {k: v["outcome"] for k, v in items.items()} == tt["outcomes"])
    check("re-prioritised item marked", items["302"]["reprioritised"] == "yes" and items["111"]["reprioritised"] == "no")
    case("the next timebox's plan", TBX, TB5, root, 0, tt["next_summary"])
    check("next plan facts match the hand count", says(root / "project/timeboxes/timebox-5/facts.csv") == tt["next_facts"])
    root = project(work, "timebox-all-musts")
    sub(root / TB / "tb4-end.csv", "211,User Story,Cancel booking,210,Must,Active,5,,Slot free within 1 minute,Booking\\TB5",
        "211,User Story,Cancel booking,210,Must,Done,5,,Slot free within 1 minute,Booking\\TB4")
    case("every Must delivered", TBX, TB4, root, 0, "Musts not delivered: 0", absent=("MINIMUM MISSED",))
    root = project(work, "timebox-ids")
    tb = json.loads((root / TB / "timebox-4.json").read_text()); tb["scope"] = {"ids": ["111", "112", "211", "212", "113", "301", "302", "303"]}
    (root / TB / "timebox-4.json").write_text(json.dumps(tb))
    case("scope as a list of ids", TBX, TB4, root, 0, tt["minimum"], "8 planned, 0 added")
    root = project(work, "timebox-priority")
    sub(root / TB / "tb4-start.csv", "302,User Story,Email reminder,300,Could,", "302,User Story,Email reminder,300,Maybe,")
    case("a planned item with no MoSCoW priority", TBX, TB4, root, 1, "BLOCKER 302: priority 'Maybe' is not Must, Should or Could")
    for label, file, change, words in (("plan unconfirmed", "timebox-4.json", {"confirmed": False}, "STOP plan-unconfirmed"),
                                       ("plan by a stand-in", "timebox-4.json", {"confirmed_by": "STAND-IN"}, "STOP stand-in-confirmer"),
                                       ("mapping unconfirmed", None, {"confirmed": False}, "STOP mapping-unconfirmed")):
        root = project(work, "tgate-" + label.replace(" ", "-"))
        if file:
            p = root / TB / file; d = json.loads(p.read_text()); d.update(change); p.write_text(json.dumps(d))
        else: mapping(root, **change)
        case(f"timebox: {label}", TBX, TB4, root, 1, words)
        check(f"timebox: nothing written when {label}", not (root / "project/timeboxes/timebox-4").exists())
    root = project(work, "timebox-received")
    case("timebox: --out inside received/", TBX, TB4[:-1] + [TB + "out"], root, 1, "STOP received")
    case("timebox: a bad prefix", TBX, TB5[:-1] + ["next"], root, 2, "could not run: --prefix")

    # The worked reports pass plain-report and build.
    root = project(work, "reports")
    (root / "analysis/decisions.md").write_text("# Decisions\n\n- 2026-12-19 Cara Sample agreed #301 Text reminder moves from Could "
                                                "to Should. Her words: \"Yes, texts matter more.\"\n", encoding="utf-8")
    run(REQ, *FULL, cwd=root); run(TBX, *TB4, cwd=root); run(TBX, *TB5, cwd=root)
    meet = root / "project/meetings/2026-12-12-timebox-4-review"; meet.mkdir(parents=True)
    shutil.copy(GIVEN / "review-transcript.csv", meet / "transcript.csv")
    base, rev = root / "analysis/requirements/2026-12-19", root / "project/timeboxes/timebox-4"
    shutil.copy(WORKED / "baseline.md", base); shutil.copy(WORKED / "baseline-sources.csv", base)
    shutil.copy(WORKED / "review.md", rev); shutil.copy(WORKED / "review-sources.csv", rev)
    people = ["--log", "project/log", "--people", "project/people.csv"]
    case("baseline report: every line rests on a source", FACTS, ["--in", base / "baseline.md", "--sources", base / "facts.csv",
         base / "baseline-sources.csv", *people], root, 0, "0 blockers")
    case("baseline report: house style", STYLE, ["--in", base / "baseline.md", "--template",
         SKILLS / "requirements-list/assets/requirements-baseline.md"], root, 0, "0 blockers")
    case("baseline report: Word document", DOCX, ["--in", base / "baseline.md", "--out", base / "baseline.docx"], root, 0, "4 tables")
    case("timebox review: every line rests on a source", FACTS, ["--in", rev / "review.md", "--sources", rev / "facts.csv",
         root / "project/timeboxes/timebox-5/facts.csv", rev / "review-sources.csv", *people], root, 0, "0 blockers")
    case("timebox review: house style", STYLE, ["--in", rev / "review.md", "--template", SKILLS / "timebox-review/assets/timebox-review.md"],
         root, 0, "0 blockers")
    case("timebox review: Word document", DOCX, ["--in", rev / "review.md", "--out", rev / "review.docx"], root, 0, "5 tables")
    sub(rev / "review.md", "| Must | 4 | 3 | 1 | 0 | 0 {TBX-2} |", "| Must | 4 | 3 | 1 | 2 | 0 {TBX-2} |")
    case("timebox review: a dropped count that is not in its fact", FACTS, ["--in", rev / "review.md", "--sources", rev / "facts.csv",
         root / "project/timeboxes/timebox-5/facts.csv", rev / "review-sources.csv", *people], root, 1, "BLOCKER number", "2 not in TBX-2")
    sub(rev / "review.md", "| Priority | Planned | Delivered | Moved out | Dropped | Added |\n|---|---|---|---|---|---|",
        "| Priority | Planned | Delivered | Moved out | Added |\n|---|---|---|---|---|")
    case("timebox review: the table without its Dropped column", STYLE, ["--in", rev / "review.md", "--template",
         SKILLS / "timebox-review/assets/timebox-review.md"], root, 1, "BLOCKER columns")
    sub(base / "baseline.md", "| Must | 2 | 5 | 3 | 1 | 56% {REQ-2} |", "| Must | 2 | 5 | 4 | 1 | 56% {REQ-2} |")
    case("a number that is not in its fact", FACTS, ["--in", base / "baseline.md", "--sources", base / "facts.csv",
         base / "baseline-sources.csv", *people], root, 1, "BLOCKER number", "4 not in REQ-2")
    case("the template itself is not a report", STYLE, ["--in", SKILLS / "timebox-review/assets/timebox-review.md", "--template",
         SKILLS / "timebox-review/assets/timebox-review.md"], root, 1, "BLOCKER leftover")

    failed = 0
    for name, problems, out in results:
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {name}" + "".join(f"\n       - {p}" for p in problems)
              + ("\n" + "\n".join("       | " + l for l in out.splitlines()[-8:]) if problems else ""))
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
