#!/usr/bin/env python3
"""TEMPLATE: an invented dataset with known answers. Copy it into the project, edit the blocks marked EDIT, run it.

  python make_synthetic.py --out data/work/synthetic-data                  # record-level tables for tests, plus truth.json
  python make_synthetic.py --out outputs/synthetic-data --aggregates-only  # summary tables only: use this for anything shown
  python make_synthetic.py --out <folder> --seed 7                         # the same settings, another dataset (method-check: one per run)

Everything it writes is made up. It opens no file except those listed in REFERENCE, so it cannot copy or fit real
records. The same SEED and settings give the same bytes on every run: it prints a checksum per file so two runs
can be compared. Standard library only.

As shipped it invents a small service: units in groups, people, and dated events with an outcome. Rename the
tables and columns to suit; keep the five parts (seed, settings, reference, planted answers, label).
"""
import argparse, csv, hashlib, json, pathlib, platform, random
from datetime import date, timedelta

SEED = 20260105                                   # EDIT: any whole number; change it to get a different dataset

# ---------- invented settings: every made-up number and name lives in this block (EDIT) ----------
SETTINGS = dict(
    label="synthetic",                            # goes into every file name and every identifier
    start="2026-01-05", days=180,                 # a fixed start, never today's date
    units=[("U01", "North Depot", "North", 40), ("U02", "Harbour Office", "East", 25), ("U03", "Mill Works", "West", 60),
           ("U04", "Southgate Hub", "South", 30)],            # id, name, group, people
    first_names=["Avery", "Blake", "Casey", "Devon", "Ellis", "Finley", "Harper", "Jules", "Morgan", "Quinn"],
    last_names=["Stone", "Rivers", "Field", "Marsh", "Brook", "Wood", "Dale", "Frost", "Reed", "Thorn"],
    events_per_person_per_day=0.05, weekend_factor=0.4,
    categories={"Hardware": .4, "Software": .35, "Access": .25},
    days_to_finish=dict(median=4, spread=.8),     # log-normal
    failed_share=dict(default=.10, East=.20),     # PLANTED: one group fails twice as often
    step=dict(day=120, group="North", factor=.6), # PLANTED: 40% fewer events in one group from this day on
    mess=dict(duplicates=8, impossible_dates=6, placeholders=10),   # PLANTED: data-quality faults, set to 0 for a clean set
)

# ---------- real public reference data (EDIT; empty means none is used) ----------
# Only open data whose licence allows this use, named here and in the README. Use it for the shape of the world
# (areas, calendars, code lists), never to drive what the invented records do, and never records about people.
# One entry per file: dict(file="reference/areas.csv", what="area names", source="<publisher>", licence="<licence>",
#                          retrieved="2026-01-05")
REFERENCE = []


def stream(name):
    """A separate random stream per part, so changing one part does not reshuffle the others."""
    return random.Random(f"{SEED}:{name}")


def make_people(S):
    R, rows = stream("people"), []
    for uid, _, _, n in S["units"]:
        for _ in range(n):
            first, last = R.choice(S["first_names"]), R.choice(S["last_names"])
            k = len(rows) + 1                     # invented contact details in ranges reserved for examples
            rows.append(dict(person_id=f"{S['label']}-P{k:04d}", name=f"{first} {last}",
                             email=f"{first}.{last}.{k}@example.com".lower(), phone=f"555-01{R.randrange(100):02d}", unit_id=uid))
    return rows


def make_events(S, people):
    R, rows, start = stream("events"), [], date.fromisoformat(S["start"])
    group = {u[0]: u[2] for u in S["units"]}
    last, mu = start + timedelta(days=S["days"] - 1), S["days_to_finish"]
    for d in range(S["days"]):
        day = start + timedelta(days=d)
        for p in people:
            g = group[p["unit_id"]]
            rate = S["events_per_person_per_day"] * (S["weekend_factor"] if day.weekday() >= 5 else 1)
            if d >= S["step"]["day"] and g == S["step"]["group"]: rate *= S["step"]["factor"]
            if R.random() >= rate: continue
            done = day + timedelta(days=int(R.lognormvariate(0, mu["spread"]) * mu["median"]))
            failed = R.random() < S["failed_share"].get(g, S["failed_share"]["default"])
            rows.append(dict(event_id=f"{S['label']}-E{len(rows) + 1:06d}", person_id=p["person_id"], unit_id=p["unit_id"], group=g,
                             opened=day.isoformat(), finished="" if done > last else done.isoformat(),
                             category=R.choices(list(S["categories"]), weights=list(S["categories"].values()))[0],
                             outcome="open" if done > last else "failed" if failed else "resolved"))
    return rows


