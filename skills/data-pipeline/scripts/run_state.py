#!/usr/bin/env python3
"""Keeps the run record of a pipeline (logs/run.json): what ran, what it wrote, what a person approved, what is next.

    python scripts/run_state.py --out <project> --check
    python scripts/run_state.py --out <project> --stage <skill> --status done|skipped|failed [--in <its outputs>] [--note "..."]
    python scripts/run_state.py --out <project> --approve <skill> --by "<who>"        (a person, at their own terminal)

--check    change nothing: print every planned stage and its state, whether recorded outputs and the inputs are
           unchanged, and what comes next
--stage    record one stage. --in names the files or folders it wrote (as typed, or relative to the project);
           each file is fingerprinted. A stage the
           plan marks "gate" becomes "awaiting approval", and no later stage can be recorded until it is approved
--approve  only for a person. It needs a real terminal and the stage name typed back; an approval holds only
           while the stage's outputs stay as they were

The plan is config/data-pipeline.json (or --config): {"confirmed": true, "stages": [{"skill": "data-intake"},
{"skill": "data-profile", "gate": true}, {"skill": "clean-locations", "skip": "no place columns"}]}.
Exit 0 done, 1 done with blockers (something changed, failed or is out of date), 2 could not run.
"""
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

FINISHED = ("done", "approved", "skipped")


def now(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""): h.update(block)
    return h.hexdigest()


