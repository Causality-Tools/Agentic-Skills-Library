"""Runs the reporting scripts (read_transcript, log_status, check_facts, check_style, build_docx) on the invented
project in handover/ and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-reporting/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/, changes one thing, runs a script twice, and expects the same output
both times, a given exit code and given words. The fixture itself is never written to. Prints one line a case and
a count; exit 1 if any case fails. Everything here is invented.
"""
import argparse, csv, json, pathlib, re, shutil, subprocess, sys, zipfile

HERE = pathlib.Path(__file__).resolve().parent
H = HERE / "handover"
SK = HERE.parent.parent / "skills"
READ, LOG = SK / "meeting-follow-up/scripts/read_transcript.py", SK / "weekly-update/scripts/log_status.py"
FACTS, STYLE, BUILD = (SK / "plain-report/scripts" / n for n in ("check_facts.py", "check_style.py", "build_docx.py"))
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
WEEK = TRUTH["week"]
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def case(name, script, args, cwd, code, words=(), absent=()):
    c1, o1 = run(script, *args, cwd=cwd)
    c2, o2 = run(script, *args, cwd=cwd)
    bad = [f"exit {c1}, expected {code}"] if c1 != code else []
    bad += ["output differs on a second run"] if (c1, o1) != (c2, o2) else []
    bad += [f"no '{w}'" for w in words if w not in o1] + [f"'{w}' present" for w in absent if w in o1]
    results.append((name, bad, o1))


def project(work, name, log="log-after"):
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    (root / "project").mkdir(parents=True)
    shutil.copy(H / "people.csv", root / "project/people.csv")
    shutil.copytree(H / "received", root / "project/received")
    shutil.copytree(H / log, root / "project/log")
    for f, folder in (("partner-data-workshop.vtt", "2027-03-09-partner-data-workshop"),
                      ("case-system-check-in.txt", "2027-03-11-case-system-check-in"), ("standup-2027-03-10.txt", "2027-03-10-standup")):
        run(READ, "--in", f"project/received/{f}", "--out", f"project/meetings/{folder}", "--people", "project/people.csv", cwd=root)
    run(LOG, "--log", "project/log", "--from", WEEK["from"], "--to", WEEK["to"], "--out", "project/updates/2027-03-12",
        "--people", "project/people.csv", "--code", "project/received/merges.txt", cwd=root)
    return root


def example(root, kind, change=None):
    """Copies an example into the project, with one change (old, new) applied to its draft."""
    src, dst = H / "examples" / kind, root / "ex" / kind
    shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
    draft = next(dst.glob(f"{kind}.md"))
    if change:
        t = draft.read_text(encoding="utf-8"); assert change[0] in t, (kind, change[0]); draft.write_text(t.replace(change[0], change[1], 1), encoding="utf-8")
    sources = [dst / "sources.csv"] + sorted(dst.glob("facts-*.csv"))
    if kind == "weekly-update": sources.append(root / "project/updates/2027-03-12/facts.csv")
    log = dst / "log" if (dst / "log").is_dir() else root / "project/log"
    return draft, sources, log


def facts_case(work, name, kind, change, code, words=()):
    root = project(work, name, "examples/follow-up/log" if kind == "follow-up" else "log-after")
    draft, sources, log = example(root, kind, change)
    case(name, FACTS, ["--in", draft, "--sources", *sources, "--log", log, "--people", "project/people.csv"], root, code, words)


