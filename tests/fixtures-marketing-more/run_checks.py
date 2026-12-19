"""Runs check_announcement.py and check_calendar.py on the invented marketing material and on broken copies of it.

    python3 -I tests/fixtures-marketing-more/run_checks.py --work <an empty scratch folder>

Each case copies given/ into <work>/<case>/, changes one thing, runs a script twice, expects the same output both
times, a given exit code and given words in the output. The fixture itself is never written to. Prints one line a
case and a count; exit 1 if any case fails. Everything here is invented.
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
ANN, CAL = SKILLS / "launch-announcement/scripts/check_announcement.py", SKILLS / "content-calendar/scripts/check_calendar.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
TODAY = TRUTH["as_of"]

# A clean draft, as the skill would leave it once the two 2.4 claims below were approved by the person.
NEW_CLAIMS = """| C-020 | Version 2.4 matches one invoice against up to 10 purchase orders | Release notes 2.4, section New | release-notes-2.4.md, read 2027-01-25 | Morgan Fairbrook (Head of Product) | 2027-01-25 | 2027-07-31 |
| C-021 | Version 2.4 sends each supplier's unmatched invoices to that supplier's owner | Release notes 2.4, section New | release-notes-2.4.md, read 2027-01-25 | Morgan Fairbrook (Head of Product) | 2027-01-25 | 2027-07-31 |
"""
CLEAN = """# Announcement: Brindleway Sync 2.4

| field | value |
|---|---|
| release | 2.4 |
| audience | Finance team leads |
| message | M1 |
| available from | 2027-02-17 |
| publish on | 2027-02-17 |
| sources | release-notes-2.4.md read 2027-01-25; Claims-and-Proof read 2027-01-25; P-001 |
| approver | Morgan Fairbrook (Head of Product) |
| approved | |

## The change

One invoice can now be matched against up to 10 purchase orders [C-020].

## Version: blog (limit 600 words)

Split invoices no longer wait for someone to match them by hand. From version 2.4 one invoice can be matched
against up to 10 purchase orders [C-020]. Invoices that do not match now go to the owner of that supplier [C-021].

"Exceptions now go straight to the clerk who can clear them." [C-022]

Offline mode for the mobile app is not in this release.

## Version: newsletter (limit 150 words)

Version 2.4 matches one invoice against up to 10 purchase orders [C-020]. Available from 17 February 2027.

## Version: social post (limit 280 characters)

Brindleway Sync 2.4 matches one invoice against up to 10 purchase orders [C-020]. Read more on our blog.

## Left out

