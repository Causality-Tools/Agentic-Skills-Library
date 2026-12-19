"""Runs the two research scripts on the worked copies and on broken copies of them.

    python3 -I tests/fixtures-research-b/run_checks.py --work <an empty scratch folder>

Each case builds a project in <work>/<case>/, changes one thing, runs the script twice, and expects the same
output both times, a given exit code and given words in the output. The fixture is never written to. Prints one
line a case and a count; exit 1 if any case fails. Everything here is invented.
"""
import argparse, csv, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
SCAN_PY, TRACE_PY = SKILLS / "competitor-scan/scripts/check_scan.py", SKILLS / "requirements-discovery/scripts/check_trace.py"
SCAN, REQS, ON = "research/competitors/tallowby-2026-11", "research/requirements/equipment-booking", "2026-11-30"
results = []
with open(HERE / "worked/competitors/sources.csv", newline="", encoding="utf-8") as f:   # saved as S-01-<name the person gave>
    SAVED = sorted({r["file"].split("/", 1)[1] for r in csv.DictReader(f)})


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def edit(path, change):
    """Read a CSV as dict rows, let change(rows) edit the list, write it back."""
    with open(path, newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    cols = list(rows[0]); change(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)


def where(rows, **match): return next(r for r in rows if all(r[k] == v for k, v in match.items()))


def project(work, name):
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    shutil.copytree(HERE / "worked/competitors", root / SCAN)
    (root / SCAN / "sources").mkdir()
    for name in SAVED: shutil.copy(HERE / "given/competitors/pages" / name.split("-", 2)[2], root / SCAN / "sources" / name)
    shutil.copytree(HERE / "worked/requirements", root / REQS)
    shutil.copytree(HERE / "given/requirements", root / "handed-over")
    return root


def case(work, name, script, change, code, *words, absent=(), extra=()):
    root = project(work, name)
    target = root / (SCAN if script is SCAN_PY else REQS)
    if change: change(target)
    args = ["--in", target.relative_to(root)] + (["--on", ON] if script is SCAN_PY else []) + list(extra)
    first, second = run(script, *args, cwd=root), run(script, *args, cwd=root)
    bad = []
    if first != second: bad.append("two runs differ")
    if first[0] != code: bad.append(f"exit {first[0]}, expected {code}")
    bad += [f"missing '{w}'" for w in words if w not in first[1]]
    bad += [f"unexpected '{w}'" for w in absent if w in first[1]]
    if (root / SCAN / "sources").exists() and sorted(p.name for p in (root / SCAN / "sources").iterdir()) != SAVED:
        bad.append("sources/ changed")
    results.append(bad)
    print(("FAIL " if bad else "ok   ") + name + "".join(f"\n       - {b}" for b in bad) + ("\n" + first[1] if bad else ""))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve(); work.mkdir(parents=True, exist_ok=True)
    if HERE in work.parents or work == HERE: sys.exit("--work must be outside the fixture")
    S, R = SCAN_PY, TRACE_PY

    # competitor-scan
    case(work, "scan good", S, None, 0, "0 blockers", "S-03: stale", "S-04-tarrowmesh-overview.md line 6: text addressed to tools", "S-04-tarrowmesh-overview.md line 18", "9 unknown", absent=("blocker ",))
    case(work, "scan unknown cell with a guess", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="tarrowmesh", criterion="price").update(finding="probably about 5.00")), 1, "unknown, yet it has a finding")
    case(work, "scan guess word in a sourced cell", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="quarnby", criterion="clash").update(finding="Clash alerts, probably on every plan")), 0, "guess word 'probably'")
    case(work, "scan source id not registered", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="quarnby", criterion="price").update(sources="S-09")), 1, "source S-09 is not in sources.csv")
    case(work, "scan criterion not agreed", S, lambda t: edit(t / "criteria.csv", lambda rows: where(rows, id="offline").update(agreed_by="", agreed_on="")), 1, "criteria.csv offline: not agreed")
    case(work, "scan cell missing", S, lambda t: edit(t / "comparison.csv", lambda rows: rows.remove(where(rows, alternative="velloran", criterion="data-location"))), 1, "no cell for velloran/data-location")
    case(work, "scan read after the scan date", S, lambda t: edit(t / "sources.csv", lambda rows: where(rows, id="S-02").update(retrieved_on="2026-12-05")), 1, "retrieved on 2026-12-05, after the scan date")
    case(work, "scan finding copied at length", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="tallowby", criterion="offline").update(
        finding='"The phone app shows your bookings and lets you make new ones with no connection; they are sent when you are back online." The page goes on to describe the same offline feature for tablets as well.')), 0, "words (limit 30)", "a quotation of more than 15 words")
    case(work, "scan no do-nothing", S, lambda t: (edit(t / "alternatives.csv", lambda rows: rows.remove(where(rows, id="spreadsheet"))),
        edit(t / "comparison.csv", lambda rows: rows.__setitem__(slice(None), [r for r in rows if r["alternative"] != "spreadsheet"]))), 0, "no alternative of kind do-nothing")
    case(work, "scan internal source for a rival", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="velloran", criterion="clash").update(sources="S-05")), 0, "cites internal source S-05 for a rival")
    case(work, "scan in-house cell that is not a fact", S, lambda t: edit(t / "comparison.csv", lambda rows: where(rows, alternative="in-house", criterion="clash").update(
        status="sourced", finding="Would be whatever we chose to build", sources="S-05", notes="")), 0, "'Would be' is not a stated fact")
    case(work, "scan stand-in agreement", S, lambda t: edit(t / "criteria.csv", lambda rows: where(rows, id="price").update(agreed_by="TEST STAND-IN")), 1, "is a stand-in or test value")
    case(work, "scan file outside sources", S, lambda t: edit(t / "sources.csv", lambda rows: where(rows, id="S-01").update(file="tallowby-features.md")), 1, "S-01: file is not inside sources/")
    case(work, "scan old source columns", S, lambda t: (t / "sources.csv").write_text("id,title,owner,address,kind,published_on,read_on,file\n", encoding="utf-8"), 2, "sources.csv must have exactly these columns")
    case(work, "scan too many unknowns", S, lambda t: edit(t / "comparison.csv", lambda rows: [r.update(status="unknown", finding="", sources="", notes="not read") for r in rows if r["alternative"] in ("velloran", "quarnby")]), 0, "more than 1 in 3 cells are unknown", "alternative velloran: no source answers any criterion")
    case(work, "scan missing table", S, lambda t: (t / "criteria.csv").unlink(), 2, "criteria.csv is not there")

    # requirements-discovery
    case(work, "trace good", R, None, 0, "0 blockers, 0 major", "7 live requirements with no priority")
    case(work, "trace text addressed to tools", R, None, 0, "notes-p04.md line 6: text addressed to tools", "0 blockers, 1 major", extra=("--material", "handed-over"))
    case(work, "trace one requirement, two needs", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-02").update(need="N-02;N-01")), 0, "0 blockers, 0 major")
    case(work, "trace priority set by nobody", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-02").update(priority="should")), 1, "R-02: a priority with no priority_by")
    case(work, "trace stand-in priority", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-01").update(priority_by="STAND-IN for the product lead")), 1, "R-01: priority_by 'STAND-IN for the product lead' is a stand-in")
    case(work, "trace test priority", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-07").update(priority="could", priority_by="Test approver", priority_on="2026-12-01")), 1, "R-07: priority_by 'Test approver' is a stand-in")
    case(work, "trace agreed with no priority", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-07").update(status="agreed")), 1, "R-07: agreed with no priority")
    case(work, "trace no evidence", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-06").update(evidence="", assumptions="")), 1, "R-06: no evidence and no assumption")
    case(work, "trace evidence id missing", R, lambda t: edit(t / "needs.csv", lambda rows: where(rows, id="N-07").update(evidence="EV-99")), 1, "evidence EV-99 is not in evidence.csv")
    case(work, "trace brief only, not an assumption", R, lambda t: edit(t / "needs.csv", lambda rows: where(rows, id="N-06").update(status="proposed", assumptions="")), 0, "need N-06: rests only on a brief's say-so")
    case(work, "trace conflict named one way", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-04").update(conflicts_with="")), 1, "R-03: conflicts with R-04, but R-04 does not name it back", "R-04: status conflict with nothing")
    case(work, "trace need not marked in conflict", R, lambda t: edit(t / "needs.csv", lambda rows: where(rows, id="N-05").update(status="proposed")), 0, "need N-05: a requirement serving it is in conflict")
    case(work, "trace out of scope without words", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-09").update(evidence="")), 0, "R-09: out of scope without citing the person's words")
    case(work, "trace merged without a target", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-07").update(status="merged")), 1, "R-07: merged, but notes do not say")
    case(work, "trace duplicate left in", R, lambda t: edit(t / "needs.csv", lambda rows: rows.append(dict(where(rows, id="N-01"), id="N-10", outcome="know an item is booked already before they set off to use it", notes=""))), 0, "nearly the same words as N-10")
    case(work, "trace solution as a need", R, lambda t: edit(t / "requirements.csv", lambda rows: where(rows, id="R-02").update(statement="An export to spreadsheet button on the bookings page")), 0, "'export' may name a solution")
    case(work, "trace contact details", R, lambda t: edit(t / "evidence.csv", lambda rows: where(rows, id="EV-07").update(basis="2 of 6; ask name@example.com")), 1, "EV-07 basis: looks like an email address")
    case(work, "trace no discovery page", R, lambda t: (t / "discovery.md").unlink(), 1, "discovery.md: not there", "assumption A-01 is not in discovery.md")

    failed = sum(bool(b) for b in results)
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
