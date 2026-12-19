"""Builds the invented, deliberately messy fixture every skill is tested on. Nothing here comes from real data.

Run: python3 -I tests/make_fixture.py   (writes tests/fixtures/; same output every time)

Tables, for a made-up service desk across made-up sites:
  requests.csv   record-level, messy: mixed dates, placeholders, category variants, units in numbers, duplicates,
                 personal columns (invented names, example.com emails, drama-range phone numbers)
  sites.csv      reference table with a few bad coordinates and a name the requests misspell
  events.csv     about 8,000 clean-ish dated events over 400 days: occurred, logged (later), area, group, outcome
  regions.geojson four invented rectangular regions, for point-in-area tests
  desk.xlsx      the first two tables as a two-sheet workbook with a junk title row (needs openpyxl; skipped without)
  truth.json     what was planted, so a test can check a skill found it
"""
import csv, json, pathlib, random
from datetime import date, timedelta

OUT = pathlib.Path(__file__).parent / "fixtures"
R = random.Random(20261219)
FIRST = ["Avery", "Blake", "Casey", "Devon", "Ellis", "Finley", "Harper", "Indra", "Jules", "Kit", "Lane", "Morgan", "Noor", "Oakley", "Perry", "Quinn"]
LAST = ["Stone", "Rivers", "Field", "Marsh", "Hill", "Brook", "Wood", "Lake", "Dale", "Frost", "Reed", "Thorn"]
SITES = [("S01", "North Depot", "North", 54.10, -1.50, 120), ("S02", "Harbour Office", "East", 53.80, -0.40, 45),
         ("S03", "Mill Lane Works", "West", 53.75, -2.60, 210), ("S04", "Southgate Hub", "South", 52.90, -1.45, 80),
         ("S05", "Central Stores", "North", 54.05, -1.62, 15), ("S06", "Riverside Lab", "East", 53.92, -0.55, 60)]
CATS = {"Hardware": ["Hardware", "hardware ", " HW", "Hardwear"], "Software": ["Software", "software", "SW"],
        "Access": ["Access", "access", "Acess"], "Network": ["Network", "network ", "Net work"]}
MISSING = ["", "N/A", "n/a", "unknown", "-", "NULL"]


def fmt_date(d: date) -> str:
    k = R.random()
    if k < .55: return d.isoformat()
    if k < .75: return d.strftime("%d/%m/%Y")
    if k < .85: return d.strftime("%-d %b %Y")
    if k < .92: return d.strftime("%m-%d-%Y")
    return str((d - date(1899, 12, 30)).days)          # a spreadsheet serial


def requests():
    rows, truth = [], dict(exact_duplicates=0, conflicting_ids=0, closed_before_opened=0, impossible_dates=0, placeholders=0)
    start = date(2026, 1, 5)
    for i in range(1, 401):
        opened = start + timedelta(days=R.randrange(0, 300))
        still_open = R.random() < .18
        closed = None if still_open else opened + timedelta(days=max(0, int(R.lognormvariate(1.2, .9))))
        cat = R.choice(list(CATS)); site = R.choice(SITES)
        name = f"{R.choice(FIRST)} {R.choice(LAST)}"
        cost = round(R.uniform(5, 400), 2)
        row = dict(request_id=f"RQ-{i:04d}", opened=fmt_date(opened), closed="" if closed is None else fmt_date(closed),
                   category=R.choice(CATS[cat]), priority=R.choice(["1", "2", "3", "4", "P1", "high", "2", "3"]),
                   site=site[1], requester_name=name, requester_email=name.lower().replace(" ", ".") + "@example.com",
                   phone=f"01632 96{R.randrange(0, 10000):04d}", cost=R.choice([f"{cost}", f"£{cost}", f"{cost} GBP", str(cost).replace(".", ",")]),
                   satisfaction=str(R.choice([1, 2, 3, 4, 5, 5, 4])), notes=R.choice(["", "Called twice.", "Resolved on site.", f"Ring {name} on 01632 960123 before visiting."]))
        k = R.random()
        if k < .03: row["closed"] = fmt_date(opened - timedelta(days=R.randrange(1, 9))); truth["closed_before_opened"] += 1
        elif k < .05: row["opened"] = R.choice(["2026-13-45", "31/02/2026", "soon"]); truth["impossible_dates"] += 1
        if R.random() < .06: row[R.choice(["category", "priority", "satisfaction", "cost"])] = R.choice(MISSING[1:]); truth["placeholders"] += 1
        if R.random() < .02: row["satisfaction"] = R.choice(["0", "99"])
        if R.random() < .04: row["site"] = row["site"].replace("Depot", "Depo").replace("Office", "Ofice").upper()
        rows.append(row)
    for r in R.sample(rows, 10): rows.append(dict(r)); truth["exact_duplicates"] += 1
    for r in R.sample(rows[:400], 6):
        c = dict(r); c["cost"] = "999"; c["notes"] = "Re-keyed."; rows.append(c); truth["conflicting_ids"] += 1
    R.shuffle(rows)
    return rows, truth


