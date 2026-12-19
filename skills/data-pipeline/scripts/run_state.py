#!/usr/bin/env python3
"""Keeps the run record of a pipeline (logs/run.json): what ran, what it wrote, what a person approved, what is next.

    python scripts/run_state.py --out <project> --check
    python scripts/run_state.py --out <project> --stage <skill> --status done|skipped|failed [--in <its outputs>] [--note "..."]
    python scripts/run_state.py --out <project> --approve <skill> --by "<name>" --words "<their exact words>" [--on YYYY-MM-DD]
    python scripts/run_state.py --out <project> --approve <skill> --by "<name>"       (the person, at their own terminal)
    python scripts/run_state.py --out <project> --promote <folder data-validate judged>

--check    change nothing: print every planned stage and its state, whether recorded outputs, the tables in
           data/ready/ and the inputs are unchanged, and what comes next
--stage    record one stage. --in names the files or folders it wrote (as typed, or relative to the project); each
           file is fingerprinted. A stage the plan marks "gate" becomes "awaiting approval", and no later stage can
           be recorded until it is approved. Recording a stage again with the same files changes nothing for the
           stages after it; with different files, every later stage is out of date until it is run and recorded again
--approve  record a person's approval of a gate. With --words it records what the person said, word for word, with
           their name and the day they said it (--on, default today): nothing is approved without both, and the
           words are never written for them. Without --words it needs a real terminal and the stage name typed back.
           Either way an approval holds only while the stage's outputs stay as they were
--promote  copy the tables data-validate judged ready to data/ready/ and fingerprint them there. Refused unless
           data-validate is finished (approved, where it is a gate), its verdict is "ready", and every table in the
           folder is byte for byte the one it judged
--config   the plan, if it is not config/data-pipeline.json: {"confirmed": true, "stages": [{"skill": "data-intake"},
           {"skill": "data-profile", "gate": true}, {"skill": "clean-locations", "skip": "no place columns"}]}

Exit 0 done, 1 done with blockers (something changed, failed or is out of date), 2 could not run.
"""
import argparse, hashlib, json, re, shutil, sys
from datetime import date, datetime, timezone
from pathlib import Path

FINISHED = ("done", "approved", "skipped")
VALIDATE = "data-validate"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stop(message):
    print(f"could not run: {message}", file=sys.stderr)
    sys.exit(2)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def changed(out, files):
    """The recorded files ({path: sha256}) that are gone or no longer match."""
    return [p for p, digest in (files or {}).items() if not (out / p).is_file() or sha256(out / p) != digest]


def number(run, order):
    """Each record carries two counts of the run's clock (tick), which moves on by one whenever a record is written.
    seq: when the stage was last recorded. changed: when the files it recorded last differed from the time before.
    Records made before stages were numbered are numbered here, in the order of the time they were recorded."""
    stages = run["stages"]
    if any("seq" not in s for s in stages):
        place = lambda s: order.index(s["skill"]) if s["skill"] in order else len(order)
        for n, s in enumerate(sorted(stages, key=lambda s: (s.get("when", ""), place(s))), 1):
            s["seq"] = s["changed"] = n
    run["tick"] = max([run.get("tick", 0)] + [s["seq"] for s in stages])


def out_of_date(key, order, done):
    """The earlier stage whose files changed after this one was last recorded, or nothing."""
    mine = done.get(key)
    if not mine or mine["status"] == "skipped":
        return None
    return next((k for k in order[:order.index(key)] if k in done and done[k]["changed"] > mine["seq"]), None)


