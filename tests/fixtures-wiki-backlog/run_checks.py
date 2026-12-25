"""Runs the wiki-backlog script on the invented conversion and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-wiki-backlog/run_checks.py --work <an empty scratch folder>

Each case copies worked/, changes one thing, runs the script twice and expects the same output both times, a given exit
code and given words. The fixture itself is never written to. Exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, hashlib, json, pathlib, shutil, subprocess, sys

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
    "no-checks-said": ([("* Works with no signal once opened.\n* Shows who has arrived.", "")], ["--next"], 0, ["LW-011 The guide's list (Backlog, M2) - no checks yet"]),
    "no-marks": ([(CLOSE, "")], ["--write-order"], 2, ["Backlog.md needs one"]),
    "another-table": ([("| # | Story | Milestone | Where it stands |", "| Story | Size | Owner | Gate |")], [], 0, ["columns of its own"]),
    "another-table-kept": ([("| # | Story | Milestone | Where it stands |", "| Story | Size | Owner | Gate |")], ["--write-order"], 2, ["something else writes it"]),
    "next": ([], ["--next"], 0, ["In progress: 1\n  LW-005", "Ready, in order: 1\n  LW-011", "tried: 1\n  LW-002", "LW-104"]),
    "next-free-skips-dropped": ([("### LW-103 ", "### LW-008 "), ("### LW-102 ", "### LW-007 "), ("### LW-101 ", "### LW-006 "),
                                 ("* LW-009 Pay", "* LW-015 Pay")], ["--next"], 0, ["Next free number on Backlog: LW-016"]),
    "one-story": ([], ["--story", "LW-006"], 0, ["Needs: LW-005", "offers a place to the first", "needs LW-005 Change the date (Backlog, M1): In progress"]),
    "no-such-story": ([], ["--story", "LW-777"], 2, ["LW-777 is not in the backlog"]),
    "gate": ([], ["--gate", "M1"], 1, ["M1 Take a booking: 3 of 8 done", "In test: a real card payment"]),
}


def digest(folder): return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file())).hexdigest()


def run(folder, args):
    p = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--in", str(folder), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", type=pathlib.Path, required=True)
    work, before, results = ap.parse_args().work, digest(HERE), []
    def case(name, ok, seen): results.append(ok); print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else "\n" + seen))
    for name, (changes, args, code, words) in CASES.items():
        folder = work / name
        shutil.rmtree(folder, ignore_errors=True); shutil.copytree(HERE / "worked", folder)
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
        rows = [l.split("|")[2].split()[0] for l in once.decode().split(CLOSE)[0].splitlines() if l.startswith("|") and " LW-" in l]
        outside = [t.split(OPEN)[0] + t.split(CLOSE)[1] for t in (given.decode(), once.decode())]
        case(folder.name, first[0] == second[0] == 0 and once == twice and "already right" in second[1] and outside[0] == outside[1]
             and rows[:5] == ["LW-001", "LW-002", "LW-005", "LW-006", "LW-008"] and (ends == "\n" or b"\n" not in once.replace(b"\r\n", b"")),
             f"{rows}\n{first}\n{second}")
    case("the fixture is as it was", digest(HERE) == before, "")
    print(f"{len(results)} cases, {results.count(False)} FAIL")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
