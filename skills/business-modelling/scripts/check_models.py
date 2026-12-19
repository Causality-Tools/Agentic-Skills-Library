"""Checks one model folder and counts what changes from the current process to the target, as facts a report
cites. Run from the project folder.

    python3 check_models.py --in analysis/models/<name> [--people project/people.csv] [--check]

Reads current.csv, and when they exist target.csv, gaps.csv and model.json. Writes facts.csv there (MOD- ids),
unless --check. A hand-off is a step followed by a step in another lane; fewer hand-offs usually means fewer
waits and fewer errors, so the facts give both counts.
model.json records who confirmed the current process: {"confirmed": true, "confirmed_by": "<name>",
"confirmed_on": "YYYY-MM-DD", "words": "<what they said>", "accept": []}. The name is never blank, a test or
a stand-in.
STOP current-unconfirmed   target.csv exists and the current process is not confirmed by a named person.
Blockers (exit 1): a step with no source; a pain with no source; a gap whose kind is not process, people, data,
technology or policy, or with no owner, no change or no source; an owner not in people.csv (with --people).
Exit 0 no blockers, 1 blockers or stopped, 2 could not run. The last line gives counts.
"""
import argparse, csv, json, pathlib, re, sys

STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)
GAP_KINDS = ("process", "people", "data", "technology", "policy")


def rows(p):
    return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(open(p, newline="", encoding="utf-8"))] if p.is_file() else None


def measure(steps):
    lane = {r["id"]: r["lane"] for r in steps}
    nxt = [(r["id"], n.split(":", 1)[0].strip()) for r in steps for n in r["next"].split(";") if n.strip()]
    hand = sum(1 for u, v in nxt if v in lane and lane[u] != lane[v])
    return {"steps": len(steps), "lanes": len({r["lane"] for r in steps}), "hand-offs": hand,
            "choices": sum(1 for r in steps if r["kind"] == "decision"), "pains": sum(1 for r in steps if r["pain"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--people"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    f = pathlib.Path(a.folder)
    if "received" in f.resolve().parts: print("STOP received: the model is kept beside received material, not in it"); sys.exit(1)
    try:
        cur, tgt, gaps = rows(f / "current.csv"), rows(f / "target.csv"), rows(f / "gaps.csv")
        cfg = json.loads((f / "model.json").read_text(encoding="utf-8")) if (f / "model.json").is_file() else {}
        people = {r["name"].strip() for r in csv.DictReader(open(a.people, newline="", encoding="utf-8"))} if a.people else None
        if cur is None: raise ValueError(f"{f / 'current.csv'} is missing")
    except (OSError, ValueError, KeyError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    who = str(cfg.get("confirmed_by") or "").strip()
    confirmed = cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who) and bool(cfg.get("confirmed_on"))
    if tgt is not None and not confirmed and "current-unconfirmed" not in cfg.get("accept", []):
        print("STOP current-unconfirmed: the people who do the work confirm the current process, by name, before a target is drawn")
        sys.exit(1)
    bad = []
    for name, steps in (("current", cur), ("target", tgt or [])):
        for r in steps:
            if not r.get("source"): bad.append(f"{name} {r['id']}: no source")
            if r.get("pain") and not r.get("source"): bad.append(f"{name} {r['id']}: a pain with no source")
    for g in gaps or []:
        if g["kind"] not in GAP_KINDS: bad.append(f"gap {g['id']}: kind '{g['kind']}' is not one of {'/'.join(GAP_KINDS)}")
        for col in ("owner", "change", "source"):
            if not g.get(col): bad.append(f"gap {g['id']}: no {col}")
        if people is not None and g.get("owner") and g["owner"] not in people: bad.append(f"gap {g['id']}: owner '{g['owner']}' is not in people.csv")
    facts, m = [], measure(cur)
    facts.append(f"Current process: steps {m['steps']}; lanes {m['lanes']}; hand-offs {m['hand-offs']}; choices {m['choices']}; pains {m['pains']}")
    if tgt is not None:
        t = measure(tgt)
        facts.append(f"Target process: steps {t['steps']}; lanes {t['lanes']}; hand-offs {t['hand-offs']}; choices {t['choices']}")
        facts.append(f"From current to target: steps {m['steps']} to {t['steps']}; hand-offs {m['hand-offs']} to {t['hand-offs']}")
    if gaps is not None:
        by = {k: sum(1 for g in gaps if g["kind"] == k) for k in GAP_KINDS}
        facts.append(f"Gaps: {len(gaps)}; " + "; ".join(f"{k} {n}" for k, n in by.items() if n))
    if confirmed: facts.append(f"Current process confirmed by {who} on {cfg['confirmed_on']}")
    for b in bad: print(f"BLOCKER {b}")
    if not a.check:
        with open(f / "facts.csv", "w", newline="", encoding="utf-8") as out:
            w = csv.writer(out, lineterminator="\n"); w.writerow(["id", "kind", "where", "dated", "audience", "says"])
            for k, says in enumerate(facts, 1):
                w.writerow([f"MOD-{k}", "fact", f"{f.as_posix()}/{'target.csv' if 'Target' in says or 'to target' in says else 'gaps.csv' if says.startswith('Gaps') else 'current.csv'}",
                            cfg.get("confirmed_on", ""), "client", says])
    print(f"{len(bad)} blockers; current {m['steps']} steps, {m['hand-offs']} hand-offs, {m['pains']} pains"
          + (f"; target {measure(tgt)['steps']} steps, {measure(tgt)['hand-offs']} hand-offs" if tgt is not None else "")
          + (f"; {len(gaps)} gaps" if gaps is not None else "") + ("" if a.check else f"; wrote {len(facts)} facts"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
