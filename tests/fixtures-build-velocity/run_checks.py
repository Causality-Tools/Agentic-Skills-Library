"""Runs the build-velocity script on made-up histories and sessions. Everything here is synthetic.

    python3 -I tests/fixtures-build-velocity/run_checks.py --work <an empty scratch folder>

Exit 1 if any case fails.
"""
import argparse, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "skills/build-velocity"
SCRIPT, PAGE = ROOT / "scripts/measure.py", (ROOT / "assets/Velocity.md").read_text(encoding="utf-8")
READY = PAGE.replace("Goal: ? minutes · Limit: ? minutes", "Goal: 20 minutes · Limit: 40 minutes")
T0 = 1_790_000_000
failed = 0


def history(minutes, first="Start of it all"):
    """A story for each number. None is a commit that is no story, ten minutes long. The first commit is no story."""
    at, out, n = T0, [f"@{T0} {'a' * 7} {first}"], 0
    for i, m in enumerate(minutes):
        at += (m if m is not None else 10) * 60; n += m is not None
        out += [f"@{at} {i + 1:07x} " + (f"XY-{n:03d} Something" if m is not None else "Tidy a tool"), "", "100\t2\tsrc/a.ts", "50\t0\tsrc/a.test.ts", "-\t-\tlogo.png", "30\t0\tREADME.md"]
    return "\n".join(out) + "\n"


def run(*args, text=""):
    r = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *map(str, args)], input=text, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr


def case(name, got, code, *words, no=()):
    global failed
    wrong = [f"exit {got[0]}, not {code}"] * (got[0] != code) + [f"does not say: {w}" for w in words if w not in got[1]] + [f"says: {w}" for w in no if w in got[1]]
    failed += bool(wrong); print("FAIL" if wrong else "ok  ", name, *wrong); print(got[1]) if wrong else None


