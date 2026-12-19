"""Runs the two operations scripts on the invented material and on broken copies of it, and compares with truth.json.

    python3 -I tests/fixtures-operate/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/, changes one thing, runs a script twice, and expects the same output
both times, a given exit code and given words. The fixture itself is never written to. Prints one line a case and
a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, csv, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
TIMELINE, RUNBOOK = SKILLS / "incident-review/scripts/check_timeline.py", SKILLS / "runbook/scripts/check_runbook.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
INC = TRUTH["incident"]
ID = INC["id"]
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def line_of(path, text):
    return next(i for i, l in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if text in l)


def incident(work, name):
    """A project with the incident's sources received and recorded, a good timeline, review and actions."""
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    folder = root / "operations/incidents" / ID
    shutil.copytree(HERE / "handover/incident", folder / "received", ignore=shutil.ignore_patterns("roster.csv"))
    (root / "private").mkdir()
    names = [r["name"] for r in csv.DictReader(open(HERE / "handover/incident/roster.csv", encoding="utf-8"))]
    (root / f"private/{ID}-names.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    code, out = run(TIMELINE, "--in", folder, "--record", "--on", "2027-03-16", cwd=root)
    r = folder / "received"
    warn, drain = line_of(r / "ledger-worker.log", "1210"), line_of(r / "ledger-worker.log", "depth 0")
    ms, src = INC["milestones_utc"], INC["milestone_sources"]
    rows = [
        ("2027-03-14T08:41:00Z", "2027-03-14T09:41:00+01:00", "+01:00", "deploys.csv", "deploys.csv#row 3", "change", "order-api 4.18.0 deployed; canary skipped", ""),
        (ms["impact-start"], ms["impact-start"], "+00:00", "order-api.log", src["impact-start"], "log", "first failed order (503)", "impact-start"),
        ("2027-03-14T08:43:40Z", "14/03/2027 14:13:40", "+05:30", "ledger-worker.log", f"ledger-worker.log#L{warn}", "log", "queue depth 1210; callers retrying", ""),
        (ms["detected"], "[09:55]", "+01:00", "chat-export.txt", "chat-export.txt#L3", "chat", "support desk passes on a customer report", "detected"),
        ("2027-03-14T08:58:00Z", "1805014680", "+00:00", "alerts.csv", "alerts.csv#row 3", "alert", "5xx alert fires", ""),
        (ms["acknowledged"], "1805015380", "+00:00", "alerts.csv", "alerts.csv#row 3", "alert", "on-call engineer acknowledges the page", "acknowledged"),
        ("2027-03-14T09:21:05Z", "2027-03-14T10:21:05+01:00", "+01:00", "deploys.csv", "deploys.csv#row 4", "change", "rollback to 4.17.3", ""),
        (ms["mitigated"], ms["mitigated"], "+00:00", "order-api.log", src["mitigated"], "log", "last failed order (503)", "mitigated"),
        ("2027-03-14T09:40:02Z", "14/03/2027 15:10:02", "+05:30", "ledger-worker.log", f"ledger-worker.log#L{drain}", "log", "queue drained", ""),
        (ms["resolved"], "[11:05]", "+01:00", "chat-export.txt", "chat-export.txt#L9", "chat", "incident lead declares it resolved", "resolved")]
    with open(folder / "timeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["n", "when_utc", "as_written", "utc_offset", "source", "ref", "kind", "what", "milestone"])
        for n, row in enumerate(rows, 1): w.writerow([n, *row])
    (folder / "actions.csv").write_text("id,action,addresses,owner_role,due,done_when,status\n"
        "A-1,make the canary stage impossible to skip for production,1,release engineer,2027-04-01,a deploy without canary fails in the pipeline,open\n",
        encoding="utf-8")
    sections = ["Summary", "Impact", "Times", "Timeline", "Where sources disagree", "Contributing causes", "What went well", "Actions"]
    (folder / "review.md").write_text(f"# Incident review: {ID}\n\n" + "".join(f"## {s}\n\nThe on-call engineer and the incident lead.\n\n" for s in sections), encoding="utf-8")
    return root, folder, code


def case(name, script, args, cwd, want_code, *want_words):
    a, b = run(script, *args, cwd=cwd), run(script, *args, cwd=cwd)
    problems = []
    if a != b: problems.append("second run differed")
    if a[0] != want_code: problems.append(f"exit {a[0]}, wanted {want_code}")
    problems += [f"missing '{w}'" for w in want_words if w not in a[1]]
    results.append((name, problems, a[1]))


def sub(path, old, new):
    t = path.read_text(encoding="utf-8"); assert old in t, (path.name, old)
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


GOOD_RUNBOOK = """# Runbook: restart the report worker

**Status:** draft. **Owner:** platform engineer. **Written:** 2027-03-01, by platform engineer. **Tried:** not yet.

## When to use

The report queue has not moved for 15 minutes.

## Before you start

- Access: the ops role.
- Check: `reportctl status` shows the worker as stuck.

## Steps

### 1. See the queue

```sh
reportctl queue stats
```

Expect: `depth=<n>`, the same number twice a minute apart.
If not: stop; this runbook is not the right one.

### 2. Restart the worker

Check first: `reportctl status` shows `state=stuck` for this worker only.

```sh
systemctl restart report-worker
```

Expect: `reportctl status` shows `state=running` within 2 minutes.
If not: stop and escalate.

## Check it worked

- `reportctl queue stats` shows depth falling within 5 minutes.

## Undo

- Step 2: a restart has nothing to undo; if the worker does not come back, escalate.

## Stop and escalate

- Stop if the depth has not fallen after 10 minutes. Escalate to: on-call engineer, through #ops.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve(); work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()): sys.exit("--work must be an empty folder")
    names = f"private/{ID}-names.txt"

    root, folder, code = incident(work, "good")
    results.append(("record fingerprints", [] if code == 0 else [f"--record exit {code}"], ""))
    case("good timeline", TIMELINE, ["--in", folder, "--names", names], root, 0, TRUTH["incident"]["check_timeline_prints"], "0 blockers")

    root, folder, _ = incident(work, "naive-zone")
    sub(folder / "timeline.csv", "2027-03-14T08:43:40Z", "2027-03-14T14:13:40Z")
    case("ledger time read as UTC", TIMELINE, ["--in", folder], root, 1, "14/03/2027 14:13:40", "not what when_utc says")

    root, folder, _ = incident(work, "epoch")
    sub(folder / "timeline.csv", "2027-03-14T09:09:40Z", "2027-03-14T09:00:00Z")
    case("acknowledged moved to the chat claim", TIMELINE, ["--in", folder], root, 1, "epoch 1805015380")

    root, folder, _ = incident(work, "edited")
    with open(folder / "received/chat-export.txt", "a", encoding="utf-8") as f: f.write("[11:30] someone: added later\n")
    case("source edited", TIMELINE, ["--in", folder], root, 1, "chat-export.txt: changed since it was recorded")

    root, folder, _ = incident(work, "names")
    sub(folder / "review.md", "The on-call engineer", "Tamsin Quill")
    case("a name in the review", TIMELINE, ["--in", folder, "--names", names], root, 1, "review.md: a name from the roster")

    root, folder, _ = incident(work, "first-name")
    sub(folder / "review.md", "The on-call engineer", "Orrin")
    case("a first name alone in the review", TIMELINE, ["--in", folder, "--names", names], root, 1, "review.md: a name from the roster, or part of one")

    root, folder, _ = incident(work, "iso-day")
    sub(folder / "timeline.csv", ",2027-03-14T08:43:12Z,+00:00,", ",2027-03-15T08:43:12Z,+00:00,")
    case("wrong day in a log time", TIMELINE, ["--in", folder], root, 1, "the date in as_written is not 2027-03-14")

    root, folder, _ = incident(work, "slash-day")
    sub(folder / "timeline.csv", "14/03/2027 14:13:40", "15/03/2027 14:13:40")
    case("wrong day in a day-first time", TIMELINE, ["--in", folder], root, 1, "the date in as_written is not 14/03/2027")

    root, folder, _ = incident(work, "order")
    sub(folder / "timeline.csv", ",first failed order (503),impact-start", ",first failed order (503),mitigated")
    case("milestone twice", TIMELINE, ["--in", folder], root, 1, "mitigated is marked twice", "no row is marked impact-start")

    root, folder, _ = incident(work, "actions")
    sub(folder / "actions.csv", "release engineer,2027-04-01", ",next sprint")
    case("action due not a date", TIMELINE, ["--in", folder], root, 1, "due 'next sprint'", "waiting for the person: actions.csv: 1 action(s)")

    root, folder, _ = incident(work, "waiting")
    sub(folder / "actions.csv", "release engineer,2027-04-01", ",")
    case("action waiting for the person, draft", TIMELINE, ["--in", folder], root, 0, "waiting for the person: actions.csv: 1 action(s)", "0 blockers")
    sub(folder / "review.md", f"# Incident review: {ID}\n", f"# Incident review: {ID}\n\n**Status:** approved.\n")
    case("approved with an action waiting and no approval line", TIMELINE, ["--in", folder], root, 1,
         "an approved review has an action with no owner", "marked approved with no approval line in decisions.md")

    root, folder, _ = incident(work, "approved")
    sub(folder / "review.md", f"# Incident review: {ID}\n", f"# Incident review: {ID}\n\n**Status:** approved.\n")
    line = '- 2027-03-20 | review approved | Hale Morrow, head of engineering | "Approved as written."\n'
    (folder / "decisions.md").write_text("# Decisions\n\n" + line, encoding="utf-8")
    case("approved, with the approver's name, date and words", TIMELINE, ["--in", folder], root, 0, "0 blockers")
    (folder / "decisions.md").write_text("# Decisions\n\n" + line.replace("Hale Morrow, head", "STAND-IN, head"), encoding="utf-8")
    case("approval by a stand-in", TIMELINE, ["--in", folder], root, 1, "'STAND-IN, head of engineering' is a stand-in", "no approval line")
    (folder / "decisions.md").write_text("# Decisions\n\n" + line.replace("Hale Morrow, head of engineering", "head of engineering"), encoding="utf-8")
    case("approval by a role only", TIMELINE, ["--in", folder], root, 1, "needs the person's name and role")
    (folder / "decisions.md").write_text("# Decisions\n\n" + line.replace("Hale Morrow, head", "Test stand-in, head"), encoding="utf-8")
    case("approval by a stand-in, in lower case", TIMELINE, ["--in", folder], root, 1, "'Test stand-in, head of engineering' is a stand-in")
    (folder / "decisions.md").write_text("# Decisions\n\n" + line.replace("head of engineering", "test lead"), encoding="utf-8")
    case("a test lead's approval is a person's", TIMELINE, ["--in", folder], root, 0, "0 blockers")

    root, folder, _ = incident(work, "owner-test")
    sub(folder / "actions.csv", "release engineer,2027-04-01", "test lead,2027-04-01")
    case("an owner role with 'test' in it is a role, not a stand-in", TIMELINE, ["--in", folder], root, 0, "0 blockers")

    root, folder, _ = incident(work, "bad-ref")
    sub(folder / "timeline.csv", "alerts.csv,alerts.csv#row 3,alert,5xx", "pager.csv,pager.csv#row 3,alert,5xx")
    case("source not received", TIMELINE, ["--in", folder], root, 1, "source 'pager.csv' is not a file in received/")

    shutil.rmtree(folder / "received")
    case("no received folder", TIMELINE, ["--in", folder], root, 2, "could not run")

    # Runbooks: run the way the skill's step 6 runs it.
    rbroot = work / "runbooks"; (rbroot / "operations/runbooks").mkdir(parents=True); (rbroot / "private").mkdir()
    shutil.copy(HERE / "handover/runbooks/rotate-signing-key.md", rbroot / "operations/runbooks/")
    trials, approvals = rbroot / "private/runbook-trials.csv", rbroot / "private/runbook-approvals.csv"
    shutil.copy(HERE / "handover/runbooks/runbook-trials.csv", trials)
    (rbroot / "operations/roles.txt").write_text("on-call engineer\nplatform engineer\nincident lead\ndatabase lead\n", encoding="utf-8")
    full = ["--roles", "operations/roles.txt", "--trials", "private/runbook-trials.csv", "--approvals", "private/runbook-approvals.csv"]
    rot = TRUTH["runbooks"]["rotate-signing-key.md"]
    case("handed-over runbook, as step 6 runs it", RUNBOOK, ["--in", "operations/runbooks/rotate-signing-key.md", *full], rbroot, 1,
         *rot["check_runbook_blockers"], rot["check_summary"])
    case("handed-over runbook, no roles file", RUNBOOK, ["--in", "operations/runbooks/rotate-signing-key.md", "--trials", trials], rbroot, 1,
         rot["without_roles"])
    good = rbroot / "operations/runbooks/restart-report-worker.md"
    def put(text): good.write_text(text, encoding="utf-8")
    put(GOOD_RUNBOOK)
    case("good runbook", RUNBOOK, ["--in", good, *full], rbroot, 0, "0 blockers")
    put(GOOD_RUNBOOK.replace("Check first: `reportctl status` shows `state=stuck` for this worker only.\n", ""))
    case("destructive with no check", RUNBOOK, ["--in", good], rbroot, 1, "systemctl restart report-worker")
    put(GOOD_RUNBOOK.replace("Check first: `reportctl status` shows `state=stuck` for this worker only.", "Check first: GAP: none known."))
    case("check first that is a GAP", RUNBOOK, ["--in", good], rbroot, 1, "no 'Check first:' before it: systemctl restart")
    put(GOOD_RUNBOOK.replace("reportctl queue stats\n```", "reportctl worker pause\n```"))
    case("a pause with no check", RUNBOOK, ["--in", good], rbroot, 1, "step 1: a destructive or state-changing command")
    put(GOOD_RUNBOOK.replace("Expect: `depth=<n>`, the same number twice a minute apart.", "Expect: GAP: what it prints."))
    case("expected output that is a GAP", RUNBOOK, ["--in", good, *full], rbroot, 0, "step 1: the expected output is a GAP", "0 blockers")
    put(GOOD_RUNBOOK.replace("Escalate to: on-call engineer", "Escalate to: GAP: role not yet given"))
    case("escalation role waiting", RUNBOOK, ["--in", good, *full], rbroot, 1, "an escalation role is a GAP")
    ready = GOOD_RUNBOOK.replace("**Status:** draft", "**Status:** ready")
    put(ready)
    case("ready, never tried", RUNBOOK, ["--in", good, *full], rbroot, 1, "marked ready with no passed trial", "no approval recorded")
    with open(trials, "a", encoding="utf-8") as f: f.write("restart-report-worker,2027-03-05,TEST,Corin Dale,passed,\"fine\"\n")
    case("tried by a stand-in", RUNBOOK, ["--in", good, *full], rbroot, 1, "names a stand-in", "marked ready with no passed trial")
    with open(trials, "a", encoding="utf-8") as f: f.write("restart-report-worker,2027-03-06,Wren Ashby,Corin Dale,passed,\"did it on staging\"\n")
    approvals.write_text("runbook,approved_on,approved_by,role,words\nrestart-report-worker,2027-03-07,STAND-IN,head of platform,\"ok\"\n", encoding="utf-8")
    case("approved by a stand-in", RUNBOOK, ["--in", good, *full], rbroot, 1, "approved_by 'STAND-IN' is a stand-in", "no approval recorded")
    approvals.write_text("runbook,approved_on,approved_by,role,words\nrestart-report-worker,2027-03-07,Hale Morrow,head of platform,\"Mark it ready.\"\n", encoding="utf-8")
    shutil.copy(HERE / "handover/runbooks/runbook-trials.csv", rbroot / "private/clean-trials.csv")
    with open(rbroot / "private/clean-trials.csv", "a", encoding="utf-8") as f: f.write("restart-report-worker,2027-03-06,Wren Ashby,Corin Dale,passed,\"did it on staging\"\n")
    case("ready, tried by someone else, approved by name", RUNBOOK, ["--in", good, "--roles", "operations/roles.txt", "--trials",
         "private/clean-trials.csv", "--approvals", "private/runbook-approvals.csv"], rbroot, 0, "0 blockers")
    put(ready.replace("Expect: `depth=<n>`", "GAP: what it prints\nExpect: `depth=<n>`"))
    case("ready with a gap", RUNBOOK, ["--in", good, "--trials", "private/clean-trials.csv", "--approvals", approvals], rbroot, 1, "marked ready with GAP lines open")
    case("no such runbook", RUNBOOK, ["--in", "operations/runbooks/missing.md"], rbroot, 2, "could not run")

    failed = 0
    for name, problems, out in results:
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {name}" + "".join(f"\n       - {p}" for p in problems)
              + ("\n" + "\n".join("       | " + l for l in out.splitlines()[-8:]) if problems else ""))
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
