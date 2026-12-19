"""Runs the two research scripts on the invented worked studies and on broken copies of them.

    python3 -I tests/fixtures-research-a/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/ from the worked study and the handover material, changes one thing,
runs the script twice, and expects the same output both times, a given exit code and given words in the output.
The fixture itself is never written to. Prints one line a case and a count; exit 1 if any case fails.
Everything here is synthetic.
"""
import argparse, csv, hashlib, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
INTERVIEWS, DESK = SKILLS / "user-interviews/scripts/check_interviews.py", SKILLS / "desk-research/scripts/check_desk.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
AS_OF = TRUTH["desk"]["as_of"]
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def digest(folder):
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(pathlib.Path(folder).rglob("*")) if p.is_file())).hexdigest()


def sub(path, old, new):
    t = path.read_text(encoding="utf-8"); assert old in t, (path.name, old)
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def append(path, text):
    with open(path, "a", encoding="utf-8") as f: f.write(text)


def interviews(work, name):
    """A project with research/rota/ (the worked study) and private/research/rota/ (people and transcripts)."""
    root = work / name; shutil.rmtree(root, ignore_errors=True)
    study, private = root / "research/rota", root / "private/research/rota"
    shutil.copytree(HERE / "interviews/worked", study); (private / "transcripts").mkdir(parents=True)
    shutil.copy(HERE / "interviews/handover/people.csv", private / "people.csv")
    for f in (HERE / "interviews/handover/transcripts").glob("*.md"):
        if f.stem not in TRUTH["interviews"]["withdrawn"]: shutil.copy(f, private / "transcripts" / f.name)
    (private / "interviewer-notes").mkdir()
    for f in (HERE / "interviews/handover/interviewer-notes").glob("*.md"): shutil.copy(f, private / "interviewer-notes" / f.name)
    return root, study, private


