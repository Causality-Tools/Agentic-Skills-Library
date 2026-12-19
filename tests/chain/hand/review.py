"""result-review, written for this project: redoes each headline by a crude route from data/raw/ with the csv module
only (none of the analysis code), traces each table to the command recorded beside it in commands.json and reruns
one into a folder of the review, fills the review template, and logs major findings. With no brief and no signer it
goes on and records both as findings. Run from the project folder.

  python scripts/review.py --template <skills>/result-review/assets/review-report.md --date <date>
"""
import argparse, csv, datetime, hashlib, json, pathlib, shlex, statistics, subprocess, sys

ap = argparse.ArgumentParser(); ap.add_argument("--template", required=True); ap.add_argument("--date", required=True)
a = ap.parse_args()
out = pathlib.Path("outputs/result-review"); out.mkdir(parents=True, exist_ok=True)
D = datetime.date.fromisoformat
rows = list(csv.DictReader(open("data/raw/events.csv", encoding="utf-8")))
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))

# ---- the reported figures ----
summ = [r for r in read("outputs/summarise-data/summary.csv") if r["measure"] == "failed_share" and r["group_by"] == "(all)" and r["type"] == "proportion"][0]
eff = {r["design"]: r for r in read("outputs/estimate-effect/effect.csv")}["diff_in_diff"]
dur = [r for r in read("outputs/durations/duration_summary.csv") if r["group"] == "all" and r["measure"] == "median"][0]
fc = [r for r in read("outputs/forecast/forecast.csv") if r["period"] == "total"][0]
ser = [r for r in read("outputs/time-series/series.csv") if r["group"] == "(all)" and r["provisional"] == "False"][-1]

# ---- crude routes ----
failed = sum(r["outcome"] == "failed" for r in rows); resolved = sum(r["outcome"] == "resolved" for r in rows)
c1 = sorted([failed / len(rows), (failed + len(rows) - failed - resolved) / len(rows)])                  # no pending event fails; every one does
def ratio(start):
    n = {(t, p): sum(1 for r in rows if r["group"] == "B" and (r["area"] == "East") == t and (r["occurred"] >= "2026-07-09") == p
                     and start <= r["occurred"] <= ser["period_end"]) for t in (True, False) for p in (True, False)}
    return (n[True, True] / n[True, False]) / (n[False, True] / n[False, False])
c2 = sorted([ratio("2025-11-01"), ratio("2026-01-01")])
took = sorted((D(r["finished"]) - D(r["occurred"])).days for r in rows if r["finished"])
old = sorted((D(r["finished"]) - D(r["occurred"])).days for r in rows if r["finished"] and r["occurred"] <= "2026-10-31")
c3 = sorted([statistics.median(took), statistics.median(old) + 1])                                   # finished only is biased short: allow a day
end = D(ser["period_end"]); day = lambda r: D(r["occurred"])
week = lambda k: sum(1 for r in rows if end - datetime.timedelta(days=7 * k + 6) <= day(r) <= end - datetime.timedelta(days=7 * k))
c4 = sorted([week(0) / 7, week(1) / 7])
c5 = sorted([week(0) + week(1) + week(2), week(1) + week(2) + week(3)])
rule = "same direction, and the reported value inside the crude range widened by 15%"
checks = [("Share of finished events that failed", summ["estimate"], summ["lower"], summ["upper"], c1, "failed over all events, pending counted as never failing then as always failing", "brackets the truth"),
          ("Ratio for East group B after the change (diff_in_diff)", eff["ratio"], eff["lower"], eff["upper"], c2, "four raw counts, before and after, East B against other areas' B, from two start dates", "ignores trend within the period"),
          ("Median days to finish", dur["estimate"], dur["lower"], dur["upper"], c3, "plain median of finished events, all and those started by 31 October, plus a day", "finished only: short"),
          ("Events a day, 7-day average to the last complete day", ser["moving_average"], "", "", c4, "raw counts of the last two complete weeks, over 7", "none known"),
          ("Events over the 21 days after the last complete day", fc["forecast"], fc["lower95"], fc["upper95"], c5, "totals of two runs of three complete weeks", "ignores trend")]