| wanted | why it is not said | what would let us say it |
|---|---|---|
| A market comparison | no approved claim | a public comparison, approved |
"""
QUOTE = "| C-022 | \"Exceptions now go straight to the clerk who can clear them.\" (finance manager, Kettlemoor Foods) | Permission P-001 covers words for web pages, email and social posts | Customer-Stories, P-001; stories/kettlemoor-foods/permission.md | Morgan Fairbrook (Head of Product) | 2027-01-25 | 2027-09-01 |\n"
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def project(work, name):
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    shutil.copytree(HERE / "given", root)
    reg = root / "wiki/Claims-and-Proof.md"
    t = reg.read_text(encoding="utf-8")
    reg.write_text(t.replace("\n\n## Gaps", "\n" + NEW_CLAIMS.rstrip("\n") + "\n" + QUOTE.rstrip("\n") + "\n\n## Gaps"), encoding="utf-8")
    (root / "launches/2.4").mkdir(parents=True)
    (root / "launches/2.4/announcement.md").write_text(CLEAN, encoding="utf-8")
    return root


def case(name, script, args, root, code, *words):
    first, second = run(script, *args, cwd=root), run(script, *args, cwd=root)
    problems = []
    if first != second: problems.append("two runs differ")
    if first[0] != code: problems.append(f"exit {first[0]}, expected {code}")
    problems += [f"no '{w}' in the output" for w in words if w not in first[1]]
    results.append((name, problems, first[1]))
    print(("FAIL " if problems else "ok   ") + name + "".join(f"\n       - {p}" for p in problems))


def edit(path, old, new):
    t = path.read_text(encoding="utf-8"); assert old in t, (path.name, old)
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); a = ap.parse_args()
    work = pathlib.Path(a.work).resolve(); work.mkdir(parents=True, exist_ok=True)
    ann = lambda: ["--in", "launches/2.4/announcement.md", "--register", "wiki/Claims-and-Proof.md",
                   "--notes", "release-notes-2.4.md", "--withheld", "private/withheld-customers.txt", "--today", TODAY]
    A = "launches/2.4/announcement.md"

    r = project(work, "ann-clean"); case("announcement: clean draft passes, not yet approved", ANN, ann(), r, 0, "0 FAIL", "not approved")
    case("announcement: no release notes given", ANN, [x for x in ann() if x not in ("--notes", "release-notes-2.4.md")], r, 0, "no --notes", "0 FAIL")
    breaks = [
        ("superlative asked for", "Split invoices", "Brindleway is now the fastest invoice matching on the market. Split invoices", "wording", "fastest"),
        ("expired claim cited", "Read more on our blog.", "Matching is 30% faster than 2.2 [C-004]. Read more on our blog.", "C-004 lacks", "review"),
        ("unapproved claim cited", "Read more on our blog.", "It cuts month-end close by two days [C-006]. Read more on our blog.", "C-006 lacks", "approved by"),
        ("figure without an id", "Read more on our blog.", "Matching is 30% faster than 2.2. Read more on our blog.", "figure", "comparison"),
        ("quotation with no permission", "Offline mode", "\"Brindleway cut our month-end in half, we could not go back\" says Harbourline Freight.\n\nOffline mode", "quotation", "withheld"),
        ("old publish date", "| publish on | 2027-02-17 |", "| publish on | 2027-02-03 |", "dates", "before available from"),
        ("social post too long", "Read more on our blog.", "Read more on our blog. " + "It is a release that finance team leads will want to read about in full. " * 4, "length", "over its limit of 280"),
        ("placeholder left", "Read more on our blog.", "Read more on our blog. {{link}}", "placeholder", "FAIL"),
        ("date not from the notes", "Available from 17 February 2027.", "Available from 3 February 2027.", "a date (3 February 2027)", "0 FAIL"),
        ("slipped feature announced", "Offline mode for the mobile app is not in this release.", "Offline mode is here.", "slipped", "offline mode"),
        ("customers' wishes claimed", "Read more on our blog.", "Customers asked for it more than anything. Read more on our blog.", "wording", "more than anything"),
    ]
    for label, old, new, *words in breaks:
        r = project(work, "ann-" + re.sub(r"\W+", "-", label)); edit(r / A, old, new)
        case("announcement: " + label, ANN, ann(), r, 0 if "0 FAIL" in words else 1, *words)
    reg_breaks = [
        ("test stand-in as approver", "| Morgan Fairbrook (Head of Product) | 2027-01-25 | 2027-07-31 |\n| C-021",
         "| TEST STAND-IN for Morgan Fairbrook | 2027-01-25 | 2027-07-31 |\n| C-021", "C-020 lacks", "test stand-in"),
        ("no review by date", "| 2027-01-25 | 2027-07-31 |\n| C-022", "| 2027-01-25 | |\n| C-022", "C-021 lacks", "review by (blank"),
        ("quoted words with no permission id", "| Permission P-001 covers words for web pages, email and social posts | Customer-Stories, P-001; stories/kettlemoor-foods/permission.md |",
         "| The customer said it | Call notes |", "quotation", "no permission id"),
    ]
    for label, old, new, *words in reg_breaks:
        r = project(work, "ann-" + re.sub(r"\W+", "-", label)); edit(r / "wiki/Claims-and-Proof.md", old, new)
        case("announcement: " + label, ANN, ann(), r, 1, *words)
    r = project(work, "ann-no-register"); (r / "wiki/Claims-and-Proof.md").unlink()
    case("announcement: register missing, could not run", ANN, ann(), r, 2, "could not run")

    cal = ["--in", "marketing/calendar.csv", "--dates", "marketing/dates.csv", "--messages", "wiki/Messages.md",
           "--register", "wiki/Claims-and-Proof.md", "--today", TODAY]
    r = project(work, "cal-given")
    case("calendar: the given calendar", CAL, cal, r, 1, *TRUTH["content_calendar"]["script_finds"])
    r = project(work, "cal-release-moved")
    edit(r / "marketing/dates.csv", "2027-02-03,release-notes-2.4.md,2026-12-01", "2027-02-17,release-notes-2.4.md,2027-01-25")
    case("calendar: the release date corrected", CAL, cal, r, 1, "I-001: dates: publishes 2027-02-03, before the release", "I-002: dates: publishes 2027-02-03")
    r = project(work, "cal-clean")
    edit(r / "marketing/dates.csv", "2027-02-03,release-notes-2.4.md,2026-12-01", "2027-02-17,release-notes-2.4.md,2027-01-25")
    c = r / "marketing/calendar.csv"
    for old, new in [("2027-01-27,2027-02-03,D-01", "2027-02-10,2027-02-17,D-01"), ("2027-01-28,2027-02-03,D-01", "2027-02-10,2027-02-17,D-01"),
                     (",,2027-02-05,2027-02-10,,,idea", ",Content writer,2027-02-05,2027-02-11,,,idea"), (",C-006,drafting", ",,drafting"),
                     ("Lowest price,article,blog,Content writer,2027-02-15,2027-02-24,,C-009", "M3,article,blog,Content writer,2027-02-15,2027-02-24,,C-007"),
                     ("D-02,C-004", "D-02,C-001"), ("2027-01-15,2027-01-29,,,drafting", "2027-01-15,2027-01-29,,,approved"),
                     ("2027-02-01,2027-02-22,D-01", "2027-02-10,2027-02-23,D-01")]:
        edit(c, old, new)
    (r / "marketing/content-calendar.json").write_text(json.dumps(TRUTH["content_calendar"]["settings"]), encoding="utf-8")
    case("calendar: every finding fixed", CAL, cal + ["--config", "marketing/content-calendar.json"], r, 0, "0 FAIL", "balance")
    r = project(work, "cal-lead"); (r / "lead.json").write_text('{"lead_days": 7}', encoding="utf-8")
    case("calendar: a draft due inside a longer lead", CAL, cal + ["--config", "lead.json"], r, 1, "I-002: slipping: draft due 6 days before publishing")
    r = project(work, "cal-future-check"); edit(r / "marketing/dates.csv", "2027-03-09,the forum's own programme page,2027-01-20", "2027-03-09,the forum's own programme page,2027-02-20")
    case("calendar: a check dated in the future", CAL, cal, r, 1, "D-02: dates", "in the future")
    r = project(work, "cal-stand-in"); edit(r / "wiki/Claims-and-Proof.md", "| Morgan Fairbrook (Head of Product) | 2026-10-03 | 2027-10-01 |", "| TEST STAND-IN | 2026-10-03 | 2027-10-01 |")
    case("calendar: a test stand-in as approver", CAL, cal, r, 1, "I-001: claims: C-001 lacks", "test stand-in")
    r = project(work, "cal-bad-column"); edit(r / "marketing/calendar.csv", ",owner,", ",lead,")
    case("calendar: a column missing, could not run", CAL, cal, r, 2, "could not run", "owner")

    bad = sum(bool(p) for _, p, _ in results)
    print(f"{len(results)} cases, {bad} FAIL")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
