"""Runs the wiki-backlog script on the invented conversion and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-wiki-backlog/run_checks.py --work <an empty scratch folder>

Each case copies worked/, epics/ or features/, changes one thing, runs the script twice and expects the same output both times, a given exit
code and given words. The fixture itself is never written to. Exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, hashlib, json, os, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE.parent.parent / "skills/wiki-backlog/scripts/check_backlog.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
OLD = HERE / "given/project.wiki"
FACTS5, FACTS6 = "*M1 · P1 · Needs: LW-002 · Doing: Developer A*", "*M1 · P1 · Needs: LW-002, LW-005*"
OPEN, CLOSE = "<!-- order -->", "<!-- /order -->"

# name: (what is replaced, by what), arguments, exit code, words that must be in the output
CASES = {
    "as-it-is": ([], [], 0, ["0 problems", f"{TRUTH['stories_after']} stories"]),
    "against-the-old": ([], ["--against", OLD], 0, [f"numbers: {TRUTH['numbers_before']} before; 12 are stories now, 2 dropped, 0 lost; 3 new",
                        f"commits: {TRUTH['commits_before']} before; 0 lost", f"{TRUTH['tick_boxes_without_a_number']} tick boxes", "LW-003 is Done with 5b6c7d8, which"]),
    "lost-number": ([("* LW-010 Tell", "* Tell")], ["--against", OLD], 1, ["LW-010 was in the old backlog", "1 lost; 3 new"]),
    "lost-commit": ([("(`f00dcaf`) ", "")], ["--against", OLD], 1, ["commit f00dcaf was in the old backlog"]),
    "commits-swapped": ([("Done: 3c1f0a2*", "Done: 9e8d7c6*"), ("Done: 9e8d7c6 ·", "Done: 3c1f0a2 ·")], ["--against", OLD], 1,
                        ["commit 3c1f0a2 was LW-001's in the old backlog and is not in LW-001 now", "LW-004 is Done with 3c1f0a2, which"]),
    "fact-after-the-star": ([(FACTS5, "*M1 · P1 · Needs: LW-002* · Doing: Developer A")], [], 1, ["LW-005 the line of facts under its title cannot be read"]),
    "typed-status": ([(FACTS5, "*M1 · P1 · Needs: LW-002 · Status: in progress*")], [], 1, ["LW-005 the fact 'Status: in progress' is not one"]),
    "wrong-word": ([(FACTS6, "*M1 · P1 · Depends on: LW-005*")], [], 1, ["LW-006 the fact 'Depends on: LW-005' is not one"]),
    "done-in-words": ([("Done: 3c1f0a2*", "Done: yes*")], [], 1, ["LW-001 Done, but it names no commit"]),
    "done-and-doing": ([("Done: 9e8d7c6", "Doing: Claude · Done: 9e8d7c6")], [], 1, ["LW-004 is Done and still has Doing"]),
    "done-too-early": ([(FACTS6, "*M1 · P1 · Needs: LW-005 · Done: abc1234*")], [], 1, ["LW-006 is Done, but LW-005, which it needs, is not"]),
    "checked-not-done": ([(FACTS6, "*M1 · P1 · Checked: Reviewer B*")], [], 1, ["LW-006 Checked, but not done"]),
    "needs-a-stranger": ([(FACTS6, "*M1 · P1 · Needs: LW-099*")], [], 1, ["LW-006 needs LW-099, which is not in the backlog"]),
    "needs-a-later-one": ([(FACTS6, "*M1 · P1 · Needs: LW-011*")], [], 1, ["LW-006 needs LW-011, from a later milestone"]),
    "a-ring": ([(FACTS5, "*M1 · P1 · Needs: LW-006*")], [], 1, ["need each other, in a ring"]),
    "number-twice": ([("### LW-006 ", "### LW-005 ")], [], 1, ["LW-005 two stories have this number"]),
    "dropped-and-kept": ([("* LW-009 Pay", "* LW-008 Pay")], [], 1, ["LW-008 is also listed as dropped"]),
    "bold-number": ([("### LW-006 Waiting", "### **LW-006** Waiting")], [], 1, ["this heading starts with a number but is not a story"]),
    "an-address": ([("Nine or more people ask", "Write to desk@example.com. Nine or more people ask")], [], 1, ["holds an email address"]),
    "stale-order": ([("Doing: Developer A", "Done: abc1234")], [], 1, ["1 problems", "the build order is out of date"]),
    "no-checks-said": ([("* Works with no signal once opened.\n* Shows who has arrived.", "")], ["--next"], 0, ["LW-011 The guide's list (Backlog, M2) - no acceptance criteria yet"]),
    "no-marks": ([(CLOSE, "")], ["--write-order"], 2, ["Backlog.md needs one"]),
    "another-table": ([("| # | Story | Milestone | Where it stands |", "| Story | Size | Owner | Gate |")], [], 0, ["columns of its own"]),
    "another-table-kept": ([("| # | Story | Milestone | Where it stands |", "| Story | Size | Owner | Gate |")], ["--write-order"], 2, ["something else writes it"]),
    "next": ([], ["--next"], 0, ["In progress: 1\n  LW-005", "Ready, in order: 1\n  LW-011", "tried: 1\n  LW-002", "LW-104"]),
    "next-free-skips-dropped": ([("### LW-103 ", "### LW-008 "), ("### LW-102 ", "### LW-007 "), ("### LW-101 ", "### LW-006 "),
                                 ("* LW-009 Pay", "* LW-015 Pay")], ["--next"], 0, ["Next free number on Backlog: LW-016"]),
    "one-story": ([], ["--story", "LW-006"], 0, ["Needs: LW-005", "offers a place to the first", "needs LW-005 Change the date (Backlog, M1): In progress"]),
    "no-such-story": ([], ["--story", "LW-777"], 2, ["LW-777 is not in the backlog"]),
    "gate": ([], ["--gate", "M1"], 1, ["M1 Take a booking: 4 of 8 built", "Still to build: 2\n  In progress", "Waiting for somebody: 2", "tried: 1\n  In test: a real card"]),
}
# The same, on epics/: a backlog with epics, and a build order that another tool wrote.
T0103, T0104 = "*M1 · Must · S · Needs: T-0101 · Waits for: P-01*", "*M1 · Should · S · Needs: T-0103*"
EPICS = {
    "epics-as-it-is": ([], [], 0, ["5 stories", "0 problems, 2 notes", "columns of its own", "3 not built yet with no user story, As a ..., I would like to ..., so that ...: T-0103, T-0104, T-0201"]),
    "epics-next": ([], ["--next"], 0, ["2 of 5 built", "Ready, in order: 1\n  T-0201", "tried: 1\n  T-0101", "Waiting only for somebody: 1\n  T-0103", "ask with --free"]),
    "epics-gate": ([], ["--gate", "M1"], 0, ["2 of 4 built", "Waiting for somebody: 2", "tried: 1", "Everything that can be built is built."]),
    "epics-gate-tried": ([], ["--gate", "M1", "--tried"], 1, ["Waiting for somebody: 2", "Something is left."]),
    "epics-gate-to-build": ([], ["--gate", "M2"], 1, ["Still to build: 1\n  Ready | T-0201"]),
    "epics-gate-all-built": ([("*M2 · Must · S · Needs: T-0102*", "*M2 · Must · S · Needs: T-0102 · Done: 3c4d5e6*")], ["--gate", "M2", "--tried"], 0, ["All of it is built."]),
    "epics-gate-in-hand": ([(T0104, "*M1 · Should · S · Needs: T-0103 · Doing: Claude*")], ["--gate", "M1"], 1, ["Still to build: 1\n  In progress: Claude | T-0104"]),
    "epics-gate-broken": ([(T0103, "*M1 · Must · S · Needs: T-0199 · Waits for: P-01*")], ["--gate", "M1"], 1, ["To put right: needs T-0199"]),
    "epics-free": ([], ["--free", "T-E01", "T-E02", "DR", "ADR", "BUG"], 0, ["Next free: T-0105, T-0203, DR-008, ADR-006, BUG-001"]),
    "epics-free-no-such": ([], ["--free", "T-E09"], 2, ["T-E09 is not in the table of epics"]),
    "epics-free-full": ([("### T-0104 ", "### T-0199 ")], ["--free", "T-E01"], 2, ["no number left"]),
    "epics-free-nonsense": ([], ["--free", "b.g"], 2, ["neither an epic"]),
    "epics-missing": ([("| **T-E02** | Door |\n", "")], [], 1, ["T-0201 its epic is not in the table", "1 problems"]),
    "epics-other-letters": ([("### T-0201 ", "### GH-214 ")], [], 0, ["0 problems"]),
    "epics-refuses": ([], ["--write-order"], 2, ["--take-over"]),
    "epics-counted": ([], ["--epics"], 0, ["Epic: Visits: 1 of 4 done, 1 in test\nEpic: Door: 0 of 1 done, 1 ready"]),
    "epics-by-heading-too": ([("### T-0201 ", "# Epic: Door\n\n### T-0901 ")], ["--epics"], 0, ["Epic: Door: 0 of 1 done, 1 ready"]),
}
# The same, on features/: epics and features as headings, and stories as "As a ..., I would like to ..., so that ...".
BOOK = "As a visitor, I would like to pick a time, so that somebody expects me."
FEATURES = {
    "features-as-it-is": ([], [], 1, ["the build order is out of date", "1 problems, 0 notes"]),
    "features-counted": ([], ["--epics"], 0, ["Epic: Visitors: 1 of 3 done, 1 in test, 1 ready\n  Feature: Booking a visit: 1 of 2 done, 1 ready\n  Feature: Arriving: 0 of 1 done, 1 in test\n"
                                              "Epic: Reports: 0 of 1 done, 1 in progress"]),
    "features-one-story": ([], ["--story", "T-0102"], 0, ["In Visitors > Booking a visit", "Ready"]),
    "features-no-user-story": ([(BOOK, "Pick a time.")], [], 1, ["1 not built yet with no user story", ": T-0102", "1 notes"]),
    "features-half-a-user-story": ([(BOOK, "As a visitor, I would like to pick a time.")], [], 1, ["1 not built yet with no user story", ": T-0102"]),
    "features-an-older-wish": ([(BOOK, "As a visitor I need a time so that somebody expects me.")], [], 1, ["1 problems, 0 notes"]),
    "features-no-criteria": ([(" Given a free time, when I pick it,\nthen it is mine.", "")], [], 1, ["T-0102 has no acceptance criteria yet", "1 notes"]),
    "features-under-no-epic": ([("# Epic: Reports", "# Other work")], [], 1, ["1 not built yet and under no epic: T-0104"]),
    "features-other-page": ([("# Epic: Reports", "# Epic: visitors\n\n## feature: ARRIVING")], ["--epics"], 0, ["Epic: Visitors: 1 of 4 done", "Feature: Arriving: 0 of 2 done, 1 in progress, 1 in test"]),
    "features-example": ([("# Epic: Reports", "```\n# Epic: Reports\n```")], ["--epics"], 0, ["Feature: Arriving: 0 of 2 done"]),
    "features-none": ([("# Epic: Visitors", "# Visitors"), ("## Feature: Booking a visit", ""), ("## Feature: Arriving", ""), ("# Epic: Reports", "")], ["--epics"], 2, ["has no epics"]),
}


def digest(folder): return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file())).hexdigest()


def run(folder, args):
    p = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--in", str(folder), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", type=pathlib.Path, required=True)
    work, before, results = ap.parse_args().work, digest(HERE), []
    def case(name, ok, seen): results.append(ok); print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else "\n" + seen))
    for name, (changes, args, code, words) in (CASES | EPICS | FEATURES).items():
        folder = work / name
        shutil.rmtree(folder, ignore_errors=True); shutil.copytree(HERE / ("epics" if name in EPICS else "features" if name in FEATURES else "worked"), folder)
        page = folder / "Backlog.md"; text = page.read_text(encoding="utf-8")
        for old, new in changes:
            assert old in text, (name, old); text = text.replace(old, new, 1)
        page.write_text(text, encoding="utf-8"); was = digest(folder)
        (got, out), again = run(folder, args), run(folder, args)
        case(name, got == code and (got, out) == again and all(w in out for w in words) and digest(folder) == was, f"exit {got}\n{out}")

    # The one write: the owner's own order is kept, a story comes after what it needs, and a second run changes nothing.
    for ends in ("\n", "\r\n"):
        folder = work / ("write-order" if ends == "\n" else "write-order-crlf")
        shutil.rmtree(folder, ignore_errors=True); shutil.copytree(HERE / "worked", folder)
        page = folder / "Backlog.md"; text = page.read_text(encoding="utf-8")
        head, rest = text.split(OPEN, 1); table, tail = rest.split(CLOSE, 1)
        given = f"{head}{OPEN}\n| 1 | LW-006 |\n| 2 | LW-008 |\n| 3 | LW-001 |\n{CLOSE}{tail}".replace("\n", ends).encode()
        page.write_bytes(given)
        first, once = run(folder, ["--write-order"]), page.read_bytes()
        second, twice = run(folder, ["--write-order"]), page.read_bytes()
        rows = [l.split("|")[2].strip(" [").split()[0] for l in once.decode().split(CLOSE)[0].splitlines() if l.startswith("|") and "[LW-" in l]
        outside = [t.split(OPEN)[0] + t.split(CLOSE)[1] for t in (given.decode(), once.decode())]
        case(folder.name, first[0] == second[0] == 0 and once == twice and "already right" in second[1] and outside[0] == outside[1]
             and rows[:5] == ["LW-001", "LW-002", "LW-005", "LW-006", "LW-008"] and (ends == "\n" or b"\n" not in once.replace(b"\r\n", b"")),
             f"{rows}\n{first}\n{second}")
    # Taking over another tool's build order: its order is kept, a milestone has one heading, and every link has its heading.
    folder = work / "take-over"
    shutil.rmtree(folder, ignore_errors=True); shutil.copytree(HERE / "epics", folder)
    page = folder / "Backlog.md"
    page.write_text(page.read_text(encoding="utf-8").replace("Needs: T-0101 · Waits", "Needs: T-0101, T-0201 · Waits"), encoding="utf-8")   # one from a later milestone
    first = run(folder, ["--write-order", "--take-over"]); text = page.read_text(encoding="utf-8"); second = run(folder, ["--write-order"])
    links = re.findall(r"\| \[([A-Z]+-[0-9]+)[^]]*\]\(#([^)]+)\)", text)
    slugs = {re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", h.lower())) for h in re.findall(r"(?m)^### (.+)$", text)}
    case("take-over", [n for n, _ in links] == ["T-0102", "T-0101", "T-0201", "T-0103", "T-0104"] and all(s in slugs for _, s in links)
         and text.count("### M1: A first visit") == 1 and "### M2" not in text and "already right" in second[1] and "from a later milestone" in first[1], f"{links}\n{first}\n{second}")
    folder = work / "no-milestones"
    shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
    (folder / "Backlog.md").write_text(f"{OPEN}\n{CLOSE}\n\n### A-1 One | two\n*Needs: –*\n\n* It works.\n", encoding="utf-8")
    (folder / "Backlog").mkdir(); (folder / "Backlog/Part.md").write_text("### A-2 In a folder\n*Needs: –*\n\n* It works.\n", encoding="utf-8")
    out = run(folder, ["--write-order"]); text = (folder / "Backlog.md").read_text(encoding="utf-8")
    case("no-milestones", out[0] == 0 and "No milestone" not in text and "| 1 | [A-1 One \\| two](#a-1-one--two) |" in text and "| 2 | A-2 In a folder |" in text, f"{out}\n{text}")
    # What another branch has started or built is counted, and named; a gate is of the folder alone; and Git is left as it was.
    folder = work / "branches"
    shutil.rmtree(folder, ignore_errors=True); shutil.copytree(HERE / "worked", folder)
    page = folder / "Backlog.md"; text = page.read_text(encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_DATE": "1790000000 +0000", "GIT_COMMITTER_DATE": "1790000000 +0000"}
    git = lambda *a: subprocess.run(["git", "-c", "user.name=Developer A", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false", *a], cwd=folder, env=env, capture_output=True, text=True, check=True).stdout
    def branch(name, new, start="main"):
        git("checkout", "-q", "-b", name, start); page.write_text(new, encoding="utf-8"); git("commit", "-q", "-a", "-m", "x"); git("checkout", "-q", "main")
    ask = lambda *a: run(folder, list(a))[1]
    git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-q", "-m", "x")
    branch("ideas", text + "\n### LW-300 Not agreed\n*Needs: –*\n\n* It works.\n")
    alone = ask("--next")
    case("branches-an-idea-is-not-progress", "With work on" not in alone and "5 of 15 built" in alone, alone)
    done = text.replace("Doing: Developer A", "Done: abc1234")
    branch("joined", done + "\n### LW-200 New there\n*Needs: –*\n\n* It works.\n")
    branch("group", text.replace(FACTS6, "*M1 · P1 · Needs: LW-002, LW-005 · Doing: Developer B*"))
    seen, gate = ask("--next"), run(folder, ["--gate", "M1"])
    case("branches-joined", "6 of 16 built\nWith work on joined, group that this folder does not have yet" in seen and "In progress: 1\n  LW-006" in seen, seen)
    case("branches-one-story", "In progress: Developer B" in ask("--story", "LW-006") and "needs LW-005 Change the date (Backlog, M1): Done" in ask("--story", "LW-006"), ask("--story", "LW-006"))
    case("branches-gate-is-the-folder", gate[0] == 1 and "4 of 8 built" in gate[1] and "Counted in this folder alone: there is more on joined, group" in gate[1], gate[1])
    checked = run(folder, [])
    case("branches-counted", checked[0] == 0 and "16 stories on 1 page" in checked[1] and "0 problems" in checked[1] and git("status", "--porcelain") == "", checked[1])
    page.write_text(text.replace(FACTS6, "*M1 · P1 · Could · Needs: LW-002, LW-005*"), encoding="utf-8")
    case("branches-never-taken-back", "6 of 16 built" in ask("--next") and "In progress: Developer B" in ask("--story", "LW-006"), ask("--next"))
    git("checkout", "-q", "--", "."); git("merge", "-q", "--ff-only", "joined"); git("branch", "-q", "-D", "group")
    case("branches-merged", "6 of 16 built" in ask("--next") and "With work on" not in ask("--next"), ask("--next"))
    case("the fixture is as it was", digest(HERE) == before, "")
    print(f"{len(results)} cases, {results.count(False)} FAIL")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