def main():
    p = argparse.ArgumentParser(); p.add_argument("--work", required=True); work = pathlib.Path(p.parse_args().work); page = work / "Velocity.md"
    look = lambda *a, text: run("--commits", "-", *a, text=text)
    case("counts", look(text=history([10] * 8 + [40])), 0, "10 commits, 9 stories, 9 of them timed", "middle 10, average 13, shortest 10, longest 40", "1 stories, with 33%", "first third 0.50", "fewer than 10")
    case("work between two stories counts in the second", look(text=history([10, None, 10])), 0, "longest 20")
    case("a break is not timed", look(text=history([10, 500, 10])), 0, "3 stories, 2 of them timed", "longest 10")
    case("a break before a commit that is no story", look(text=history([10, 10]).replace(f"@{T0} ", f"@{T0 - 90000} ")), 0, "2 stories, 1 of them timed")
    case("a first commit that is a story", look(text=history([10], first="XY-900 First")), 0, "2 stories, 1 of them timed")
    case("nothing of a commit is printed", look(text=history([10] * 12)), 0, no=("Something", "XY-", "src/"))
    case("no commits", look(text="hello"), 2, "no commits")
    case("no figures given", run(), 2, "give it --commits or --session")

    keep = lambda minutes, left, found=0: look("--record", page, "--left", left, "--found", found, text=history(minutes))
    rows = lambda: [[c.strip() for c in l.strip()[1:-1].split("|")] for l in page.read_text(encoding="utf-8").splitlines() if l.startswith("| 20")]
    explain = lambda: page.write_text(page.read_text(encoding="utf-8").replace("|  |\n\n<!-- /", "| A made-up reason |\n\n<!-- /"), encoding="utf-8")
    page.write_text(PAGE, encoding="utf-8"); case("no goal yet", keep([10] * 10, 50), 2, "no goal yet"); assert page.read_text(encoding="utf-8") == PAGE
    page.write_text(READY, encoding="utf-8"); h = [10] * 10
    case("the start", keep(h, 60), 0, "Start: middle 10", "About 10 hours left, for 60 stories")
    before = page.read_text(encoding="utf-8"); case("asked twice", keep(h, 60), 0, "0 of 5 stories", "Nothing added"); h += [10] * 4
    case("too soon", keep(h, 56), 0, "4 of 5 stories"); assert page.read_text(encoding="utf-8") == before
    h += [10]; case("on goal", keep(h, 55), 0, "On goal: middle 10", "slipped +0.0 hours", no=("added to the backlog",))
    h += [50] * 5; case("slipping", keep(h, 50), 0, "Slipping: middle 50", "5 of 5 stories over 40", "slipped +", "write both in the last column")
    h += [48] * 5; case("slipping twice running, the first with no reason, stops nothing", keep(h, 45), 0, "Slipping: middle 48", "with no reason yet", no=("STOP",)); explain()
    h += [30] * 5; case("improving", keep(h, 40), 0, "Improving: middle 30")
    for left in (35, 30, 25): h += [12] * 5; last = keep(h, left)
    case("three on goal", last, 0, "On goal", "suggest lowering it")
    h += [12] * 5; case("three on goal, but a fault got through", keep(h, 20, found=1), 0, "On goal", no=("lowering it",))
    h += [12] * 3 + [60, 12]; case("one slow story is allowed", keep(h, 15), 0, "On goal", "1 of 5 stories over 40")
    h += [12] * 3 + [60, 60]; case("two are not", keep(h, 10), 0, "Slipping: middle 12", "2 of 5 stories over 40"); explain()
    h += [12] * 5; case("hours left come from the last twenty stories", keep(h, 60), 0, "About 19 hours left")
    h += [12] * 5; case("stories added", keep(h, 70), 0, "with 15 stories added to the backlog")
    h += [12] * 5; case("quick, but faults got through", keep(h, 27, found=2), 0, "Check too small", no=("lowering it",)); explain()
    ok = [r[11] for r in rows()] == ["Start", "On goal", "Slipping", "Slipping", "Improving", "On goal", "On goal", "On goal", "On goal", "On goal", "Slipping", "On goal", "On goal", "Check too small"] and all(len(r) == 13 for r in rows())
    text = page.read_text(encoding="utf-8"); case("the page: every row in order, and nothing else changed", (0 if ok and text.split("| 20")[0] == READY.split("\n<!-- /velocity")[0] and text.endswith("\n<!-- /velocity -->\n") else 1, str(rows())), 0)
    case("history was rewritten", look("--record", page, "--left", 1, "--found", 0, text=history([10] * 3)), 2, "is not in this history")
    case("left and found are needed", look("--record", page, text=history([10])), 2, "needs --commits, --left and --found")

    # Gates have minutes of their own.
    log = work / "gates.log"; log.write_text(f"# began, ended\n{T0 + 1260} {T0 + 1260 + 9000} shut\n{T0 + 1300},{T0 + 2000} open\n", encoding="utf-8")
    case("a gate is no part of a story", look("--gates", log, text=history([10, 10, 170])), 0, "3 of them timed", "longest 20", "gates took 150 minutes")
    page.write_text(READY, encoding="utf-8"); case("a gate on the page", look("--record", page, "--left", 5, "--found", 0, "--gates", log, text=history([10, 10, 170])), 0, "gates took 150 minutes, in no story's time"); assert rows()[0][5] == "20" and rows()[0][12] == "Gates: 150 minutes."
    log.write_text("yesterday\n", encoding="utf-8"); case("a gate that cannot be read", look("--gates", log, text=history([10])), 2, "line 1 of the gates")

    # Three groups at once: branches b and c left at 0, and are joined later than some of a's work.
    c = lambda m, h, parents, title: f"@{T0 + m * 60} {h * 7} [{' '.join(p * 7 for p in parents)}] {title}\n\n10\t0\tsrc/a.ts\n"
    first = c(0, "0", "", "Start of it all") + c(30, "1", "0", "XY-001 One")
    later = first.replace(c(30, "1", "0", "XY-001 One"), "") + c(20, "2", "0", "XY-002, XY-003 and XY-004: three") + c(30, "1", "0", "XY-001 One") + c(50, "3", "0", "XY-005 Five") + c(55, "4", "3", "XY-005 mended") + c(60, "5", "124", "Two groups joined")
    side = lambda *a, text: look("--together", *a, text=text)
    case("together", side(text=later), 0, "6 commits, 5 stories joined in 1.0 hours", "each story joined: 12, or 5.0 stories an hour", "no story finished: 20 minutes")
    case("together, with no parents", side(text=history([10])), 2, "needs each commit's parents")
    case("one at a time, with parents in it", look(text=later), 0, "6 commits, 3 stories")
    page.write_text(READY, encoding="utf-8"); case("together: the start", side("--record", page, "--left", 9, "--found", 0, text=first), 0, "Start: 30 minutes for each story joined")
    more = later.replace("XY-005 Five", "XY-005 & XY-006 Five")
    case("together: work older than the last row, joined after it, counts", side("--record", page, "--left", 4, "--found", 0, text=more), 0, "On goal: 6 minutes for each story joined"); assert rows()[1][1:6] == ["5" * 7, "5", "6", "6", "20"] and rows()[1][12] == "Side by side.", rows()
    case("together: asked twice", side("--record", page, "--left", 4, "--found", 0, text=more), 0, "0 of 5 stories", "Nothing added")
    case("together: a break", side(text=later + c(400, "6", "5", "XY-009 Nine")), 0, "1 breaks", "6 stories joined in 1.0 hours")

    # What is no story: a bug's number, a decision's, and a story that is named again.
    mixed = c(0, "0", "", "Start of it all") + c(10, "1", "0", "XY-001 One") + c(20, "2", "1", "BUG-001: a mend") + c(30, "3", "2", "XY-001: mended again") + c(40, "4", "3", "TD-004 A decision") + c(50, "5", "4", "ZZ-009 Not on the backlog") + c(60, "6", "5", "XY-002 Two")
    case("bugs, decisions and mends are no stories", look(text=mixed), 0, "3 stories, 3 of them timed", "longest 40"); case("the same, together", side(text=mixed), 0, "3 stories joined in 1.0 hours")
    wiki = work / "wiki"; wiki.mkdir(); (wiki / "Backlog-Shop.md").write_text("# Epic: Shop\n\n### XY-001 One\n*M1*\n\n### XY-002 Two\n*M1*\n", encoding="utf-8")
    case("only what is on the backlog", side("--backlog", wiki, text=mixed), 0, "2 stories joined in 1.0 hours"); case("no backlog there", look("--backlog", work / "nowhere", text=mixed), 2, "no story was found")
    case("a pattern with no number", look("--story", "feat:", text=mixed.replace("XY-001", "feat:").replace("XY-002", "feat:")), 0, "7 commits, 3 stories")

    at = lambda s: f"2026-01-01T10:{s // 60:02d}:{s % 60:02d}.000Z"; use = {"input_tokens": 1000, "cache_read_input_tokens": 49000}
    call = lambda s, i, name, command: {"type": "assistant", "timestamp": at(s), "uuid": f"a{i}", "message": {"id": f"m{i}", "usage": use, "content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": {"command": command}}]}}
    back = lambda s, i, text="SECRET": {"type": "user", "timestamp": at(s), "uuid": f"b{i}", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": text}]}}
    lines = [{"type": "user", "timestamp": at(0), "uuid": "u", "message": {"content": "SECRET"}}, call(600, 1, "Bash", "npm run test"), call(600, 2, "Bash", "cargo build"), back(1200, 1), back(1200, 2, "x" * 30000),
             {"type": "user", "timestamp": at(1800), "uuid": "c", "isCompactSummary": True, "message": {"content": "SECRET"}}]
    s = work / "s.jsonl"; s.write_text("\n".join(map(json.dumps, [*lines, lines[1]])) + "\nnot json\n", encoding="utf-8")
    case("a session", run("--session", s), 0, "0.5 h of work: a tool running 0.2 h (33%), Claude writing and thinking 0.3 h (67%)", "tests and checks: 0.2 h in 1 uses", "build and lint: 0.2 h in 1 uses", "carried on: 1 times", "50 thousand", "over 20,000 characters: 1", no=("SECRET", "npm"))
    s.write_text("{}\n", encoding="utf-8"); case("not a session", run("--session", s), 2, "not a Claude Code session")
    print(f"{failed} FAIL"); sys.exit(bool(failed))


main()