def said_on(text):
    """The day an approval was given: --on, or today."""
    if not text:
        return now()[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        stop(f"--on is the day the person approved, as YYYY-MM-DD; got {text!r}")


def check(out, cfg, plan, order, run, done, state):
    problems, ready = 0, run.get("ready") or {}
    for s in plan:
        k, st = s["skill"], done.get(s["skill"], {})
        moved, late = changed(out, st.get("outputs")), out_of_date(k, order, done)
        notes = []
        if moved:
            notes.append(f"{len(moved)} output(s) changed or gone" + (": its approval no longer holds" if st.get("status") == "approved" else ""))
        if late:
            notes.append(f"out of date: the files of {late} changed after this was recorded: run it again")
        if state(k) in ("skipped", "failed"):
            notes.append(st.get("note") or s["skip"])
        problems += bool(moved) + bool(late) + (state(k) == "failed")
        print(f"{state(k):<18} {k:<24} {len(st.get('outputs') or {}):>3} file(s)" + ("  gate" if s["gate"] else "")
              + ("  | " + "; ".join(n for n in notes if n) if any(notes) else ""))
    ipath = out / "logs/inputs.json"
    inputs = json.loads(ipath.read_text(encoding="utf-8"))["inputs"] if ipath.is_file() else []
    bad = sum(not (out / r["path"]).is_file() or sha256(out / r["path"]) != r["sha256"] for r in inputs)
    tables = ready.get("tables") or {}
    stale = changed(out, tables)
    loose = [f.name for f in sorted((out / "data/ready").glob("*")) if f.is_file() and not f.name.startswith(".") and f"data/ready/{f.name}" not in tables]
    todo = next((k for k in order if state(k) not in FINISHED), None)
    print(f"\nplan: {len(plan)} stage(s), confirmed: {'yes' if cfg.get('confirmed') is True else 'no'}")
    print("stages: " + ", ".join(f"{sum(state(k) == v for k in order)} {v}" for v in ("done", "approved", "awaiting approval", "skipped", "failed", "pending")))
    print(f"inputs: {len(inputs)} recorded, {bad} changed or gone")
    print(f"ready: {len(tables)} table(s) fingerprinted in data/ready, {len(stale)} changed or gone since"
          + (f"; {len(loose)} file(s) there were never recorded (a note, not a blocker)" if loose else ""))
    print("next: " + (f"a person approves {todo}" if todo and state(todo) == "awaiting approval" else todo or "nothing: every stage is finished"))
    print(f"blockers: {problems + bad + len(stale)}")
    sys.exit(1 if problems + bad + len(stale) else 0)


def approve(a, out, key, done, state):
    st = done.get(key)
    if not st or st["status"] != "awaiting approval":
        stop(f"{key} is not awaiting approval (it is {state(key)})")
    if changed(out, st.get("outputs")):
        stop(f"the outputs of {key} changed after it was recorded. Record the stage again, then approve.")
    who, on = a.by.strip(), said_on(a.on)
    if not who:
        stop('say who approves: --by "<their name or initials>". Nothing was approved.')
    if re.search(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", who, re.I):
        stop('--by is a test or stand-in. Only the person who approves is recorded. Nothing was approved.')
    if a.words is not None:                                 # the person said it in words: record exactly that
        words = a.words.strip()
        if not words:
            stop('--words is empty. Quote what the person said, word for word; an approval is never inferred. Nothing was approved.')
        how = "said in words, recorded for them"
    else:                                                   # the person themselves, at a terminal
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            stop("an approval is a person's decision: made at their own terminal, or recorded from what they said with "
                 '--words "<their exact words>". Nothing was approved.')
        print(f"Stage {key}: {len(st['outputs'])} file(s), recorded {st['when']}.\nHave you reviewed them? Type the stage name to approve, anything else to cancel.")
        if input("> ").strip() != key:
            stop("not approved")
        words, how = "", "typed at their own terminal"
    st.update(status="approved", approved_by=who, approved_on=on, approved_words=words, approved_how=how)
    quoted = (': "' + " ".join(words.replace("|", "/").split()) + '"') if words else ""
    with open(out / "logs/decisions.md", "a", encoding="utf-8") as f:
        f.write(f"- {on} | decision | stage {key} approved{quoted} | decided by {who.replace('|', '/')}\n")


def record(a, out, key, plan, order, run, done, state):
    if not a.status:
        stop("give --status done, skipped or failed")
    if a.status != "done" and not a.note.strip():
        stop(f'a stage is {a.status} only with a reason: --note "..."')
    held = [k for k in order[:order.index(key)] if state(k) not in FINISHED]
    if held and a.status == "done":
        stop(f"{held[0]} comes first and is {state(held[0])}" + (": a person approves it" if state(held[0]) == "awaiting approval" else ""))
    files = {}
    for src in a.src:
        p = Path(src) if Path(src).exists() else out / src  # as typed, else relative to the project
        if not p.exists():
            stop(f"nothing at {p}")
        for f in ([p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file() and not q.name.startswith("."))):
            if out not in f.resolve().parents:
                stop(f"{f} is outside the project")
            files[f.resolve().relative_to(out).as_posix()] = sha256(f)
    gate = next(s for s in plan if s["skill"] == key)["gate"]
    old = done.get(key, {})
    same_files = (old.get("outputs") or {}) == files
    status = "awaiting approval" if gate and a.status == "done" else a.status
    if status == "awaiting approval" and old.get("status") == "approved" and same_files:
        status = "approved"                                 # the person approved exactly these files
    if old and same_files and old.get("note") == a.note.strip() and old.get("status") == status and not out_of_date(key, order, done):
        return                                              # recorded already: running twice changes nothing
    run["tick"] += 1
    new = dict(skill=key, status=status, outputs=files, note=a.note.strip(), when=now(), seq=run["tick"],
               changed=old.get("changed", 0) if same_files else run["tick"])
    if status == "approved":
        new.update({k: v for k, v in old.items() if k.startswith("approved_")})
    done[key] = new


def promote(a, out, done, state, run):
    st = done.get(VALIDATE)
    if not st or st["status"] not in ("done", "approved"):
        stop(f"{VALIDATE} is {state(VALIDATE) if st else 'not recorded'}: tables are promoted only once it is finished"
             + (", and a person approves it first" if st and st["status"] == "awaiting approval" else ""))
    report = next((p for p in st["outputs"] if p.endswith("validation.json")), None)
    if not report or changed(out, {report: st["outputs"][report]}):
        stop(f"the validation.json that {VALIDATE} recorded is missing or has changed. Validate and record again.")
    result = json.loads((out / report).read_text(encoding="utf-8"))
    if result.get("verdict") != "ready":
        stop(f"{VALIDATE} says '{result.get('verdict')}': nothing is promoted")
    judged = {r["table"]: r["sha256"] for r in result.get("inputs", [])}
    src = Path(a.promote) if Path(a.promote).is_dir() else out / a.promote
    found = {f.stem: f for f in sorted(src.glob("*.csv"))} if src.is_dir() else {}
    if set(found) != set(judged):
        stop(f"{src} does not hold exactly the {len(judged)} table(s) {VALIDATE} judged (it holds {len(found)})")
    differ = [t for t, f in found.items() if sha256(f) != judged[t]]
    if differ:
        stop(f"{len(differ)} table(s) in {src} are not the ones {VALIDATE} judged: {', '.join(differ)}. Validate again.")
    ready = out / "data/ready"
    ready.mkdir(parents=True, exist_ok=True)
    for t, f in found.items():
        if not (ready / f.name).is_file() or sha256(ready / f.name) != judged[t]:
            shutil.copyfile(f, ready / f.name)
    tables = {f"data/ready/{f.name}": judged[t] for t, f in found.items()}
    if (run.get("ready") or {}).get("tables") != tables:
        run["ready"] = {"from": src.resolve().relative_to(out).as_posix() if out in src.resolve().parents else str(src), "when": now(), "tables": tables}
    print(f"promoted: {len(tables)} table(s) copied to data/ready and fingerprinted")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--config")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stage")
    ap.add_argument("--status", choices=["done", "skipped", "failed"])
    ap.add_argument("--in", dest="src", nargs="*", default=[])
    ap.add_argument("--note", default="")
    ap.add_argument("--approve")
    ap.add_argument("--by", default="")
    ap.add_argument("--words")
    ap.add_argument("--on", default="")
    ap.add_argument("--promote")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    cpath, rpath = Path(a.config) if a.config else out / "config/data-pipeline.json", out / "logs/run.json"
    acting = a.stage or a.approve or a.promote
    if not cpath.is_file() and acting and not a.check:
        stop(f"no plan at {cpath}. Draft it, and a person confirms it.")
    if not cpath.is_file():
        print(f"no plan yet at {cpath}: nothing has been agreed")
    cfg = json.loads(cpath.read_text(encoding="utf-8")) if cpath.is_file() else {}
    plan = [dict(skill=s["skill"], gate=bool(s.get("gate")), skip=s.get("skip", "")) for s in cfg.get("stages", [])]
    order = [s["skill"] for s in plan]
    if len(set(order)) != len(order):
        stop("a skill is in the plan twice")
    run = json.loads(rpath.read_text(encoding="utf-8")) if rpath.is_file() else {"version": 1, "started": now(), "params": {}, "plan": [], "stages": []}
    number(run, order)
    done = {s["skill"]: s for s in run["stages"]}

    def state(k):
        if k in done:
            return done[k]["status"]
        return "skipped" if next((s["skip"] for s in plan if s["skill"] == k), "") else "pending"

    if a.check or not acting:
        check(out, cfg, plan, order, run, done, state)
    if cfg.get("confirmed") is not True:
        stop(f'{cpath} is not confirmed. A person sets "confirmed": true, or says yes in words that are recorded; it is never inferred.')
    key = a.approve or a.stage or VALIDATE
    if key not in order:
        stop(f"{key} is not in the plan. A person adds it to the config first.")
    if a.approve:
        approve(a, out, key, done, state)
    elif a.stage:
        record(a, out, key, plan, order, run, done, state)
    else:
        promote(a, out, done, state, run)
    run["plan"], run["stages"] = plan, [done[k] for k in order if k in done]
    text = json.dumps(run, indent=1) + "\n"
    if not rpath.is_file() or rpath.read_text(encoding="utf-8") != text:
        rpath.parent.mkdir(parents=True, exist_ok=True)
        rpath.write_text(text, encoding="utf-8")
    if a.approve or a.stage:
        st = done[key]
        print(f"stage {key}: {st['status']}, {len(st.get('outputs') or {})} file(s) fingerprinted")
    todo = next((k for k in order if state(k) not in FINISHED), None)
    print("next: " + (f"a person approves {todo}" if todo and state(todo) == "awaiting approval" else todo or "nothing: every stage is finished"))


if __name__ == "__main__":
    main()
