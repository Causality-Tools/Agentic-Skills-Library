"""Writes outputs/build-dashboard/src/data.json to the dashboard contract. Run from the project folder.

  python outputs/build-dashboard/src/generate.py [--date-col occurred] [--group-col group]

Cells come from the validated records (counts per month, area and group). The page's test figures ('expect') are
taken from summarise-data's summary.csv, which worked them out from the records by its own code.
"""
import argparse, csv, json, math, pathlib
import pandas as pd

Z = 1.959964                                   # 95%
ap = argparse.ArgumentParser(); ap.add_argument("--date-col", default="occurred"); ap.add_argument("--group-col", default="group")
a = ap.parse_args(); G = a.group_col            # the page calls the dimension "group" whatever the column is called


def wilson(k, n):
    if not n:
        return 0.0, 0.0, 0.0
    p, d = k / n, 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


src = pathlib.Path("outputs/build-dashboard/src"); src.mkdir(parents=True, exist_ok=True)
df = pd.read_csv("data/ready/events.csv", usecols=[a.date_col, "area", G, "outcome"], dtype=str, keep_default_na=False).rename(columns={a.date_col: "occurred", G: "group"})
df["month"] = df["occurred"].str[:7]
df["finished"] = df["outcome"].isin(["failed", "resolved"]).astype(int); df["failed"] = (df["outcome"] == "failed").astype(int)
lag = json.loads(pathlib.Path("outputs/reporting-lag/method.json").read_text(encoding="utf-8"))
dims = {"month": {"label": "Month", "values": sorted(df["month"].unique())},
        "area": {"label": "Area", "values": sorted(df["area"].unique())},
        "group": {"label": "Group", "values": sorted(df["group"].unique())}}
dims["month"]["incomplete"] = [m for m in dims["month"]["values"] if m >= lag["last_date_95_complete"][:7]]
cells = df.groupby(["month", "area", "group"]).agg(events=("outcome", "size"), finished=("finished", "sum"), failed=("failed", "sum")).reset_index()
rows = [[dims["month"]["values"].index(r.month), dims["area"]["values"].index(r.area), dims["group"]["values"].index(r.group),
         int(r.events), int(r.finished), int(r.failed)] for r in cells.itertuples()]

summary = pd.read_csv("outputs/summarise-data/summary.csv", dtype=str, keep_default_na=False)
expect = []
for where in ({}, {"group": "B"}, {"area": "East"}, {"area": "East", "group": "B"}):
    by = "+".join(G if d == "group" else d for d in where) or "(all)"
    for measure, kind in (("failed_share", "proportion"), ("events", "count")):
        s = summary[(summary["measure"] == measure) & (summary["type"] == kind) & (summary["group_by"] == by)]
        for d in ("area", "group"): s = s[s[G if d == "group" else d] == where.get(d, "")]
        r = s.iloc[0]
        if kind == "count": expect.append({"measure": measure, "where": where, "e": int(r["numerator"]), "n": int(r["numerator"])})
        else: expect.append({"measure": measure, "where": where, "e": float(r["estimate"]), "lo": float(r["lower"]), "hi": float(r["upper"]), "n": int(r["denominator"])})

rule = json.loads(pathlib.Path("config/quantify-uncertainty.json").read_text(encoding="utf-8"))
audit = dict(csv.reader(open("outputs/durations/duration_audit.csv", encoding="utf-8")))
areas = json.loads(pathlib.Path("outputs/spatial-summary/method.json").read_text(encoding="utf-8"))
mc = pd.read_csv("outputs/method-check/method_check.csv").set_index("slice").loc["diff_in_diff"]
pub = list(csv.reader(open("outputs/disclosure-check/events_by_area_group.published.csv", encoding="utf-8")))
disc = json.loads(pathlib.Path("outputs/disclosure-check/events_by_area_group.disclosure.json").read_text(encoding="utf-8"))
data = {
    "meta": {"title": "Events, failures and the change in area East", "subtitle": "Synthetic test data", "data_to": lag["as_of"], "synthetic": True,
             "interval_level": 95,
             "uses": ["Whether the failed share differs enough between groups to look into", "Where events concentrate"],
             "method": ["Failed share = events that ended failed / events that ended failed or resolved. Pending events are in neither count.",
                        "Intervals are Wilson score intervals at 95%, recomputed for every selection from the counts."],
             "limits": [f"Days after {lag['last_date_95_complete']} are under 95% complete: records are still arriving.",
                        "Counts are recorded events. An event never recorded is not here."],
             "sources": ["data/ready/events.csv", "outputs/summarise-data/summary.csv", "outputs/disclosure-check/events_by_area_group.published.csv"],
             "coverage": f"The effect method was tested on invented data: over {int(mc['n'])} estimates its 95% interval held the known answer "
                         f"{100 * mc['coverage']:.0f}% of the time ({100 * mc['coverage_lo']:.0f}% to {100 * mc['coverage_hi']:.0f}%). "
                         "The Wilson intervals on this page were not tested here."},
    "dims": dims,
    "view": {"time": "month", "series": "group", "rows": "area", "filters": ["area", "group"], "min_cell": 10},
    "measures": [{"id": "failed_share", "label": "Share of finished events that failed", "kind": "share", "k": "failed", "n": "finished"},
                 {"id": "events", "label": "Events recorded", "kind": "count", "n": "events", "why_no_interval": "A full count of what was recorded, not an estimate."}],
    "cells": {"columns": ["month", "area", "group", "events", "finished", "failed"], "rows": rows},
    "expect": expect,
    "confidence": {"high": {"min_n": rule["high"]["min_n"], "max_half_width": rule["high"]["max_half_width"]},
                   "medium": {"min_n": rule["medium"]["min_n"], "max_half_width": rule["medium"]["max_half_width"]}, "width_scale": rule["width_scale"]},
    "quality": [{"check": "Events still pending at the extract", "count": int(audit["open at extract"]), "of": int(audit["TOTAL"]), "note": "In neither count of the failed share."},
                {"check": "Events not assigned to an area", "count": int(areas["rows"]) - int(areas["status"].get("assigned", 0)), "of": int(areas["rows"]), "note": "Every event names its area."},
                {"check": "Latest days under 95% complete", "count": int(lag["days_under_95_complete"]), "of": int(lag["longest_lag_days"]), "note": "Of the days inside the longest lag kept."}],
    "publication": {"title": "Events by area and group", "statement": "Every area recorded more events in group A than in group B.",
                    "note": "One fixed release with no filters.", "columns": pub[0],
                    "rows": [[None if v == disc["rules"]["marker"] else v for v in r] for r in pub[1:]],
                    "rules": [f"A count from 1 to {disc['rules']['min_count'] - 1} is withheld, with as many others as stop it being worked back.",
                              f"Figures withheld in this table: {disc['figures']['small'] + disc['figures']['difference'] + disc['figures']['secondary']}.",
                              f"Counts rounded to the nearest {disc['rules']['round_base']}."]},
}
(src / "data.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
print(f"data.json: {len(rows)} cells, {len(expect)} expected figures")
