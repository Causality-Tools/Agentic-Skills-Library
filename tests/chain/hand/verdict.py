"""The verdict of a chain test: stages run, exit codes, the log contract, and what was found against what was planted.

  python verdict.py prep     <project> --work <work folder> --truth <truth.json> --seconds <n>
  python verdict.py analysis <project> --work <work folder> --truth <truth.json> --seconds <n> --group <column> [--joined]

Everything found is read from the project's files (logs, stage tables, outputs), never from what a script printed.
Each chain is judged only on the planted answers it can see: the preparation chain on the faults in the requests and
sites tables, the analysis chain on the events table. Exit 0 only if every line holds; the verdict is also written to
<work folder>/verdict.txt.
"""
import argparse, csv, json, pathlib, re, sys

SHARE_TOLERANCE = 0.02      # "near": a failure share within 2 percentage points of the planted one
# A known seam fault is let through and shown in every verdict until it is mended in skills/: {"where": <column>,
# "check": <the scan's check>, "file_ends": <file name>}. None now. The one there was (leak_scan.py counted the bare
# NAME of a dropped column as a hit) is mended: such a header is a note of the scan, shown below and not a hit.
KNOWN = None
NOTE = "same_name_as_dropped"   # a line of leak-scan.csv that is a note: a header shares a dropped column's name, no value

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["prep", "analysis"]); ap.add_argument("project")
ap.add_argument("--work", required=True); ap.add_argument("--truth", required=True); ap.add_argument("--seconds", type=int, default=0)
ap.add_argument("--group", default="group"); ap.add_argument("--joined", action="store_true")
a = ap.parse_args()
P, W = pathlib.Path(a.project), pathlib.Path(a.work)
truth = json.loads(pathlib.Path(a.truth).read_text(encoding="utf-8"))
out, failed, let_through = [], 0, 0


def table(rel):
    f = P / rel
    if not f.is_file(): return None
    with open(f, encoding="utf-8", newline="") as h: return list(csv.DictReader(h))


def check(what, found, planted, ok=None):
    """One line of the verdict. `found` of None means the file that should hold it is not there."""
    global failed
    good = found is not None and (found == planted if ok is None else ok)
    failed += not good
    out.append(f"  {'ok  ' if good else 'FAIL'}  {what}: found {'nothing (file missing)' if found is None else found}, expected {planted}")


def count(rows, test):
    return None if rows is None else sum(1 for r in rows if test(r))


# ---- what ran ----
exits = [l.split("\t") for l in (W / "exits.tsv").read_text(encoding="utf-8").splitlines() if l]
stages = list(dict.fromkeys(e[0] for e in exits))
wrong = [e for e in exits if e[3] not in e[2].split()]
faults = [l for l in (W / "faults.txt").read_text(encoding="utf-8").splitlines() if l]
name = {"prep": "preparation chain", "analysis": "analysis chain" + (", on the preparation chain's output" if a.joined else ", on plain intake output")}[a.mode]
out.append(f"VERDICT: {name}")
out.append(f"  stages run {len(stages)}, commands {len(exits)}, of which refusals and blockers wanted by design {sum('0' not in e[2].split() for e in exits)}")
check("unexpected exit codes", len(wrong), 0)
out += [f"        {e[0]}, {e[1]}: exit {e[3]}, wanted {e[2]}: {e[4]}" for e in wrong]
check("log contract and stray-file faults", len(faults), 0)
out += [f"        {f}" for f in faults]

# ---- what was found, against what was planted ----
out.append("  against tests/fixtures/truth.json:")
if a.mode == "prep":
    t, issues, changes = truth["requests"], table("logs/issues.csv"), table("logs/changes.csv")
    removed, review, sites = table("data/work/find-duplicates/_removed/requests.csv"), table("outputs/find-duplicates/review.csv"), table("data/ready/sites.csv")
    check("exact copies removed to the side file", None if removed is None else len(removed), t["exact_duplicates"])
    check("identifiers with conflicting rows (tier 2 groups)", None if review is None else len({r["group"] for r in review if r["tier"] == "2" and r["kind"] == "conflict"}), t["conflicting_ids"])
    dates = None if issues is None else [r for r in issues if r["skill"] == "clean-dates" and r["table"] == "requests"]
    check("requests closed before they were opened", count(dates, lambda r: r["issue"].startswith("out_of_order")), t["closed_before_opened"])
    check("impossible dates left unreadable", count(dates, lambda r: r["issue"].startswith("unreadable")), t["impossible_dates"])
    # every date that could be read either way alone and was read by its column's order, recounted here from the raw cells
    before, after = table("data/work/schema-map/requests.csv"), table("data/work/clean-dates/requests.csv")
    either = lambda v: (m := re.fullmatch(r"(\d{1,2})([-/.])(\d{1,2})\2\d{4}", v.strip())) and m[1] != m[3] and int(m[1]) <= 12 and int(m[3]) <= 12
    rest = None if None in (before, after) else sum(bool(either(b[c]) and a[c + "__clean"]) for b, a in zip(before, after) for c in ("opened_on", "closed_on"))
    check("dates that rest on their column's day-month order, each under rule column_order in logs/changes.csv",
          count(changes, lambda r: r["skill"] == "clean-dates" and r["rule"] == "column_order"), rest)
    check("placeholders made blank", count(changes, lambda r: r["skill"] == "clean-values" and "placeholder" in r["rule"].split("+")), t["placeholders"])
    flag = lambda v: None if sites is None else ",".join(sorted(r["site_id"] for r in sites if r.get("point__flag") == v))
    check("site with swapped coordinates", flag("swapped"), truth["sites"]["swapped"])
    check("site with a coordinate out of range", flag("out_of_range"), truth["sites"]["out_of_range"])
    scan = table("logs/leak-scan.csv")
    check("leak scan: hits, and files not scanned", count(scan, lambda r: r["check"] != NOTE and (r["where"] != "(file)" or r["check"] != "scanned")), 0)
    check("leak scan: files scanned", count(scan, lambda r: r["where"] == "(file)"), "more than 0", ok=bool(scan))
    planted = table("../planted-leak-out/leak-scan.csv")
    code = next((e[3] for e in exits if e[1].startswith("leak scan of a planted leak")), None)
    check("leak scan of a planted leak (a dropped column back with its values)", f"exit {code}, {count(planted, lambda r: r['check'] == 'dropped_column')} place(s)", "exit 1, 1 place(s)")
    said = (W / "leak-scan-of-nothing.out").read_text(encoding="utf-8") if (W / "leak-scan-of-nothing.out").is_file() else ""
    code = next((e[3] for e in exits if e[1].startswith("leak scan of nothing")), None)
    check("leak scan of an empty folder", f"exit {code}, {'says LEAK SCAN FAILED' if 'LEAK SCAN FAILED' in said else 'does not say LEAK SCAN FAILED'}", "exit 2, says LEAK SCAN FAILED")
    val = json.loads((P / "outputs/data-validate/validation.json").read_text(encoding="utf-8")) if (P / "outputs/data-validate/validation.json").is_file() else {}
    check("data-validate's verdict once the person accepted the repeated keys", val.get("verdict"), "ready")
    ready = sorted(f.name for f in (P / "data/ready").glob("*.csv"))
    check("tables in data/ready", ",".join(ready), "events.csv,requests.csv,sites.csv")