def events():
    rows, start = [], date(2025, 11, 1)
    step = start + timedelta(days=250)                  # a planted change: fewer events in group B, area East, after this day
    for d in range(400):
        day = start + timedelta(days=d)
        base = 6 + d * .01 + (2.5 if day.weekday() < 5 else -2.0)
        for area in ["North", "East", "South", "West"]:
            for group in ["A", "B"]:
                lam = max(.3, base / 4 * (1.3 if group == "A" else .9) * (.6 if (day >= step and area == "East" and group == "B") else 1))
                for _ in range(sum(R.random() < lam / 12 for _ in range(12))):
                    lag = min(30, int(R.expovariate(1 / 2.5)))
                    took = int(R.lognormvariate(1.6, .7))
                    done = day + timedelta(days=took)
                    last = start + timedelta(days=399)
                    outcome = "pending" if done > last else ("failed" if R.random() < (.12 if group == "A" else .2) else "resolved")
                    if day + timedelta(days=lag) > last: continue        # not yet logged: recent days look low
                    rows.append(dict(event_id=f"E{len(rows)+1:05d}", occurred=day.isoformat(), logged=(day + timedelta(days=lag)).isoformat(), area=area, group=group,
                                     finished="" if outcome == "pending" else done.isoformat(), outcome=outcome, value=round(R.gammavariate(2, 30), 2)))
    return rows, dict(change_day=step.isoformat(), change="East, group B, about 40% fewer events", mean_lag_days=2.5, failure_share=dict(A=.12, B=.2))


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    req, t1 = requests(); ev, t2 = events()
    sites = [dict(site_id=s[0], site_name=s[1], region=s[2], lat=s[3], lon=s[4], headcount=s[5]) for s in SITES]
    sites[2]["lat"], sites[2]["lon"] = sites[2]["lon"], sites[2]["lat"]      # swapped
    sites[4]["lat"] = 154.05                                                   # out of range
    write("requests.csv", req); write("sites.csv", sites); write("events.csv", ev)
    box = lambda n, w, s, e, nn: dict(type="Feature", properties=dict(region=n), geometry=dict(type="Polygon", coordinates=[[[w, s], [e, s], [e, nn], [w, nn], [w, s]]]))
    json.dump(dict(type="FeatureCollection", features=[box("North", -2, 53.95, -1, 54.5), box("East", -1, 53.5, 0, 54.5), box("West", -3, 53.5, -2, 54.5), box("South", -2, 52.5, -1, 53.95)]),
              open(OUT / "regions.geojson", "w"), indent=1)
    json.dump(dict(requests=t1, events=t2, sites=dict(swapped="S03", out_of_range="S05")), open(OUT / "truth.json", "w"), indent=1)
    try:
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Requests"; ws.append(["Service desk extract (made up)"]); ws.append(list(req[0]))
        for r in req[:150]: ws.append(list(r.values()))
        s2 = wb.create_sheet("Sites"); s2.append(list(sites[0]))
        for s in sites: s2.append(list(s.values()))
        wb.save(OUT / "desk.xlsx")
    except ImportError:
        print("openpyxl missing: desk.xlsx skipped")
    print(f"requests {len(req)} rows, events {len(ev)} rows, sites {len(sites)} rows -> {OUT}")


if __name__ == "__main__":
    main()
