"""Checks the register of bid results and its reasons, and writes win rates by kind of work.

    python3 -I win_rates.py --in bids [--out bids] [--since YYYY-MM-DD] [--check]

--in      the folder holding outcomes.csv, reasons.csv and one folder per bid (paths relative to the project).
--out     where win-rates.csv is written; it is written only when the check finds 0 blockers.
--since   count only bids whose result_on is on or after this date. It changes the rates: agree it with the person.
Below 5 decided bids in a kind, win_rate is left empty; the counts and the interval stay.
--check   report only; write nothing (the default when --out is not given).

Exit 0 done, 1 blockers found, 2 could not run. The last lines are counts only. Reads no letter's contents:
copying scores from the letter is a person's or Claude's reading, checked against the register here.
"""
import argparse, csv, math, pathlib, re, sys

OUT_COLS = ["bid", "title", "kind", "submitted_on", "result", "result_on", "our_score", "max_score", "winner_score",
            "our_rank", "bidders", "feedback", "notes"]
REASON_COLS = ["bid", "reason", "effect", "status", "evidence", "source"]
RESULTS = {"won", "lost", "withdrawn", "cancelled", "pending"}
STATUSES, EFFECTS = {"evidenced", "asserted", "contradicted"}, {"for", "against"}
SMALL = 5
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
findings = []


def find(sev, where, issue):
    findings.append((sev, where, issue))


def read(path, cols):
    if not path.is_file():
        return None
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        missing = [c for c in cols if c not in (r.fieldnames or [])]
        if missing:
            find("blocker", path.name, "missing columns: " + ", ".join(missing))
            return []
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in r]


def num(v):
    try:
        return float(v.replace(",", "")) if v else None
    except ValueError:
        return "bad"


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def check_outcomes(rows, base):
    seen = set()
    for row in rows:
        b = row["bid"] or "(no id)"
        if b in seen:
            find("blocker", b, "bid appears twice: one row per bid, or per lot as <bid>#<lot>")
        seen.add(b)
        if row["result"] not in RESULTS:
            find("blocker", b, f"result '{row['result']}' is not one of {', '.join(sorted(RESULTS))}")
        if not row["kind"]:
            find("major", b, "no kind of work: it is left out of the rates by kind")
        for c in ("submitted_on", "result_on"):
            if row[c] and not DATE.match(row[c]):
                find("major", b, f"{c} '{row[c]}' is not YYYY-MM-DD")
        if row["result"] in {"won", "lost"} and not row["result_on"]:
            find("major", b, "decided with no result_on date")
        ours, top, win = (num(row[c]) for c in ("our_score", "max_score", "winner_score"))
        for c, v in (("our_score", ours), ("max_score", top), ("winner_score", win), ("our_rank", num(row["our_rank"])),
                     ("bidders", num(row["bidders"]))):
            if v == "bad":
                find("blocker", b, f"{c} '{row[c]}' is not a number")
        if "bad" in (ours, top, win):
            continue
        if top is not None:
            for c, v in (("our_score", ours), ("winner_score", win)):
                if v is not None and v > top:
                    find("blocker", b, f"{c} {row[c]} is above max_score {row['max_score']}: check the letter")
        elif ours is not None:
            find("major", b, "our_score with no max_score: a score means nothing without its scale")
        if (ours is not None or win is not None or row["our_rank"]) and not row["feedback"]:
            find("major", b, "scores or rank with no feedback file: where did they come from?")
        if row["feedback"] and not (base / row["bid"].split("#")[0] / row["feedback"]).is_file():
            find("blocker", b, f"feedback file {row['feedback']} is not in bids/{row['bid'].split('#')[0]}/")
        if row["result"] == "won" and ours is not None and win is not None and ours != win:
            find("major", b, f"won, but our_score {row['our_score']} is not the winner_score {row['winner_score']}")
        if row["result"] == "lost" and ours is not None and win is not None and ours >= win:
            find("major", b, f"lost, but our_score {row['our_score']} is not below winner_score {row['winner_score']}")
        if row["result"] == "lost" and row["our_rank"] == "1":
            find("major", b, "lost, but our_rank is 1")