else:
    t, g = truth["events"], a.group
    summ = table("outputs/summarise-data/summary.csv")
    for grp, planted in sorted(t["failure_share"].items()):
        row = None if summ is None else next((r for r in summ if r["measure"] == "failed_share" and r["type"] == "proportion" and r["group_by"] == g and r.get(g) == grp), None)
        est = None if row is None else round(float(row["estimate"]), 4)
        check(f"failure share of group {grp}", est, f"{planted} within {SHARE_TOLERANCE}", ok=est is not None and abs(est - planted) <= SHARE_TOLERANCE)
    eff = table("outputs/estimate-effect/effect.csv")
    did = None if eff is None else next((r for r in eff if r["design"] == "diff_in_diff"), None)
    cut = re.search(r"(\d+)% fewer", t["change"])
    ratio = round(1 - int(cut.group(1)) / 100, 2) if cut else None
    lo, hi = (float(did["lower"]), float(did["upper"])) if did else (None, None)
    check("the effect ratio's 95% interval (difference in differences)", None if did is None else f"{lo:.3f} to {hi:.3f}", f"to contain the planted {ratio}",
          ok=did is not None and ratio is not None and lo <= ratio <= hi)
    plan = json.loads((P / "config/estimate-effect.json").read_text(encoding="utf-8")) if (P / "config/estimate-effect.json").is_file() else {}
    check("the change day in the confirmed plan", plan.get("change_date"), t["change_day"])
    lag = json.loads((P / "outputs/reporting-lag/method.json").read_text(encoding="utf-8")) if (P / "outputs/reporting-lag/method.json").is_file() else {}
    if a.joined:
        scan = table("logs/leak-scan.csv")
        hits = None if scan is None else [r for r in scan if r["where"] != "(file)" and r["check"] != NOTE]
        known = [r for r in hits or [] if KNOWN and r["where"] == KNOWN["where"] and r["check"] == KNOWN["check"] and r["file"].endswith(KNOWN["file_ends"])]
        check("leak scan of data/ready, outputs, logs and the wiki page: files scanned", count(scan, lambda r: r["where"] == "(file)"), "more than 0", ok=bool(scan))
        check("leak scan: files it could not scan", count(scan, lambda r: r["check"] == "not_scanned"), 0)
        check("leak scan: hits" + (", the known seam fault apart" if KNOWN else ""), None if hits is None else len(hits) - len(known), 0)
        let_through = len(known)
        out.append(f"  note  headers that share a dropped column's name and hold none of its values: {count(scan, lambda r: r['check'] == NOTE)}. Shown, not judged.")
        if known: out.append(f"  KNOWN SEAM FAULT, shown and not judged: the scan exits 1 on {len(known)} file(s) named {KNOWN['file_ends']}, whose header "
                             f"`{KNOWN['where']}` is also the name of a column the preparation dropped. No value is involved.")
    out.append(f"  note  mean lag in whole days: found {lag.get('mean_lag_days_settled')}; planted {t['mean_lag_days']} before each lag was cut to whole days, "
               "so a little under is right. Shown, not judged.")

out.append(f"{'PASS' if not failed else 'FAIL'}: {failed} line(s) did not hold; "
           + (f"1 KNOWN SEAM FAULT let through on {let_through} file(s), see above; " if let_through else "") + f"{a.seconds} s")
text = "\n".join(out) + "\n"
(W / "verdict.txt").write_text(text, encoding="utf-8")
sys.stdout.write(text)
sys.exit(1 if failed else 0)