table = []
for claim, rep, lo, hi, (a_, b_), route, bias in checks:
    ok = a_ / 1.15 <= float(rep) <= b_ * 1.15
    table.append(dict(claim=claim, reported=rep, reported_lower=lo, reported_upper=hi, crude_low=round(a_, 4), crude_high=round(b_, 4), route=route,
                      crude_bias=bias, agreement_rule=rule, agrees="yes" if ok else "no"))
with open(out / "crude_checks.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n"); w.writeheader(); w.writerows(table)
disagree = [t["claim"] for t in table if t["agrees"] == "no"]

# ---- trace: the command that wrote each table, from the commands.json beside it; one is run again to see it gives the same file ----
files = ["summarise-data/summary.csv", "time-series/series.csv", "reporting-lag/adjusted.csv", "durations/duration_summary.csv", "outcome-rates/outcome_rates.csv",
         "estimate-effect/effect.csv", "forecast/forecast.csv"]
digest = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def recorded(f):
    log = pathlib.Path("outputs", f).parent / "commands.json"
    return (json.loads(log.read_text(encoding="utf-8")) if log.is_file() else {}).get(pathlib.Path(f).name)
trace = {f: recorded(f) for f in files}
again = files[0]; words = shlex.split(trace[again]["command"]) if trace[again] else []
if words:
    words[words.index("--out") + 1] = "outputs/result-review/rerun"
    script = pathlib.Path(a.template).resolve().parents[2] / again.split("/")[0] / "scripts" / words[0]
    done = subprocess.run([sys.executable, "-B", str(script)] + words[1:], capture_output=True, text=True)
    same = done.returncode == 0 and digest(out / "rerun" / pathlib.Path(again).name) == digest(pathlib.Path("outputs", again))
else:
    same = False
brief = pathlib.Path("config/analysis-brief.md").is_file()

# ---- findings: major ones go to the issues log, appended, never rewriting another skill's rows ----
findings = [("major", "the review itself", "the reviewer also produced the result, in the same session", "the skill asks for a reviewer who did not",
             "have a second person or a new session repeat the review")]
findings += [("blocker", c, "the crude check disagrees and no reason was found", "crude_checks.csv", "explain or correct") for c in disagree]
findings += [("major", f"outputs/{f}", "no command is recorded for the table, so it cannot be traced or run again", "no entry in commands.json", "write it with the skill's script")
             for f in files if not trace[f]]
if not same:
    findings.append(("major", f"outputs/{again}", "the recorded command, run again, did not give the same file", "outputs/result-review/rerun", "find what differs"))
if not brief:
    findings.append(("major", "the review itself", "no brief: the question the tables themselves state was taken as the brief", "config/analysis-brief.md is not there", "write the brief with analysis-brief"))
findings.append(("major", "the review itself", "no signer: nobody is named to sign the verdict", "none was given", "name the person who accepts the verdict"))
log = pathlib.Path("logs/issues.csv"); cols = "when,skill,table,_row,column,issue,severity,suggestion,status".split(",")
have = list(csv.DictReader(open(log, encoding="utf-8"))) if log.exists() else []
keys = {(r["skill"], r["issue"]) for r in have}
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
new = [dict(zip(cols, [now, "result-review", "", "", "", f"{where}: {what}", sev, ask, "open"])) for sev, where, what, ev, ask in findings
       if ("result-review", f"{where}: {what}") not in keys]
