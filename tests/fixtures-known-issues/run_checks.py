"""Runs the known-issues script on made-up pages. Everything here is synthetic.

    python3 -I tests/fixtures-known-issues/run_checks.py --work <an empty scratch folder>

Exit 1 if any case fails.
"""
import argparse, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "skills/known-issues"
SCRIPT, PAGE = ROOT / "scripts/issues.py", (ROOT / "assets/Known-Issues.md").read_text(encoding="utf-8")
failed = 0


def run(*args):
    r = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True); return r.returncode, r.stdout + r.stderr


def case(name, got, code, *words, no=()):
    global failed
    wrong = [f"exit {got[0]}, not {code}"] * (got[0] != code) + [f"does not say: {w}" for w in words if w not in got[1]] + [f"says: {w}" for w in no if w in got[1]]
    failed += bool(wrong); print("FAIL" if wrong else "ok  ", name, *wrong); print(got[1]) if wrong else None


def main():
    p = argparse.ArgumentParser(); p.add_argument("--work", required=True); work = pathlib.Path(p.parse_args().work); page = work / "Known-Issues.md"; n = 0

    def look(text, *a):
        page.write_text(text, encoding="utf-8"); return run("--in", page, *a)

    row = lambda i, bad, state, story="SH-001", says="A basket forgot an apple": f"| BUG-{i:03d} | {bad} | {says} | Basket | {story} | A walk | {state} |\n"
    case("the empty page", look(PAGE), 2, "no fault was found")
    case("open and closed", look(PAGE + row(1, "Harm", "Open") + row(2, "Rough", "Mended abc1234") + row(3, "Wrong", "Accepted: Ash") + row(4, "Wrong", "") + row(5, "Rough", "Same as BUG-004") + row(6, "Rough", "Not a fault: meant")), 0, "6 faults, 2 open: 1 Harm, 1 Wrong")
    case("bold, small letters and reopened", look(PAGE + row(1, "**Harm**", "**open**") + row(2, "Rough", "Reopened")), 0, "2 open: 1 Harm, 1 Rough")
    case("worst first", look(PAGE + row(1, "Test", "Open") + row(2, "Rough", "Open") + row(3, "Wrong", "Open") + row(4, "Harm", "Open")), 0, "1 Harm, 1 Wrong, 1 Rough, 1 Test")
    case("a row that says too little", look(PAGE + row(1, "", "Open") + row(2, "Harm", "Open", story="")), 1, "BUG-001 does not say how bad", "BUG-002 names no story")
    case("one number twice", look(PAGE + row(1, "Harm", "Open") + row(1, "Harm", "Open")), 1, "1 faults, 1 open", "BUG-001 is on two rows")
    case("examples are not faults", look(PAGE + row(1, "Harm", "Open") + "\n```\n" + row(2, "Harm", "Open") + "```\n<!--\n" + row(3, "Harm", "Open") + "-->\n"), 0, "1 faults, 1 open")
    case("list one kind", look(PAGE + row(1, "Harm", "Open") + row(2, "Rough", "Open", says="Too [slow](x.md)"), "--list", "rough"), 0, "BUG-002 | Rough | SH-001 | Too slow", "1 open", no=("BUG-001",))
    case("a fault that names another", look(PAGE + row(1, "Harm", "Open") + row(2, "Rough", "Open", says="As BUG-001"), "--list", "SH-001"), 0, "2 open")
    old = "| ID | Level | What was wrong | The fix |\n|---|---|---|---|\n"
    case("no column for the state: the last cell", look(old + "| BUG-1 | Wrong | SH-002 was slow | **Open.** Later |\n| BUG-2 | Wrong | SH-002 was red | Now blue |\n"), 0, "2 faults, 1 open: 1 Wrong")
    case("no column for the state: the heading", look("## Open\n\n" + old + "| BUG-1 | Wrong | SH-002 was slow | |\n\n## Closed\n\n" + old + "| BUG-2 | Wrong | SH-002 was red | |\n"), 0, "2 faults, 1 open")
    case("a bar in a cell, and Windows line ends", look((PAGE + row(1, "Harm", "Open", says="a \\| b")).replace("\n", "\r\n")), 0, "1 open: 1 Harm")
    case("only some letters", look(PAGE + row(1, "Harm", "Open") + "\n| ID | Level |\n|---|---|\n| RISK-1 | High |\n", "--prefix", "BUG"), 0, "1 faults")

    wiki = work / "wiki"; wiki.mkdir()
    story = lambda n, title, facts: f"### SH-{n:03d} {title}\n*M1 · Must · S · {facts}*\n\nAs a shopper, I would like to {title.lower()}, so that I can eat.\n\nAcceptance criteria:\n* Given a shop, then it works.\n\n"
    pages = "# Epic: Baskets\n\n" + story(1, "Fill a basket", "Needs: – · Done: 1a2b3c4") + story(2, "Empty a basket", "Needs: SH-001 · Then: P-01 · Done: 1a2b3c5") + "# Epic: Paying\n\n" + story(3, "Pay", "Needs: SH-001")
    (wiki / "Backlog.md").write_text(pages, encoding="utf-8")
    rows = PAGE + row(1, "Harm", "Open") + row(2, "Rough", "Open", story="SH-003") + row(3, "Wrong", "Mended abc1234", story="SH-003")
    case("for each epic", look(rows, "--backlog", wiki), 0, "2 of 2 built, 1 open (1 Harm) - every story is built", "0 of 1 built, 1 open (1 Rough)")
    case("a story that the backlog lacks", look(PAGE + row(1, "Harm", "Open", story="SH-900"), "--backlog", wiki), 1, "In no epic: 1 open", "BUG-001 names no story")
    case("a fault of a whole epic", look(PAGE + row(1, "Harm", "Open", story="paying"), "--backlog", wiki), 0, "Paying: 0 of 1 built, 1 open (1 Harm)")
    case("list one epic", look(rows, "--backlog", wiki, "--list", "Paying"), 0, "BUG-002", "1 open", no=("BUG-001",))
    none = work / "none"; none.mkdir(); (none / "Backlog.md").write_text("Nothing yet.\n", encoding="utf-8")
    case("a backlog with no stories", look(rows, "--backlog", none), 2, "no story could be read")
    look(rows); before = page.read_bytes(), (wiki / "Backlog.md").read_bytes(); run("--in", page, "--backlog", wiki)
    case("changes nothing", (int(before != (page.read_bytes(), (wiki / "Backlog.md").read_bytes())), ""), 0)
    case("no such page", run("--in", work / "nothing.md"), 2, "no such page")
    print(f"\n{failed} FAIL"); return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