def style_case(work, name, kind, change, code, words=(), style=None, pronouns=None):
    root = work / name; shutil.rmtree(root, ignore_errors=True); root.mkdir(parents=True)
    draft, _, _ = example(root, kind, change)
    extra = []
    if style: (root / "style.json").write_text(json.dumps(style), encoding="utf-8"); extra = ["--style", "style.json"]
    if pronouns:
        (root / "people-pronouns.csv").write_text("name,organisation,side,role,pronouns\n" + "".join(
            f"{n},Sample Delivery,ours,tester,{p}\n" for n, p in pronouns.items()), encoding="utf-8")
        extra += ["--people", "people-pronouns.csv"]
    case(name, STYLE, ["--in", draft, "--template", SK / TRUTH["examples"][kind]["template"], *extra], root, code, words)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve(); work.mkdir(parents=True, exist_ok=True)

    # Transcripts: three forms and a Word export; names checked; lines addressed to an AI reported.
    for f, t in TRUTH["transcripts"].items():
        root = project(work, "t-" + f.split(".")[0])
        words = [f"{t['turns']} turns"] + [f"{u}: 1 turns  (not in people.csv" for u in t["unknown"]] + [f"line {n} " for n in t["ai_lines"]]
        case("transcript " + f, READ, ["--in", f"project/received/{f}", "--out", "project/m", "--people", "project/people.csv"], root, t["exit"], words)
    root = project(work, "t-docx")
    paras = (H / "received/case-system-check-in.txt").read_text(encoding="utf-8").splitlines()
    body = "".join(f'<w:p><w:r><w:t xml:space="preserve">{p}</w:t></w:r></w:p>' for p in paras)
    with zipfile.ZipFile(root / "project/received/check-in.docx", "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + body + "</w:body></w:document>")
    case("transcript from a Word export", READ, ["--in", "project/received/check-in.docx", "--out", "project/m", "--people", "project/people.csv"],
         root, 0, ["6 turns, 4 speakers, 0 to check"])
    case("transcript refuses received/", READ, ["--in", "project/received/standup-2027-03-10.txt", "--out", "project/received/x"], root, 1, ["STOP received"])

    # The log: the week counted exactly; each broken copy refused.
    root = project(work, "log-good")
    case("log: the week", LOG, ["--log", "project/log", "--from", WEEK["from"], "--to", WEEK["to"], "--out", "project/u", "--people",
                                "project/people.csv", "--code", "project/received/merges.txt"], root, 0, ["0 blockers; 9 facts"])
    got = {r["id"]: r["says"] for r in csv.DictReader(open(root / "project/u/facts.csv", encoding="utf-8"))}
    results.append(("log: facts match truth", [f"{k}: '{got.get(k)}'" for k, v in TRUTH["facts"].items() if got.get(k) != v], ""))
    broken = [("an id used twice", "actions.csv", "ACT-8,", "ACT-7,", 1, "used twice"),
              ("a status outside its list", "actions.csv", ",open,2027-03-11,M-3:2", ",started,2027-03-11,M-3:2", 1, "status 'started'"),
              ("a date not YYYY-MM-DD", "asks.csv", "2027-03-11,Ana Sample", "11/03/2027,Ana Sample", 1, "is not YYYY-MM-DD"),
              ("an open action with no owner", "actions.csv", "Eve Sample,2027-03-19", ",2027-03-19", 1, "open with no owner"),
              ("an open action with no due date", "actions.csv", "Eve Sample,2027-03-19", "Eve Sample,", 0, "no due date: ACT-6"),
              ("closed with no closed_on", "actions.csv", "client,2027-03-11,due", "client,,due", 1, "done with no closed_on"),
              ("visibility missing", "decisions.csv", "M-1:6,client,", "M-1:6,,", 1, "visibility is client or internal"),
              ("a person not in people.csv", "asks.csv", "Lee Nowhere,2027-03-11", "Lee Nowear,2027-03-11", 1, "'Lee Nowear' is not in people.csv"),
              ("a late action", "actions.csv", "Eve Sample,2027-03-19", "Eve Sample,2027-03-10", 0, "late: ACT-6"),
              ("columns renamed", "asks.csv", "id,ask,asked_by", "id,request,asked_by", 1, "columns are")]
    for name, f, old, new, code, word in broken:
        root = project(work, "log-" + re.sub(r"\W+", "-", name))
        p = root / "project/log" / f; t = p.read_text(encoding="utf-8"); assert old in t, name; p.write_text(t.replace(old, new, 1), encoding="utf-8")
        case("log: " + name, LOG, ["--log", "project/log", "--from", WEEK["from"], "--to", WEEK["to"], "--out", "project/u",
                                   "--people", "project/people.csv"], root, code, [word])

    # The four examples pass both checks and build, the same bytes each time, with no tag and nothing internal left.
    for kind, ex in TRUTH["examples"].items():
        facts_case(work, f"example {kind}: facts", kind, None, 0, ["0 blockers"])
        style_case(work, f"example {kind}: style", kind, None, 0, ["0 blockers, 0 notes"])
        root = work / f"build-{kind}"; shutil.rmtree(root, ignore_errors=True); root.mkdir()
        draft, _, _ = example(root, kind)
        case(f"example {kind}: build", BUILD, ["--in", draft, "--out", "out.docx"], root, 0, ["wrote out.docx"])
        with zipfile.ZipFile(root / "out.docx") as z:
            doc = re.sub(r"<[^>]+>", " ", z.read("word/document.xml").decode("utf-8"))
        left = [w for w in TRUTH["never_in_a_client_copy"] if w in doc] + (["a source tag"] if re.search(r"\{[A-Z]+-\d", doc) else [])
        results.append((f"example {kind}: nothing internal and no tags in the Word copy", [f"'{w}' found" for w in left], ""))

    # Each style rule fires on a broken copy of the weekly update.
    W = "weekly-update"
    for name, change, code, words in [
            ("praise", ("- 3 changes merged", "- We are delighted to report excellent progress.\n- 3 changes merged"), 1, ["praise: 'excellent'"]),
            ("machine habit", ("- 3 changes merged", "- This ensures a seamless handover.\n- 3 changes merged"), 1, ["ai: 'This ensures'", "ai: 'seamless'"]),
            ("reproach", ("- 3 changes merged", "- As previously agreed, legal must sign.\n- 3 changes merged"), 1, ["reproach"]),
            ("a dash as a pause", ("Samplecorp test feed set up (Ben Sample).", "Samplecorp test feed set up — Ben Sample."), 1, ["a dash used as a pause"]),
            ("bold inside a sentence", ("Samplecorp test feed set up", "Samplecorp test feed **set up**"), 1, ["bold inside a sentence"]),
            ("a long sentence", ("Samplecorp test feed set up (Ben Sample).", "Samplecorp test feed set up by Ben Sample after the files arrived from the partner on the Wednesday morning as planned."), 1, ["a sentence of 21 words"]),
            ("a missing heading", ("## Your asks\n", ""), 1, ["required heading 'your asks' is missing"]),
            ("headings out of order", ("## Done this week", "## Thanks\n\n| Who | For |\n|---|---|\n| Kit Nowhere | The field list {M-1:11} |\n\n## Done this week"), 1, ["out of the template's order"]),
            ("a renamed column", ("| Status | Was | Why |", "| Status | Was | Reason |"), 1, ["columns are"]),
            ("a word outside its list", ("| Done | Plan sent", "| Pending | Plan sent"), 1, ["'Pending' in status"]),
            ("a closing offer", ("| First partner feed live | 9 Apr | On track {S-5} |", "| First partner feed live | 9 Apr | On track {S-5} |\n\nLet me know if you have any questions. {S-5}"), 1, ["a closing offer"]),
            ("a placeholder left in", ("(Eve Sample)", "(<owner>)"), 1, ["leftover"]),
            ("a guessed pronoun", ("Samplecorp test feed set up (Ben Sample).", "Samplecorp test feed set up by Ben Sample and his team."), 1, ["pronoun: 'his'"]),
            ("a title that is not a pronoun", ("Samplecorp test feed set up (Ben Sample).", "Samplecorp test feed set up for His Majesty's Treasury (Ben Sample)."), 0, ["0 blockers"]),
            ("month first", ("by 19 Mar (Eve", "by March 19 (Eve"), 1, ["month first"]),
            ("slashes", ("by 19 Mar (Eve", "by 19/03/2027 (Eve"), 1, ["a date with slashes"]),
            ("YYYY-MM-DD in a client copy", ("by 19 Mar (Eve", "by 2027-03-19 (Eve"), 1, ["YYYY-MM-DD in a client document"]),
            ("American spelling", ("Samplecorp test feed set up", "Samplecorp test feed prioritized"), 1, ["'prioritized' (-ise)"]),
            ("a question outside its section", ("Samplecorp test feed set up (Ben Sample).", "Is the Samplecorp test feed set up?"), 0, ["note question"]),
            ("an empty section", ("- Link test results shared by 19 Mar (Eve Sample). {ACT-6}\n- Portal demo for the grants team on 17 Mar (Ana Sample). {ASK-5}\n- Data-sharing agreement with the legal team by 16 Mar (Kit Nowhere). {ACT-4}\n", ""), 1, ["'next week' is empty"])]:
        style_case(work, f"style: {name}", W, change, code, words)
    style_case(work, "style: a word the project avoids", W, None, 1, ["project: 'test system'"], {"avoid": ["test system"]})
    his = ("Samplecorp test feed set up (Ben Sample).", "Samplecorp test feed set up by Ben Sample and his team.")
    style_case(work, "style: a pronoun its person recorded", W, his, 0, ["0 blockers"], pronouns={"Ben Sample": "he/him"})
    style_case(work, "style: a pronoun its person did not record", W, his, 1, ["pronoun: 'his'"], pronouns={"Ben Sample": "she/her"})
    style_case(work, "style: a restated row in its own section", W,
               ("| Applicant portal | Cy Sample | Green | Amber | 12 of 12 accessibility checks pass {S-1} |",
                "| Applicant portal | Cy Sample | Green | Amber | 12 of 12 accessibility checks pass {S-1} |\n\nThe applicant portal: 12 of 12 accessibility checks pass. {S-1}"), 1, ["says again what a table row says"])

    # Each fact rule fires on a broken copy.
    for name, kind, change, words in [
            ("a line with no tag", W, ("Samplecorp test feed set up (Ben Sample). {ACT-5}", "Samplecorp test feed set up (Ben Sample)."), ["untagged"]),
            ("a tag naming no source", W, ("{S-5} |\n| First", "{S-9} |\n| First"), ["{S-9} names no source"]),
            ("an internal fact in a client copy", W, ("{WK-9}", "{WK-5}"), ["WK-5 is internal"]),
            ("a number not in its source", W, ("| 12 of 12 accessibility", "| 11 of 12 accessibility"), ["11 not in S-1"]),
            ("a status that differs from the log", W, ("| Cost of another analyst for the feeds | In progress", "| Cost of another analyst for the feeds | Done"), ["ASK-4 status is 'Done' here"]),
            ("a misspelt name", W, ("| Applicant portal | Cy Sample |", "| Applicant portal | Cy Sampel |"), ["'Cy Sampel' (owner) is not in people.csv"]),
            ("a transcript line past the end", "follow-up", ("{M-1:11}", "{M-1:99}"), ["the transcript has lines 1 to 12"]),
            ("a due date that differs from the log", "follow-up", ("| Kit Nowhere | 16 Mar {ACT-4}", "| Kit Nowhere | 17 Mar {ACT-4}"), ["ACT-4 due is '17 Mar' here"]),
            ("a stance in a client copy", "ba-report", ("| Grants team | Ben Sample | 9 | 11 Mar | Portal demo, 17 Mar {STK-2} |",
                                                         "| Grants team | Ben Sample | 9 | 11 Mar | Portal demo, 17 Mar {STK-2, STK-6} |"), ["STK-6 is internal"])]:
        facts_case(work, f"facts: {name}", kind, change, 1, words)

    # The builder: stops on a template, takes a house template's styles, embeds a picture.
    root = work / "build-more"; shutil.rmtree(root, ignore_errors=True); root.mkdir()
    case("build: stops on an unfilled template", BUILD, ["--in", SK / "weekly-update/assets/weekly-update.md", "--out", "t.docx"], root, 1, ["STOP leftover"])
    draft, _, _ = example(root, W)
    run(BUILD, "--in", draft, "--out", "house.docx", cwd=root)
    case("build: with a house template", BUILD, ["--in", draft, "--out", "styled.docx", "--template", "house.docx"], root, 0, ["wrote styled.docx"])
    png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360000000000500010d0a2db40000000049454e44ae426082")
    (root / "ex/weekly-update/grid.png").write_bytes(png)
    t = draft.read_text(encoding="utf-8") + "\n![Milestone timeline, today marked](grid.png)\n"
    draft.write_text(t, encoding="utf-8")
    case("build: a picture with its caption", BUILD, ["--in", draft, "--out", "pic.docx"], root, 0, ["1 pictures"])

    failed = 0
    for name, bad, out in results:
        failed += bool(bad)
        print(f"{'FAIL' if bad else 'ok  '} {name}" + "".join(f"\n       - {b}" for b in bad) + (f"\n{out}" if bad and out else ""))
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