def add_mess(S, events):
    """Plant known faults in a copy and say exactly which rows carry them."""
    R, rows, planted = stream("mess"), [dict(r) for r in events], {}
    pick = R.sample(range(len(rows)), S["mess"]["impossible_dates"] + S["mess"]["placeholders"])
    bad, blank = pick[:S["mess"]["impossible_dates"]], pick[S["mess"]["impossible_dates"]:]
    for i in bad: rows[i]["opened"] = R.choice(["2026-13-45", "31/02/2026", "soon"])
    for i in blank: rows[i]["category"] = R.choice(["N/A", "unknown", "-"])
    copies = [dict(rows[i]) for i in R.sample(range(len(rows)), S["mess"]["duplicates"])]
    planted.update(impossible_dates=sorted(rows[i]["event_id"] for i in bad), placeholders=sorted(rows[i]["event_id"] for i in blank),
                   duplicated=sorted(r["event_id"] for r in copies))
    rows += copies; R.shuffle(rows)
    return rows, planted


def aggregates(S, events):
    """Counts only: nothing here is a record."""
    start, by_week, by_group = date.fromisoformat(S["start"]), {}, {}
    for r in events:
        w = (date.fromisoformat(r["opened"]) - start).days // 7 + 1
        by_week[(w, r["group"])] = by_week.get((w, r["group"]), 0) + 1
        g = by_group.setdefault(r["group"], dict(group=r["group"], events=0, resolved=0, failed=0, open=0))
        g["events"] += 1; g[r["outcome"]] += 1
    return ([dict(week=w, group=g, events=n) for (w, g), n in sorted(by_week.items())], [by_group[g] for g in sorted(by_group)])


def write(out, name, rows):
    path = out / name
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    return path


def main():
    ap = argparse.ArgumentParser(description="Write an invented dataset with known answers.")
    ap.add_argument("--out", required=True); ap.add_argument("--aggregates-only", action="store_true")
    ap.add_argument("--seed", type=int, help="another dataset from the same settings: method-check gives each run its own")
    a = ap.parse_args()
    global SEED
    if a.seed is not None: SEED = a.seed
    S, out = SETTINGS, pathlib.Path(a.out)
    for ref in REFERENCE:
        if not all(ref.get(k) for k in ("file", "what", "source", "licence", "retrieved")):
            raise SystemExit(f"REFERENCE entry needs file, what, source, licence and retrieved: {ref}")
    out.mkdir(parents=True, exist_ok=True)
    people = make_people(S); clean = make_events(S, people); messy, planted = add_mess(S, clean)
    weekly, outcomes = aggregates(S, clean)
    L, files, per = S["label"], [], {}
    for r in clean:                               # what the planted step came out as, per group: events a day before and after it
        d = (date.fromisoformat(r["opened"]) - date.fromisoformat(S["start"])).days
        per.setdefault(r["group"], [0, 0])[d >= S["step"]["day"]] += 1
    rates = {g: [round(b / S["step"]["day"], 3), round(a / (S["days"] - S["step"]["day"]), 3)] for g, (b, a) in sorted(per.items())}
    if not a.aggregates_only:
        files += [write(out, f"{L}_people.csv", people), write(out, f"{L}_events.csv", messy),
                  write(out, f"{L}_units.csv", [dict(unit_id=u[0], unit_name=u[1], group=u[2], people=u[3]) for u in S["units"]])]
    files += [write(out, f"{L}_events_by_week_and_group.csv", weekly), write(out, f"{L}_outcomes_by_group.csv", outcomes)]
    failed = {g["group"]: round(g["failed"] / max(1, g["failed"] + g["resolved"]), 4) for g in outcomes}
    truth = dict(synthetic=True, seed=SEED, python=platform.python_version(), settings=S, reference=REFERENCE,
                 rows=dict(people=len(people), events_before_mess=len(clean), events_written=len(messy)),
                 planted=dict(step=S["step"], failed_share=S["failed_share"],          # as set ...
                              faults={k: len(v) for k, v in planted.items()}, fault_rows=planted),
                 observed=dict(events_a_day_before_and_after_step=rates, failed_share_of_finished=failed))   # ... and as it came out
    if a.aggregates_only: truth["planted"].pop("fault_rows"); truth["rows"].pop("events_written")
    (out / "truth.json").write_text(json.dumps(truth, indent=1) + "\n", encoding="utf-8")
    real = "; ".join(f"{r['what']} from {r['source']} ({r['licence']}, retrieved {r['retrieved']})" for r in REFERENCE) or "none"
    (out / "README.md").write_text(
        f"# SYNTHETIC DATA\n\nEvery record in this folder is invented by `make_synthetic.py` (seed {SEED}). "
        "No person, unit or event here is real, and nothing was copied from or fitted to real records.\n\n"
        f"Real public reference data used: {real}.\n\n"
        "`truth.json` holds the settings and the planted answers. "
        "Keep the word \"synthetic\" on every table, chart and page made from these files.\n", encoding="utf-8")
    for p in files + [out / "truth.json", out / "README.md"]: print(f"{hashlib.sha256(p.read_bytes()).hexdigest()[:16]}  {p.name}")
    print(f"synthetic: {len(people)} people, {len(clean)} events ({len(messy)} rows written with planted faults), seed {SEED}"
          + (", aggregates only" if a.aggregates_only else ""))


if __name__ == "__main__":
    main()