def changed(out, stage):
    return [p for p, digest in (stage.get("outputs") or {}).items() if not (out / p).is_file() or sha256(out / p) != digest]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True); ap.add_argument("--config"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--stage"); ap.add_argument("--status", choices=["done", "skipped", "failed"]); ap.add_argument("--in", dest="src", nargs="*", default=[])
    ap.add_argument("--note", default=""); ap.add_argument("--approve"); ap.add_argument("--by", default="")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    cpath, rpath = Path(a.config) if a.config else out / "config/data-pipeline.json", out / "logs/run.json"
    if not cpath.is_file() and not a.check: stop(f"no plan at {cpath}. Draft it, and a person confirms it.")
    if not cpath.is_file(): print(f"no plan yet at {cpath}: nothing has been agreed")
    cfg = json.loads(cpath.read_text(encoding="utf-8")) if cpath.is_file() else {}
    plan = [dict(skill=s["skill"], gate=bool(s.get("gate")), skip=s.get("skip", "")) for s in cfg.get("stages", [])]
    order = [s["skill"] for s in plan]
    if len(set(order)) != len(order): stop("a skill is in the plan twice")
    run = json.loads(rpath.read_text(encoding="utf-8")) if rpath.is_file() else {"version": 1, "started": now(), "params": {}, "plan": [], "stages": []}
    done = {s["skill"]: s for s in run["stages"]}
    state = lambda k: done[k]["status"] if k in done else "skipped" if next(s for s in plan if s["skill"] == k)["skip"] else "pending"

    if a.check or not (a.stage or a.approve):
        problems, when = 0, ""
        for s in plan:
            st, k = done.get(s["skill"], {}), s["skill"]
            moved = changed(out, st)
            late = bool(st) and st.get("status") != "skipped" and st.get("when", "") < when
            when = max(when, st.get("when", "")) if st.get("status") != "skipped" else when
            notes = ([f"{len(moved)} output(s) changed or gone" + (": its approval no longer holds" if st.get("status") == "approved" else "")] if moved else []) \
                + (["recorded before an earlier stage was redone: run it again"] if late else []) + ([st.get("note") or s["skip"]] if state(k) in ("skipped", "failed") else [])
            problems += bool(moved) + late + (state(k) == "failed")
            print(f"{state(k):<18} {k:<24} {len(st.get('outputs') or {}):>3} file(s)" + ("  gate" if s["gate"] else "") + ("  | " + "; ".join(n for n in notes if n) if any(notes) else ""))
        ipath = out / "logs/inputs.json"
        inputs = json.loads(ipath.read_text(encoding="utf-8"))["inputs"] if ipath.is_file() else []
        bad = sum(not (out / r["path"]).is_file() or sha256(out / r["path"]) != r["sha256"] for r in inputs)
        todo = next((k for k in order if state(k) not in FINISHED), None)
        print(f"\nplan: {len(plan)} stage(s), confirmed: {'yes' if cfg.get('confirmed') is True else 'no'}")
        print("stages: " + ", ".join(f"{sum(state(k) == v for k in order)} {v}" for v in ("done", "approved", "awaiting approval", "skipped", "failed", "pending")))
        print(f"inputs: {len(inputs)} recorded, {bad} changed or gone")
        print("next: " + (f"a person approves {todo}" if todo and state(todo) == "awaiting approval" else todo or "nothing: every stage is finished"))
        print(f"blockers: {problems + bad}")
        sys.exit(1 if problems + bad else 0)

    if cfg.get("confirmed") is not True: stop(f'{cpath} is not confirmed. A person sets "confirmed": true; Claude never does.')
    key = a.approve or a.stage
    if key not in order: stop(f"{key} is not in the plan. A person adds it to the config first.")
    before = order[:order.index(key)]
    if a.approve:
        st = done.get(key)
        if not st or st["status"] != "awaiting approval": stop(f"{key} is not awaiting approval (it is {state(key)})")
        if changed(out, st): stop(f"the outputs of {key} changed after it was recorded. Record the stage again, then approve.")
        if not (sys.stdin.isatty() and sys.stdout.isatty()): stop("an approval is a person's decision, made at their own terminal. Refused.")
        if not a.by.strip(): stop('say who approves: --by "<name or initials>"')
        print(f"Stage {key}: {len(st['outputs'])} file(s), recorded {st['when']}.\nHave you reviewed them? Type the stage name to approve, anything else to cancel.")
        if input("> ").strip() != key: stop("not approved")
        st.update(status="approved", approved_by=a.by.strip(), approved_on=now())
        with open(out / "logs/decisions.md", "a", encoding="utf-8") as f: f.write(f"- {now()[:10]} | decision | stage {key} approved | decided by {a.by.strip()}\n")
    else:
        if not a.status: stop("give --status done, skipped or failed")
        if a.status != "done" and not a.note.strip(): stop(f'a stage is {a.status} only with a reason: --note "..."')
        held = [k for k in before if state(k) not in FINISHED]
        if held and a.status == "done": stop(f"{held[0]} comes first and is {state(held[0])}" + (": a person approves it" if state(held[0]) == "awaiting approval" else ""))
        files = {}
        for src in a.src:
            p = Path(src) if Path(src).exists() else out / src  # as typed, else relative to the project
            if not p.exists(): stop(f"nothing at {p}")
            for f in ([p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file() and not q.name.startswith("."))):
                if out not in f.resolve().parents: stop(f"{f} is outside the project")
                files[f.resolve().relative_to(out).as_posix()] = sha256(f)
        gate = next(s for s in plan if s["skill"] == key)["gate"]
        new = dict(skill=key, status="awaiting approval" if gate and a.status == "done" else a.status, outputs=files, note=a.note.strip())
        old = done.get(key, {})
        same = all(old.get(k) == v for k, v in new.items() if k != "status") and old.get("status") in (new["status"], "approved" if gate and a.status == "done" else new["status"])
        if not same: done[key] = dict(new, when=now())
    run["plan"], run["stages"] = plan, [done[k] for k in order if k in done]
    text = json.dumps(run, indent=1) + "\n"
    if not rpath.is_file() or rpath.read_text(encoding="utf-8") != text:
        rpath.parent.mkdir(parents=True, exist_ok=True); rpath.write_text(text, encoding="utf-8")
    st = done[key]
    print(f"stage {key}: {st['status']}, {len(st.get('outputs') or {})} file(s) fingerprinted")
    print("next: " + (f"a person approves {key}" if st["status"] == "awaiting approval" else next((k for k in order if state(k) not in FINISHED), "nothing: every stage is finished")))


if __name__ == "__main__":
    main()