def desk(work, name):
    """A project with research/rotas/ (the worked study) and its sources/ saved from the handover under their ids."""
    root = work / name; shutil.rmtree(root, ignore_errors=True)
    study = root / "research/rotas"; shutil.copytree(HERE / "desk/worked", study); (study / "sources").mkdir()
    with open(study / "sources.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f): shutil.copy(HERE / "desk/handover/sources" / r["location"], study / r["file"])
    return root, study


def case(name, script, args, root, code, *words, absent=()):
    a = run(script, *args, cwd=root); b = run(script, *args, cwd=root)
    problems = []
    if a != b: problems.append("not the same twice")
    if a[0] != code: problems.append(f"exit {a[0]}, expected {code}")
    problems += [f"missing '{w}'" for w in words if w not in a[1]]
    problems += [f"should not say '{w}'" for w in absent if w in "\n" + a[1]]
    results.append((name, problems))
    print(("ok   " if not problems else "FAIL ") + name + ("" if not problems else "\n       - " + "\n       - ".join(problems) + "\n" + a[1]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); w = pathlib.Path(ap.parse_args().work).resolve()
    if HERE in w.parents or w == HERE: sys.exit("--work must be outside the fixture")
    w.mkdir(parents=True, exist_ok=True); before = digest(HERE)
    I, D = ["--in", "research/rota"], ["--in", "research/rotas", "--as-of", AS_OF]

    # user-interviews
    root, s, p = interviews(w, "i-good")
    case("interviews: worked study passes, led questions listed", INTERVIEWS, I, root, 0, "blockers 0", "price question", "leading question", absent=("\nmajor ",))
    case("interviews: public audience refuses internal-only quotes", INTERVIEWS, I + ["--for", "public"], root, 1, "Q-02: consent allows internal use only")
    root, s, p = interviews(w, "i-altered-note")
    sub(s / "notes/P02.md", "I lose a good hour on Sunday evening", "I lose half my Sunday")
    case("interviews: a quotation altered in the notes", INTERVIEWS, I, root, 1, "notes/P02.md line 4: a quotation not word for word in the record")
    root, s, p = interviews(w, "i-wrapped")
    sub(s / "notes/P01.md", "I only saw it when\n  nobody turned up", "I only saw it the next\n  morning")
    case("interviews: a quotation that wraps over two lines, altered", INTERVIEWS, I, root, 1, "notes/P01.md line 4: a quotation not word for word")
    root, s, p = interviews(w, "i-guide-only")
    for f in ("participants.csv", "quotes.csv", "findings.csv", "findings.md"): (s / f).unlink()
    shutil.rmtree(s / "notes"); append(s / "guide.md", "- Would you use an app that did this?\n")
    case("interviews: the guide checked before anyone is interviewed", INTERVIEWS, I, root, 0, "guide.md line 31: hypothetical wording", "participants 0")
    root, s, p = interviews(w, "i-most")
    append(s / "findings.csv", "F-07,Most team leads still use a paper wall chart,P05,1,5,P01;P02;P03;P06,\n")
    case("interviews: one person stated as most", INTERVIEWS, I, root, 1, "F-07: says most, 1 of 5")
    root, s, p = interviews(w, "i-users-want")
    append(s / "findings.csv", "F-07,Users want the rota sent out automatically,P03,1,5,,\n")
    case("interviews: users want", INTERVIEWS, I, root, 0, "F-07: speaks for people as a whole")
    root, s, p = interviews(w, "i-withdrawn")
    shutil.copy(HERE / "interviews/handover/transcripts/P04.md", p / "transcripts/P04.md")
    sub(s / "decisions.md", "P04 deletion asked of", "P04 deletion to be discussed with")
    (s / "notes/P04.md").write_text("# Notes P04\n\n- Swaps by text message.\n", encoding="utf-8")
    append(s / "quotes.csv", "Q-05,P04,If one more person swaps by text I will scream.,transcript line 6\n")
    sub(s / "findings.csv", "F-01,4 of 5 hear about swaps through a group chat,P01;P02;P03;P06,4,5,P05,Q-01",
        "F-01,4 of 5 hear about swaps through a group chat,P01;P02;P03;P06,4,5,P05;P04,Q-01")
    case("interviews: a withdrawn participant still used", INTERVIEWS, I, root, 1, "notes/P04.md: notes of a withdrawn participant",
         "Q-05: quote from a withdrawn participant", "F-01: cites withdrawn participant P04", "P04: withdrawn, but the transcript is still kept")
    root, s, p = interviews(w, "i-deletion-asked")
    shutil.copy(HERE / "interviews/handover/transcripts/P04.md", p / "transcripts/P04.md")
    case("interviews: a transcript kept after a recorded deletion request is a note", INTERVIEWS, I, root, 0,
         "minor P04: withdrawn; deletion of the transcript asked", absent=("\nmajor ",))
    root, s, p = interviews(w, "i-no-quotes")
    append(s / "quotes.csv", "Q-05,P06,Honestly the swaps are the whole job some weeks.,transcript line 6\n")
    case("interviews: a quote from someone who allowed none", INTERVIEWS, I, root, 1, "Q-05: consent allows no quotes")
    root, s, p = interviews(w, "i-names")
    sub(s / "notes/P02.md", "One person missed the update", "Wenna at Fenmarsh Community Hall missed the update; Dami (dami.w@example.com)")
    case("interviews: names and contacts in the notes", INTERVIEWS, I, root, 1, "notes/P02.md line 7: a name or contact from people.csv",
         "notes/P02.md line 7: an email address or phone number")
    root, s, p = interviews(w, "i-unrecorded")
    sub(s / "notes/P05.md", "If it's not on the wall it doesn't exist.", "If it isn't on the wall it doesn't exist.")
    sub(s / "quotes.csv", "If it's not on the wall it doesn't exist.", "If it isn't on the wall it doesn't exist.")
    case("interviews: an unrecorded quote checked against the interviewer's notes", INTERVIEWS, I, root, 1,
         "notes/P05.md line 5: a quotation not word for word", "Q-04: not word for word in the source")
    root, s, p = interviews(w, "i-count")
    sub(s / "findings.csv", "P01;P02,2,5,,Q-02", "P01;P02,3,5,,Q-02")
    case("interviews: said_by does not match the interviews cited", INTERVIEWS, I, root, 1, "F-03: said_by is 3, 2 interview(s) cited")
    root, s, p = interviews(w, "i-report-quote")
    sub(s / "findings.md", "I keep a second copy of the spreadsheet", "I always keep a second copy of the spreadsheet")
    case("interviews: a quotation altered in the write-up", INTERVIEWS, I, root, 1, "findings.md line 41: a quotation not in quotes.csv")
    root, s, p = interviews(w, "i-guide")
    append(s / "guide.md", "- Wouldn't it be easier if the rota went out automatically?\n- How much would you pay for that?\n")
    case("interviews: leading and price questions in the guide", INTERVIEWS, I, root, 0, "guide.md line 31: leading wording", "guide.md line 32: price wording")
    root, s, p = interviews(w, "i-unmarked")
    sub(s / "notes/P03.md", "- [led] Asked a leading question", "- Asked a leading question")
    case("interviews: a led answer not marked", INTERVIEWS, I, root, 0, "notes/P03.md: 1 leading or hypothetical question(s) in the transcript, no answer marked [led]")
    root, s, p = interviews(w, "i-closed")
    append(s / "guide.md", "- Do you find swaps hard?\n- Could you tell me how the last swap went?\n")
    case("interviews: an unmarked yes-or-no question in the guide", INTERVIEWS, I, root, 0, "guide.md line 31: yes-or-no wording", absent=("guide.md line 32",))
    root, s, p = interviews(w, "i-dates")
    append(s / "notes/P02.md", "- Interviewed in the round of 2027-01-11 - 2027-01-15; follow-up 2027-01-20 to 2027-01-22.\n")
    case("interviews: ISO dates and date ranges are not phone numbers", INTERVIEWS, I, root, 0, "blockers 0", absent=("phone",))
    append(s / "notes/P02.md", "- Call back on +44 7700 900123.\n")
    case("interviews: a phone number still is", INTERVIEWS, I, root, 1, "notes/P02.md line 10: an email address or phone number")
    root, s, p = interviews(w, "i-none-in-notes")
    append(s / "notes/P06.md", '- Said "the swaps are the whole job some weeks".\n')
    case("interviews: quotation marks in shared notes of a no-quotes participant", INTERVIEWS, I, root, 0, "notes/P06.md: quotation marks in shared notes")
    root, s, p = interviews(w, "i-public-candidate")
    sub(s / "quotes.csv", "transcript line 7,internal", "transcript line 7,public")
    case("interviews: a public candidate from an internal-only participant", INTERVIEWS, I, root, 1, "Q-02: marked for public use, consent allows internal use only")
    root, s, p = interviews(w, "i-standin")
    sub(s / "findings.md", "Status: draft, not yet approved.", "Status: approved by STAND-IN on 2027-02-02.")
    append(s / "decisions.md", "- 2027-02-02: findings approved by TEST: \"fine\".\n")
    case("interviews: a stand-in or test approver is refused", INTERVIEWS, I, root, 1, "findings.md: status names a stand-in or test approver",
         "decisions.md line 7: an approval by a stand-in or test name")
    root, s, p = interviews(w, "i-approved-bare")
    sub(s / "plan.md", "Status: as run; not yet approved", "Status: approved")
    case("interviews: approved with no name and date", INTERVIEWS, I, root, 1, "plan.md: status says approved with no")
    root, s, p = interviews(w, "i-approved-named")
    sub(s / "findings.md", "Status: draft, not yet approved.", "Status: approved by Corin Vale on 2027-02-03.")
    case("interviews: a named approval with no decisions line", INTERVIEWS, I, root, 0, "findings.md: approved, with no line in decisions.md")
    append(s / "decisions.md", '- 2027-02-03: findings approved by Corin Vale: "Yes, these can go to the product team."\n')
    case("interviews: a named approval recorded in decisions.md", INTERVIEWS, I, root, 0, "blockers 0", absent=("\nmajor ",))
    root, s, p = interviews(w, "i-private-inside")
    case("interviews: refuses a private folder inside the study", INTERVIEWS, I + ["--private", "research/rota/notes"], root, 2, "--private must be outside")

    # desk-research
    root, s = desk(w, "d-good")
    case("desk: worked study passes, instruction-like text listed", DESK, D, root, 0, "blockers 0", "S-04-samplewright-rota-why-teams-switch.md line 7: reads as an instruction", absent=("\nmajor ",))
    root, s = desk(w, "d-no-source")
    append(s / "findings.csv", 'F-05,Q3,The market for rota software grows 20% a year,,medium,heard from the person,\n')
    case("desk: a claim with no source", DESK, D, root, 1, "F-05: no source")
    root, s = desk(w, "d-high-one")
    sub(s / "findings.csv", "S-01 Findings,medium,one survey with a stated method,", "S-01 Findings,high,one survey with a stated method,")
    case("desk: high confidence from one source", DESK, D, root, 0, "F-03: high, but not 2 independent sources from different publishers")
    root, s = desk(w, "d-stale")
    sub(s / "sources.csv", "S-02,Why paper rotas are dying,Samplerota blog,2019-03-04,2027-02-01,supplied,paper-rotas-are-dying-2019.md,vendor,set-aside",
        "S-02,Why paper rotas are dying,Samplerota blog,2019-03-04,2027-02-01,supplied,paper-rotas-are-dying-2019.md,opinion,medium")
    append(s / "findings.csv", 'F-05,Q1,Over 70% of small businesses use paper rotas,S-02;S-01,high,two sources,\n')
    case("desk: a past-date source kept for findings and cited", DESK, D, root, 1, "F-05: cites S-02, published before the agreed date",
         "S-02: published before 2024-02-01 or undated: set it aside")
    root, s = desk(w, "d-set-aside")
    append(s / "findings.csv", 'F-05,Q1,Over 70% of small businesses use paper rotas,S-02,low,one blog,\n')
    case("desk: cites a set-aside source", DESK, D, root, 1, "F-05: cites S-02, which was set aside")
    root, s = desk(w, "d-unknown")
    sub(s / "findings.md", "S-01 Findings. Confidence: medium.", "S-01 Findings; S-09. Confidence: medium.")
    case("desk: cites a source not in the log", DESK, D, root, 1, "cites S-09, not in sources.csv")
    root, s = desk(w, "d-quote")
    sub(s / "findings.md", '"could double by 2030"', '"will double by 2030"')
    case("desk: a quotation altered in the write-up", DESK, D, root, 1, "a quotation not word for word in any saved source")
    root, s = desk(w, "d-figure")
    sub(s / "findings.md", "### Q3 Growth\n", "### Q3 Growth\n\n- The market for rota software grows 20% a year.\n")
    case("desk: a figure with no citation", DESK, D, root, 0, "a figure with no S- citation")
    root, s = desk(w, "d-wrapped")
    sub(s / "findings.md", "- **F-02** 62% paper or spreadsheet, 31% software, member shops with fewer than 10 staff. S-03.",
        "- **F-02** 62% paper or spreadsheet, 31% software, member shops with fewer than 10 staff, said \"62% of members with\n  fewer than 12 staff\". S-03.")
    case("desk: a wrapped quotation altered; a wrapped citation still counts", DESK, D, root, 1, "findings.md line 18: a quotation not word for word",
         absent=("a figure with no S- citation",))
    root, s = desk(w, "d-instruction-unnoted")
    sub(s / "sources.csv", "carries instruction-like text addressed to AI tools in a page comment, ignored", "marketing copy")
    case("desk: instruction-like text not noted", DESK, D, root, 0, "line 7: reads as an instruction: treated as data; note it in trust_reason")
    root, s = desk(w, "d-vendor-only")
    sub(s / "sources.csv", "Samplewright Systems Ltd,undated,2027-02-01,supplied,samplewright-rota-why-teams-switch.md,vendor,set-aside",
        "Samplewright Systems Ltd,2026-01,2027-02-01,supplied,samplewright-rota-why-teams-switch.md,vendor,low")
    append(s / "findings.csv", 'F-05,Q2,Teams that switch save up to 5 hours a week,S-04,medium,vendor page,\n')
    case("desk: vendor-only finding above low", DESK, D, root, 0, "F-05: medium, but rests only on low-trust or vendor sources")
    root, s = desk(w, "d-no-disagree")
    sub(s / "findings.md", "## Where sources disagree", "## Comparison")
    case("desk: conflicts with no disagreement section", DESK, D, root, 0, "findings conflict, no 'Where sources disagree' section")
    root, s = desk(w, "d-repeats")
    sub(s / "findings.csv", "S-01 Findings,medium,", "S-01 Findings; S-05,high,")
    case("desk: high from a source and one that repeats it", DESK, D, root, 0, "F-01: high, but not 2 independent sources")
    root, s = desk(w, "d-extracts")
    append(s / "extracts.csv", "S-02,whole post,Q1,over 70% paper,small businesses,2019,not stated,%\n")
    case("desk: an extract from a set-aside source", DESK, D, root, 0, "extracts.csv line 7: source S-02 is not in the log, or set aside")
    root, s = desk(w, "d-standin")
    sub(s / "plan.md", "Status: draft, not yet approved.", "Status: approved by TEST on 2027-02-01.")
    append(s / "decisions.md", "- 2027-02-01: scope approved by STAND-IN.\n")
    case("desk: a stand-in or test approver is refused", DESK, D, root, 1, "plan.md: status names a stand-in or test approver",
         "decisions.md line 6: an approval by a stand-in or test name")
    root, s = desk(w, "d-approved-named")
    sub(s / "findings.md", "Status: draft, not yet approved; the approver's name is asked.", "Status: approved by Corin Vale on 2027-02-03.")
    append(s / "decisions.md", '- 2027-02-03: findings approved by Corin Vale: "Agreed, share it with the product team."\n')
    case("desk: a named approval recorded in decisions.md", DESK, D, root, 0, "blockers 0", absent=("\nmajor ",))

    if digest(HERE) != before: results.append(("fixture unchanged", ["the fixture was written to"]))
    for f in HERE.rglob("__pycache__"): shutil.rmtree(f)
    bad = sum(1 for _, p in results if p)
    print(f"{len(results)} cases, {bad} FAIL")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