def check_reasons(reasons, bids, base):
    per = {}
    for i, r in enumerate(reasons, start=2):
        w = f"reasons.csv:{i}"
        if r["bid"] not in bids:
            find("blocker", w, f"bid '{r['bid']}' is not in outcomes.csv")
        if r["status"] not in STATUSES:
            find("blocker", w, f"status '{r['status']}' is not one of {', '.join(sorted(STATUSES))}")
        if r["effect"] not in EFFECTS:
            find("major", w, f"effect '{r['effect']}' is not 'for' or 'against'")
        if r["status"] in {"evidenced", "contradicted"} and not (r["evidence"] and r["source"]):
            find("blocker", w, f"{r['status']} with no evidence or no source: it is asserted")
        for src in (s.split("#")[0].strip() for s in r["source"].split(";")):
            if r["status"] != "asserted" and "/" in src and not (base / r["bid"].split("#")[0] / src).is_file():
                find("major", w, f"source {src} is not in bids/{r['bid'].split('#')[0]}/")
        per.setdefault(r["bid"], []).append(r["status"])
    for b, st in sorted(per.items()):
        if st.count("asserted") * 2 > len(st):
            find("major", b, f"{st.count('asserted')} of {len(st)} reasons are asserted: the review is mostly opinion")


def rates(rows):
    groups = {}
    for row in rows:
        if row["result"] not in RESULTS:
            continue
        for k in (row["kind"] or "(no kind)", "all"):
            groups.setdefault(k, []).append(row["result"])
    out = []
    for k in sorted(groups, key=lambda x: (x == "all", x)):
        res = groups[k]
        won, lost = res.count("won"), res.count("lost")
        n, other = won + lost, len(res) - won - lost
        rec = {"kind": k, "decided": n, "won": won, "lost": lost, "win_rate": "", "low_95": "", "high_95": "",
               "other": other, "note": ""}
        if n:
            lo, hi = wilson(won, n)
            rec.update(low_95=f"{lo:.2f}", high_95=f"{hi:.2f}")
            if n >= SMALL:
                rec["win_rate"] = f"{won / n:.2f}"
        if n == 0:
            rec["note"] = "no decided bids"
        elif n < SMALL:
            rec["note"] = f"fewer than {SMALL} decided bids: win_rate left empty; quote '{won} of {n}'"
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out")
    ap.add_argument("--since")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    base = pathlib.Path(a.inp)
    if a.since and not DATE.match(a.since):
        print("--since must be YYYY-MM-DD"); return 2
    if a.out and any(p == "received" for p in pathlib.Path(a.out).parts):
        print("STOP received: will not write inside a bid's received/ folder"); return 1
    rows = read(base / "outcomes.csv", OUT_COLS)
    if rows is None:
        print(f"no outcomes.csv in {base}"); return 2
    check_outcomes(rows, base)
    reasons = read(base / "reasons.csv", REASON_COLS)
    if reasons is None:
        find("minor", "reasons.csv", "no reasons.csv yet")
    else:
        check_reasons(reasons, {r["bid"] for r in rows}, base)
    if a.since:
        rows = [r for r in rows if r["result"] == "pending" or (r["result_on"] and r["result_on"] >= a.since)]
    table = rates(rows)
    order = {"blocker": 0, "major": 1, "minor": 2}
    for sev, where, issue in sorted(findings, key=lambda f: (order[f[0]], f[1])):
        print(f"{sev}\t{where}\t{issue}")
    blockers = sum(f[0] == "blocker" for f in findings)
    written = False
    if a.out and not a.check and not blockers:
        out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
        with open(out / "win-rates.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(table[0]) if table else ["kind"], lineterminator="\n")
            w.writeheader(); w.writerows(table)
        written = True
    for rec in table:
        print(f"rate\t{rec['kind']}\t{rec['won']} of {rec['decided']} won, {rec['other']} other" +
              (f"\t{rec['note']}" if rec["note"] else ""))
    print(f"bids: {len(rows)}, reasons: {len(reasons or [])}")
    print(f"blockers: {blockers}, major: {sum(f[0] == 'major' for f in findings)}, "
          f"minor: {sum(f[0] == 'minor' for f in findings)}, win-rates.csv written: {'yes' if written else 'no'}")
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
