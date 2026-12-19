"""Runs the three bid scripts on the invented bid and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-bid/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/ (evidence/ and bids/<bid>/), changes one thing, runs a script twice
and expects the same output both times, a given exit code and given words in the output. The fixture itself is
never written to. Prints one line a case and a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, csv, hashlib, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
MATRIX, LIBRARY, ANSWERS = (SKILLS / "rfp-intake/scripts/check_matrix.py", SKILLS / "answer-library/scripts/check_library.py",
                            SKILLS / "rfp-review/scripts/check_answers.py")
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
TODAY, DEADLINE, BID = TRUTH["evidence"]["as_of"], TRUTH["dates"]["submission_deadline"][:10], "bids/nowhere-vale-2027"
MAJOR = ("E-099-stray.md: an item file with no line in the index", "E-001: makes the same claim as E-012: keep one", "Q1: a paragraph holds a figure and no evidence marker")   # found, but not blockers: exit 0
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def digest(folder):
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(pathlib.Path(folder).rglob("*")) if p.is_file())).hexdigest()


def rewrite(path, change):
    """Read a CSV as dict rows, let change(rows) edit them, write it back."""
    with open(path, newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    cols = list(rows[0]); change(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)


def sub(path, old, new, count=1):
    t = path.read_text(encoding="utf-8"); assert re.search(old, t, re.M), (path.name, old)
    path.write_text(re.sub(old, new, t, count=count, flags=re.M), encoding="utf-8")


def project(work, name, tidy=True, clean=False):
    """A fresh project: the library (tidied as a person would have it, unless tidy is False) and the worked bid."""
    root = work / name
    shutil.rmtree(root, ignore_errors=True); (root / "bids").mkdir(parents=True)
    shutil.copytree(HERE / "evidence", root / "evidence")
    bid = root / BID
    shutil.copytree(HERE / "worked", bid); shutil.copytree(HERE / "buyer", bid / "received")
    code, out = run(MATRIX, "--in", BID, "--record", "--on", TODAY, cwd=root)
    assert "recorded 3 new file(s)" in out, out
    if tidy:      # what the answer-library skill does: mark the expired item, and two stand-in decisions of a person
        run(LIBRARY, "--in", "evidence", "--on", TODAY, "--mark-expired", cwd=root)
        for item, status in (("E-009", "draft"), ("E-010", "withdrawn")):
            rewrite(root / "evidence/index.csv", lambda rows: [r.update(status=status) for r in rows if r["id"] == item])
            sub(next((root / "evidence").glob(item + "-*.md")), r"^status:.*$", "status: " + status)
    if clean:     # keep only the rows the truth file says have no finding
        keep = TRUTH["worked"]["rows_with_no_finding"]
        rewrite(bid / "matrix.csv", lambda rows: [r.update(status="withdrawn") for r in rows if r["id"] not in keep])
    return root, bid


def case(name, script, args, root, exit_code, has=(), lacks=(), unchanged=()):
    before = [digest(root / u) for u in unchanged]
    first, second = run(script, *args, cwd=root), run(script, *args, cwd=root)
    why = []
    if first != second: why.append("two runs differ")
    if first[0] != exit_code: why.append(f"exit {first[0]}, expected {exit_code}")
    why += [f"missing: {h}" for h in has if h not in first[1]] + [f"unexpected: {x}" for x in lacks if x in first[1]]
    if before != [digest(root / u) for u in unchanged]: why.append("a folder that must not change did change")
    results.append(not why)
    print(f"{'ok  ' if not why else 'FAIL'} {name}" + "".join(f"\n       - {w}" for w in why))


def library(work):
    args = ["--in", "evidence", "--on", TODAY, "--by", DEADLINE]
    e = TRUTH["evidence"]
    root, _ = project(work, "library-given", tidy=False)
    case("library as given: the planted faults", LIBRARY, args, root, 1, unchanged=["evidence"], has=[
        f"blocker: {e['past_review_but_marked_approved'][0]}: past its review date", f"blocker: {e['approved_without_approver'][0]}: approved without: approved_by",
        f"blocker: {e['conflicting_figures'][0][0]}: makes the same claim as {e['conflicting_figures'][0][1]} with different figures",
        f"major: {e['passes_review_before_submission'][0]}: passes its review date", "blockers: 3, major: 1"])
    root, _ = project(work, "library-tidied")
    case("library tidied: no blockers", LIBRARY, args, root, 0, has=["expired 1", "blockers: 0, major: 1"], unchanged=["evidence"])
    case("library: marking expired a second time changes nothing", LIBRARY, args + ["--mark-expired"], root, 0, has=["marked expired: 0"], unchanged=["evidence"])
    breaks = {
        "an item file removed": (lambda r: next((r / "evidence").glob("E-001-*.md")).unlink(), "E-001: its file is not there"),
        "index and file disagree": (lambda r: sub(next((r / "evidence").glob("E-005-*.md")), "07:00 to 19:00", "24 hours a day"), "E-005: index and file disagree on: claim"),
        "a case study without permission": (lambda r: sub(next((r / "evidence").glob("E-002-*.md")), r"^permission:.*$", "permission:"), "E-002: a case-study approved without a recorded permission"),
        "a file with no index line": (lambda r: shutil.copy(next((r / "evidence").glob("E-001-*.md")), r / "evidence/E-099-stray.md"), "E-099-stray.md: an item file with no line in the index"),
        "an id used twice": (lambda r: rewrite(r / "evidence/index.csv", lambda rows: rows.append(dict(rows[0]))), "E-001: id is used twice"),
        "the same claim twice": (lambda r: (rewrite(r / "evidence/index.csv", lambda rows: rows[11].update(claim=rows[0]["claim"])), sub(next((r / "evidence").glob("E-012-*.md")), r"^claim:.*$", "claim: Samplewright Systems Ltd has supplied enquiry management software to public bodies since 2015.")), "E-001: makes the same claim as E-012: keep one"),
        "approved by a stand-in": (lambda r: sub(next((r / "evidence").glob("E-002-*.md")), r"^approved_by:.*$", "approved_by: Test stand-in"), "E-002: approved_by is a test or stand-in, never a real approval"),
        "no source": (lambda r: (rewrite(r / "evidence/index.csv", lambda rows: rows[10].update(source="")), sub(next((r / "evidence").glob("E-011-*.md")), r"^source:.*$", "source:")), "E-011: approved without: source"),
    }
    for name, (damage, expect) in breaks.items():
        root, _ = project(work, "library-broken"); damage(root)
        case(f"library broken: {name}", LIBRARY, args, root, 0 if expect in MAJOR else 1, has=[expect], unchanged=["evidence"])
    root, _ = project(work, "library-broken"); sub(root / "evidence/index.csv", "^id,title", "ref,title")
    case("library: wrong columns cannot run", LIBRARY, args, root, 2, has=["could not run"])


def matrix(work):
    root, bid = project(work, "matrix-good")
    case("matrix as worked: no blockers", MATRIX, ["--in", BID], root, 0, has=[f"matrix: {TRUTH['worked']['matrix_rows']} row(s)", "5 pass-fail", "blockers: 0, major: 0, notes: 0"], unchanged=[BID])
    edit = lambda f: (lambda r, b: rewrite(b / "matrix.csv", f))
    breaks = {
        "an id used twice": (edit(lambda rows: rows[5].update(id="Q1")), "id is also on row"),
        "no ref": (edit(lambda rows: rows[4].update(ref="")), "(Q1): no ref"),
        "an unknown kind": (edit(lambda rows: rows[4].update(kind="essay")), "(Q1): kind must be one of"),
        "a limit that is not a number": (edit(lambda rows: rows[5].update(limit="three hundred words")), "(Q2): limit must be a number and a unit"),
        "a mandatory row with no owner": (edit(lambda rows: rows[0].update(owner="")), "(PF1): mandatory, and no owner"),
        "a buyer's document changed": (lambda r, b: (b / "received/terms-and-conditions.md").write_text("changed"), "received/terms-and-conditions.md: changed since it was recorded"),
        "a buyer's document gone": (lambda r, b: (b / "received/terms-and-conditions.md").unlink(), "recorded but no longer there"),
        "a file added without recording": (lambda r, b: (b / "received/extra.txt").write_text("x"), "received/extra.txt: not recorded"),
    }
    for name, (damage, expect) in breaks.items():
        root, bid = project(work, "matrix-broken"); damage(root, bid)
        case(f"matrix broken: {name}", MATRIX, ["--in", BID], root, 1, has=[expect], unchanged=[BID])
    root, bid = project(work, "matrix-broken"); rewrite(bid / "matrix.csv", lambda rows: [r.update(ref=r["ref"].replace("terms-and-conditions.md", "terms.md")) for r in rows])
    case("matrix: a document no row comes from is noted", MATRIX, ["--in", BID], root, 0, has=["note: received/terms-and-conditions.md: no row comes from this document", "ref does not start with the name of a file"])
    root, bid = project(work, "matrix-broken"); rewrite(bid / "matrix.csv", lambda rows: rows[0].update(evidence="E-004;E-777"))
    case("matrix: an evidence id that is not in the library", MATRIX, ["--in", BID], root, 0, has=["(PF1): evidence E-777 is not in the library's index", "blockers: 0, major: 1"])
    root, bid = project(work, "matrix-broken"); sub(bid / "matrix.csv", "^id,section", "id,part")
    case("matrix: wrong columns cannot run", MATRIX, ["--in", BID], root, 2, has=["could not run"])


def answers(work):
    args = ["--in", BID, "--on", DEADLINE]
    root, bid = project(work, "answers-worked")
    want = TRUTH["worked"]["rows_with_a_blocker_at_the_deadline"]
    case("answers as worked: every gap and risk is a blocker", ANSWERS, args + ["--out", f"{BID}/review"], root, 1, unchanged=[f"{BID}/received", "evidence", f"{BID}/answers"],
         has=[f"blocker: {i}: " for i in want] + ["E-008 review_by 2027-01-31", "blocker: R-03: mandatory, and the answer does not comply",
              "blocker: FT1: an attachment is the buyer's own file, unchanged", f"blockers: {len(want) + 1}, major: 1"],
         lacks=[f"blocker: {i}: " for i in TRUTH["worked"]["rows_with_no_finding"]])
    root, bid = project(work, "answers-clean", clean=True)
    case("answers, clean rows only: nothing found", ANSWERS, args, root, 0, has=["blockers: 0, major: 0, notes: 0", "names searched for: 0"], unchanged=[BID, "evidence"])
    case("answers: refuses to write inside received/", ANSWERS, args + ["--out", f"{BID}/received"], root, 2, has=["refusing to write inside received/"], unchanged=[BID])
    put = lambda i, old, new: (lambda r, b: sub(b / f"answers/{i}.md", old, new))
    breaks = {
        "over the word limit": (put("Q1", r"^### The main risks", "### The main risks\n\n" + "word " * 500), "Q1: over the limit by", []),
        "placeholder text": (put("R-02", r"Comply\. ", "Comply. TBC [insert detail] "), "R-02: placeholder text left in", []),
        "evidence that does not exist": (put("R-05", r"\[S-03\]", "[S-03] [E-999]"), "R-05: cites evidence that is not in the library (E-999)", []),
        "evidence that is expired": (put("R-04", r"\[S-01\]", "[S-01] [E-004]"), "R-04: cites evidence that is expired (E-004)", []),
        "evidence that is a draft": (put("R-04", r"\[S-01\]", "[S-01] [E-009]"), "R-04: cites evidence that is draft (E-009)", []),
        "a supplied document that is not listed": (put("R-01", r"\[S-03\]", "[S-09]"), "R-01: cites a supplied document that is not in supplied/index.csv", []),
        "an answer file removed": (lambda r, b: (b / "answers/R-05.md").unlink(), "blocker: R-05: no answer file", []),
        "a vague compliance statement": (put("R-02", r"^compliance: comply", "compliance: noted"), "R-02: no clear compliance statement", []),
        "a figure with no marker": (put("Q1", r"^### Timetable", "### Timetable\n\nWe have completed 40 projects of this kind."), "Q1: a paragraph holds a figure and no evidence marker", []),
        "another buyer's name": (lambda r, b: (sub(b / "answers/R-01.md", r"Comply\. ", "Comply. As agreed with Otherplace Water Board. "), (r / "names.txt").write_text("Otherplace Water Board\n")), "R-01: a listed name is in the answer", ["--names", "names.txt"]),
        "a declaration signed by a stand-in": (lambda r, b: (rewrite(b / "matrix.csv", lambda rows: [x.update(kind="declaration") for x in rows if x["id"] == "R-01"]), sub(b / "answers/R-01.md", r"^signed_by:.*$", "signed_by: TEST STAND-IN")), "R-01: signed by a test or stand-in", []),
        "evidence approved by a stand-in": (lambda r, b: sub(next((r / "evidence").glob("E-002-*.md")), r"^approved_by:.*$", "approved_by: Test stand-in"), "Q1: cites evidence approved by a test or stand-in", []),
        "a buyer's document changed": (lambda r, b: (b / "received/terms-and-conditions.md").write_text("changed"), "received: a buyer's document changed or is gone", []),
    }
    for name, (damage, expect, extra) in breaks.items():
        root, bid = project(work, "answers-broken", clean=True); damage(root, bid)
        case(f"answers broken: {name}", ANSWERS, args + extra, root, 0 if expect in MAJOR else 1, has=[expect], unchanged=[BID, "evidence"])
    root, bid = project(work, "answers-broken", clean=True)
    case("answers: judged today, proof still in date", ANSWERS, ["--in", BID, "--on", TODAY], root, 0, has=["blockers: 0"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve()
    if HERE == work or HERE in work.parents: sys.exit("could not run: --work must be outside the fixture")
    work.mkdir(parents=True, exist_ok=True)
    before = digest(HERE / "buyer") + digest(HERE / "evidence") + digest(HERE / "worked")
    library(work); matrix(work); answers(work)
    if before != digest(HERE / "buyer") + digest(HERE / "evidence") + digest(HERE / "worked"): results.append(False); print("FAIL the fixture changed")
    print(f"\n{len(results)} cases, {results.count(False)} FAIL")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
