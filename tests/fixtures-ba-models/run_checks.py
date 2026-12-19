"""Runs the stakeholder and modelling scripts on the invented project and on broken copies of it, and compares
with truth.json; then checks the three filled documents with plain-report and builds them.

    python3 -I tests/fixtures-ba-models/run_checks.py --work <an empty scratch folder>

Each case copies handover/ to <work>/<case>/, changes one thing, runs a script twice, and expects the same
output both times, an exit code and given words. The fixture itself is never written to. Prints one line a
case and a count; exit 1 if any case fails. Everything here is invented.
"""
import argparse, csv, json, pathlib, re, shutil, struct, subprocess, sys, zipfile, zlib

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
STK = SKILLS / "stakeholder-analysis/scripts/check_stakeholders.py"
DRAW, MODELS = SKILLS / "business-modelling/scripts/draw_model.py", SKILLS / "business-modelling/scripts/check_models.py"
DRAWIO = SKILLS / "draw-diagram/scripts/check_drawio.py"
STYLE, FACTS, BUILD = (SKILLS / "plain-report/scripts" / n for n in ("check_style.py", "check_facts.py", "build_docx.py"))
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
ON, ST, M = TRUTH["on"], "analysis/stakeholders", "analysis/models/claims"
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def project(work, name):
    root = work / name
    shutil.rmtree(root, ignore_errors=True)
    shutil.copytree(HERE / "handover", root)
    return root