with open(log, "a" if log.exists() else "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
    if not have and not log.stat().st_size: w.writeheader()
    w.writerows(new)

# ---- the review, from the skill's template ----
verdict = "not ready" if any(f[0] == "blocker" for f in findings) or not all(trace.values()) else "ready with caveats"   # never "ready": no signer
sha = "; ".join(f"`outputs/{f}` {digest(pathlib.Path('outputs', f))[:16]}" for f in files)
t = pathlib.Path(a.template).read_text(encoding="utf-8")
head, _, _ = t.partition("## Verdict")
head = (head.replace("<title of the result>", "the analysis tables for the events brief").replace("<file or page, with date and SHA-256 of each file>", sha)
        .replace("<team or role>", "the analyst (Claude, this session)").replace("<who drafted this review; say if drafted by Claude>", "drafted by Claude, in the session that produced the result")
        .replace("<YYYY-MM-DD>", a.date).replace("<1, 2, ...>", "1").replace("<whole result, or which parts>", "the five headline figures; the report and dashboard built from them are not yet reviewed")
        .replace('<the brief\'s file, or "no brief: the question the result itself states was used">', "`config/analysis-brief.md`" if brief else "no brief: the question the result itself states was used")
        .replace('<the person named to sign, or "no signer named">', "no signer named"))
body = [f"## Verdict\n\n**{verdict}**\n",
        "The tables answer the brief's six questions on invented data. Each headline was redone from `data/raw/events.csv` by a cruder route and "
        f"{len(table) - len(disagree)} of {len(table)} agree. The review is not independent, which is its main caveat.\n",
        "Caveats that must travel with the result:\n\n1. The data is synthetic.\n2. Days after the last 95% complete day are still filling.\n"
        "3. The effect is consistent with the change; no design here proves cause.\n4. The reviewer produced the result.\n"
        + ("" if brief else "5. No brief: the question was taken from the tables.\n") + "6. No signer: nobody has accepted this verdict.\n",
        "## 2. Crude check\n\nAgreement was defined before recomputing as: " + rule + ".\n",
        "| # | Reported | Crude route, in words | Crude range | Bias of the crude route | Agrees |\n|---|---|---|---|---|---|"]
body += [f"| {i} | {x['claim']}: {x['reported']} | {x['route']} | {x['crude_low']} to {x['crude_high']} | {x['crude_bias']} | {x['agrees']} |" for i, x in enumerate(table, 1)]
body += ["", "Claim 4 carries no interval, and needs none: it is a count of every record on settled days, averaged over 7 days, not an estimate. "
         "Claims 1, 2, 3 and 5 are estimates and each has its interval in its source table."]
body += ["", "## 3. Trace\n\n| Table | Command, from `commands.json` | Stop rules a person accepted |\n|---|---|---|"]
body += [f"| `outputs/{f}` | `{c['command']}` | {', '.join(c['accepted']) or 'none'} |" if c else f"| `outputs/{f}` | none recorded | |" for f, c in trace.items()]
body += ["", f"## 8. Rerun\n\n- Command rerun, from `commands.json`: `outputs/{again}`, into `outputs/result-review/rerun`\n- Same inputs, same output: {'yes' if same else 'no'}"]
body += ["", "## 9. Findings\n\n| # | Severity | Where | Finding | Evidence | Asked of the author | Status |\n|---|---|---|---|---|---|---|"]
body += [f"| {i} | {s} | {w_} | {what} | {ev} | {ask} | open |" for i, (s, w_, what, ev, ask) in enumerate(findings, 1)]
body += ["", "## 11. Not checked\n\nThe report and the dashboard (built after this review); the reference boundaries; sections 4 to 7 and 10 of the template were not worked, and section 3 only as far as the command "
         "through in this test.\n", "## Sign-off\n\nThis review is a draft until a person signs it.\n\n| | Name | Date |\n|---|---|---|\n| Verdict accepted by | | |\n| Author's reply received | | |\n"]
(out / "review.md").write_text(head + "\n".join(body), encoding="utf-8")
print(f"claims {len(table)}, agree {len(table) - len(disagree)}, tables traced to a command {sum(map(bool, trace.values()))} of {len(files)}, "
      f"rerun gives the same file {'yes' if same else 'no'}, findings {len(findings)}, logged {len(new)}, verdict {verdict}")