def edit(path, old, new):
    t = path.read_text(encoding="utf-8")
    assert old in t, f"{old!r} not in {path}"
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def png(path, w=240, h=120):
    raw = b"".join(b"\x00" + bytes([230, 230, 230] * w) for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def case(work, name, setup, script, args, code, words=(), absent=(), after=None):
    root = project(work, name)
    if setup: setup(root)
    c1, o1 = run(script, *args, cwd=root)
    c2, o2 = run(script, *args, cwd=root)
    why = []
    if o1 != o2: why.append("output differs between two runs")
    if c1 != code: why.append(f"exit {c1}, expected {code}")
    why += [f"missing '{w}'" for w in words if w not in o1]
    why += [f"unexpected '{w}'" for w in absent if w in o1]
    if after and not why: why += after(root, o1) or []
    results.append((name, why))
    print(f"{'ok  ' if not why else 'FAIL'} {name}" + "".join(f"\n       - {w}" for w in why) + ("\n" + o1[-600:] if why else ""))


def facts_of(root, folder):
    return {r["id"]: r for r in csv.DictReader(open(root / folder / "facts.csv", encoding="utf-8"))}


def stk_truth(root, out):
    f, t = facts_of(root, ST), TRUTH["stakeholders"]
    why = [f"{k} says '{f.get(k, {}).get('says')}'" for k, v in t["says"].items() if f.get(k, {}).get("says") != v]
    why += [f"{k} audience is {f[k]['audience']}" for k in f if bool(re.search("stance|influence", f[k]["says"], re.I)) != (f[k]["audience"] == "internal")]
    if len(f) != t["facts"]: why.append(f"{len(f)} facts, expected {t['facts']}")
    c, o = run(DRAWIO, "--in", root / ST, cwd=root)
    if c != 0: why.append(f"check_drawio: {o.strip()[-200:]}")
    return why


def mod_truth(root, out):
    f = facts_of(root, M)
    return [f"{k} says '{f.get(k, {}).get('says')}'" for k, v in TRUTH["models"]["says"].items() if f.get(k, {}).get("says") != v]


def drawio_ok(name):
    def after(root, out):
        c, o = run(DRAWIO, "--in", root / M / name, cwd=root)
        return [] if c == 0 else [f"check_drawio: {o.strip()[-300:]}"]
    return after


def no_file(rel):
    return lambda root, out: [f"{rel} was written"] if (root / rel).exists() else []


def document(work, name, draft, template, change=None, code=0, words=()):
    """Facts first, then style, then the Word build of a filled document, after the scripts wrote their facts."""
    root = project(work, name)
    run(STK, "--in", ST, "--people", "project/people.csv", "--on", ON, cwd=root)
    run(MODELS, "--in", M, "--people", "project/people.csv", cwd=root)
    for p in ("owners", "grid"): png(root / ST / f"{p}.png")
    for p in ("current", "target", "context"): png(root / M / f"{p}.png")
    if change: edit(root / draft, *change)
    src = ["analysis/sources.csv", f"{ST}/facts.csv", f"{M}/facts.csv"]
    c1, o1 = run(FACTS, "--in", draft, "--sources", *src, "--people", "project/people.csv", cwd=root)
    c2, o2 = run(STYLE, "--in", draft, "--template", SKILLS / template, cwd=root)
    why = [] if c1 == code else [f"check_facts exit {c1}, expected {code}"]
    why += [f"missing '{w}'" for w in words if w not in o1]
    if code == 0:
        if c2 != 0: why.append("check_style found blockers")
        c3, o3 = run(BUILD, "--in", draft, "--out", "out/doc.docx", cwd=root)
        if c3 != 0: why.append(f"build_docx exit {c3}")
        else:
            with zipfile.ZipFile(root / "out/doc.docx") as z:
                body = z.read("word/document.xml").decode("utf-8")
            if re.search(r"\{[A-Z]+-\d", body): why.append("a source tag reached the Word copy")
    results.append((name, why))
    print(f"{'ok  ' if not why else 'FAIL'} {name}" + "".join(f"\n       - {w}" for w in why) + ("\n" + (o1 + o2)[-600:] if why else ""))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work).resolve(); work.mkdir(parents=True, exist_ok=True)
    base = ["--in", ST, "--people", "project/people.csv", "--on", ON]
    sf, hf, rf, cf = (pathlib.Path(ST) / n for n in ("stakeholders.csv", "history.csv", "raci.csv", "contacts.csv"))
    case(work, "stakeholders: the register as handed over", None, STK, base, 0, ["0 blockers, 0 gaps, 2 overdue", "5 contacts", "wrote 18 facts"], after=stk_truth)
    case(work, "stakeholders: a stance outside its words", lambda r: edit(r / sf, "Critic,Supporter,Ana", "Hostile,Supporter,Ana"), STK, base, 1, ["stance 'Hostile'"])
    case(work, "stakeholders: an owner from the client's side", lambda r: edit(r / sf, "Champion,Ben Sample", "Champion,Dee Sample"), STK, base, 1, ["not on our side"])
    case(work, "stakeholders: high influence and no owner", lambda r: edit(r / sf, "Neutral,Cy Sample,Call,Monthly", "Neutral,,Call,Monthly"), STK, base, 1, ["High influence and no owner"])
    case(work, "stakeholders: a contact with someone not in the register", lambda r: edit(r / cf, "2026-12-15,Dee Sample", "2026-12-15,Zed Sample"), STK, base, 1, ["'Zed Sample' is not in stakeholders.csv"])
    case(work, "stakeholders: a date with slashes", lambda r: edit(r / cf, "2026-12-15,Dee", "15/12/2026,Dee"), STK, base, 1, ["not YYYY-MM-DD"])
    case(work, "stakeholders: an area with two accountable", lambda r: edit(r / rf, "Cy Sample,Gus Sample,", "Cy Sample,Gus Sample; Dee Sample,"), STK, base, 1, ["2 accountable"])
    case(work, "stakeholders: an area with no responsible", lambda r: edit(r / rf, "Test access,Cy Sample,", "Test access,,"), STK, base, 1, ["no responsible"])
    case(work, "stakeholders: a judgement recorded by a stand-in", lambda r: edit(r / hf, "time (M-1:14),Ana Sample", "time (M-1:14),Stand-in Analyst"), STK, base, 1, ["'by' must be the name"])
    case(work, "stakeholders: a judgement recorded by 'test'", lambda r: edit(r / hf, "time (M-1:14),Ana Sample", "time (M-1:14),test"), STK, base, 1, ["'by' must be the name"])
    case(work, "stakeholders: a judgement with no reason", lambda r: edit(r / hf, "said the new form would save their team time (M-1:14)", ""), STK, base, 1, ["no reason"])
    case(work, "stakeholders: a shorter timebox makes more overdue", None, STK, base + ["--timebox-days", "7"], 0, ["4 overdue", "overdue Fay Sample", "overdue Hal Sample"])
    case(work, "stakeholders: a group with no owner is a gap", lambda r: edit(r / sf, "Ivy Sample,Finance,", "Ivy Sample,Records,"), STK, base, 0,
         ["gap group 'Records' has no owner"], after=lambda r, o: [] if "legend_gap" in (r / ST / "owners.drawio").read_text() else ["owners picture lacks the no-owner key"])
    case(work, "stakeholders: a critic not contacted in the period is a gap", None, STK, base + ["--from", "2026-12-01"], 0, ["gap Eve Sample: High influence, Critic"])
    case(work, "stakeholders: --check writes nothing", None, STK, base + ["--check"], 0, ["0 blockers"], after=no_file(f"{ST}/facts.csv"))
    case(work, "stakeholders: refuses a register in received/", lambda r: shutil.copytree(r / ST, r / "project/received/st"), STK,
         ["--in", "project/received/st", "--people", "project/people.csv", "--on", ON], 1, ["STOP received"])
    case(work, "models: current process facts", None, MODELS, ["--in", M, "--people", "project/people.csv"], 0, [TRUTH["models"]["summary"]], after=mod_truth)
    case(work, "models: target before the current is confirmed", lambda r: edit(r / M / "model.json", '"confirmed": true', '"confirmed": false'), MODELS,
         ["--in", M], 1, ["STOP current-unconfirmed"], after=no_file(f"{M}/facts.csv"))
    case(work, "models: confirmed by a stand-in", lambda r: edit(r / M / "model.json", "Fay Sample", "Stand-in"), MODELS, ["--in", M], 1, ["STOP current-unconfirmed"])
    case(work, "models: confirmed by 'test'", lambda r: edit(r / M / "model.json", "Fay Sample", "test"), MODELS, ["--in", M], 1, ["STOP current-unconfirmed"])
    case(work, "models: the person accepts the unconfirmed rule", lambda r: edit(r / M / "model.json", '"confirmed": true', '"confirmed": false') or
         edit(r / M / "model.json", '"accept": []', '"accept": ["current-unconfirmed"]'), MODELS, ["--in", M], 0, ["0 blockers"])
    case(work, "models: no target needs no confirmation", lambda r: (r / M / "target.csv").unlink() or edit(r / M / "model.json", '"confirmed": true', '"confirmed": false'),
         MODELS, ["--in", M], 0, ["current 8 steps"], absent=["target"])
    case(work, "models: a gap of an unknown kind", lambda r: edit(r / M / "gaps.csv", ",technology,Cy Sample,R-3", ",tech,Cy Sample,R-3"), MODELS, ["--in", M], 1, ["kind 'tech'"])
    case(work, "models: a gap owner not in people.csv", lambda r: edit(r / M / "gaps.csv", "data,Gus Sample", "data,Gus Sampel"), MODELS,
         ["--in", M, "--people", "project/people.csv"], 1, ["'Gus Sampel' is not in people.csv"])
    case(work, "models: a step with no source", lambda r: edit(r / M / "current.csv", "task,S8,,M-1:15", "task,S8,,"), MODELS, ["--in", M], 1, ["current S7: no source"])
    draw = lambda kind, src, out, *x: ["--kind", kind, "--in", f"{M}/{src}", "--out", f"{M}/{out}", *x]
    case(work, "draw: the current process", None, DRAW, draw("process", "current.csv", "current.drawio"), 0, [TRUTH["models"]["current"]], after=drawio_ok("current.drawio"))
    case(work, "draw: the target process", None, DRAW, draw("process", "target.csv", "target.drawio"), 0, [TRUTH["models"]["target"]], after=drawio_ok("target.drawio"))
    case(work, "draw: the context", None, DRAW, draw("context", "context.csv", "context.drawio", "--system", "Expense system"), 0, [TRUTH["models"]["context"]], after=drawio_ok("context.drawio"))
    case(work, "draw: a next that names no step", lambda r: edit(r / M / "current.csv", "task,S4,,M-1:7", "task,S9,,M-1:7"), DRAW,
         draw("process", "current.csv", "current.drawio"), 1, ["next 'S9' is not a step", "nothing written"], after=no_file(f"{M}/current.drawio"))
    case(work, "draw: a choice with one way out", lambda r: edit(r / M / "current.csv", "S5:Yes;S6:No", "S5:Yes"), DRAW, draw("process", "current.csv", "c.drawio"), 1, ["a decision needs 2"])
    case(work, "draw: an id used twice", lambda r: edit(r / M / "current.csv", "S7,Finance,Pay claim", "S5,Finance,Pay claim"), DRAW, draw("process", "current.csv", "c.drawio"), 1, ["id 'S5' is used more than once"])
    case(work, "draw: a step no start reaches", lambda r: (r / M / "current.csv").open("a").write("S9,Finance,File the form,task,S8,,M-1:13\n"), DRAW,
         draw("process", "current.csv", "c.drawio"), 1, ["S9: no start reaches it"])
    case(work, "draw: no end", lambda r: edit(r / M / "current.csv", "Paid,end,,,", "Paid,task,S1,,"), DRAW, draw("process", "current.csv", "c.drawio"), 1, ["no end"])
    case(work, "draw: a context row with no flow", lambda r: edit(r / M / "context.csv", "Ledger,,Posted payments", "Ledger,,"), DRAW,
         draw("context", "context.csv", "x.drawio", "--system", "Expense system"), 1, ["Ledger: no flow in or out"])
    case(work, "draw: refuses to write in received/", None, DRAW, ["--kind", "process", "--in", f"{M}/current.csv", "--out", "project/received/c.drawio"], 1, ["STOP received"])
    document(work, "document: the engagement plan for the client", f"{ST}/engagement-plan.md", "stakeholder-analysis/assets/engagement-plan.md")
    document(work, "document: the internal stakeholder map", f"{ST}/stakeholder-map.md", "stakeholder-analysis/assets/stakeholder-map.md")
    document(work, "document: the process models", f"{M}/models.md", "business-modelling/assets/business-models.md")
    document(work, "document: a client plan that cites a person's stance", f"{ST}/engagement-plan.md", "stakeholder-analysis/assets/engagement-plan.md",
             change=("| Ana Sample | Finance, Operations | 3 | 6 {STK-10} |", "| Ana Sample | Finance, Operations | 3 | 6 {STK-10, STK-14} |"),
             code=1, words=["STK-14 is internal and this goes to the client"])
    document(work, "document: a client plan whose count is not the fact's", f"{ST}/engagement-plan.md", "stakeholder-analysis/assets/engagement-plan.md",
             change=("| Ana Sample | Finance, Operations | 3 | 6 {STK-10} |", "| Ana Sample | Finance, Operations | 3 | 8 {STK-10} |"),
             code=1, words=["8 not in STK-10"])
    document(work, "document: a misspelt name in the Name column", f"{ST}/stakeholder-map.md", "stakeholder-analysis/assets/stakeholder-map.md",
             change=("| Eve Sample | Finance | High |", "| Eve Sampel | Finance | High |"),
             code=1, words=["'Eve Sampel' (name) is not in people.csv"])
    failed = sum(1 for _, why in results if why)
    print(f"{len(results)} cases, {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
