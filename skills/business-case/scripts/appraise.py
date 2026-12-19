"""Appraises a business case's options over the agreed years - one-off and yearly costs, cash benefits, net, the
year the money is paid back against doing nothing, and the net present value at the agreed rate - and checks that
every option, cost and benefit is complete and sourced. With --review, compares each benefit's latest measurement
with its target. Run from the project folder.

    python3 appraise.py --in analysis/business-case [--out <folder>] [--people project/people.csv] [--check]
    python3 appraise.py --in analysis/business-case --review [--option OP-3] [--on YYYY-MM-DD] [...]

Files in --in:
  case.json     {"years": 5, "discount_rate": 0.035, "currency": "GBP", "confirmed": true,
                 "confirmed_by": "<name>", "confirmed_on": "YYYY-MM-DD", "words": "<what they said>"}:
                 the years and rate are a named person's choice
  options.csv   id,option,description,source            ids OP-1...; one option is "Do nothing"
  costs.csv     option,item,kind,year,amount,source     kind one-off (in its year) or yearly (every year from it)
  benefits.csv  id,option,benefit,kind,measure,baseline,target,by,owner,amount_per_year,from_year,source
                ids B-1...; kind cash (amount_per_year every year from from_year) or non-cash
  actuals.csv   benefit,on,value,source                  (read by --review)
Year 1 is the first year and is not discounted; year t is divided by (1 + rate) to the power t - 1. Money is
rounded to whole units, half away from zero. Payback is the first year in which the option's cumulative cash,
less doing nothing's, reaches zero or more.
Writes appraisal.csv, cashflow.csv and facts.csv (BC-0 the basis, BC-n for OP-n, BEN-n for B-n); with --review,
benefits-review.csv and review-facts.csv (BR-0 the count by status, BR-n for B-n). Facts are written only when
there are no blockers; --audience (client unless set) is the audience written on each fact.
Findings (BLOCKER unless marked note): no "Do nothing" option; an id out of form or used twice; an option other
than Do nothing with no cost; a cost or benefit naming no known option, with a kind, year or amount that will not
read, or with no source; a benefit with no measure, target, by date or owner (or one not in people.csv); a cash
benefit with no amount or first year; Do nothing with no cost (note); another option with no benefit (note).
With --review: a benefit past its by date with no measurement.
STOP case-unconfirmed    case.json lacks "confirmed": true, confirmed_by or confirmed_on.
STOP stand-in-confirmer  confirmed_by is a test or stand-in name.
STOP received            the output folder is inside a received/ folder.
Exit 0 written, 1 blockers or stopped, 2 could not run. The last line gives counts.
"""
import argparse, csv, datetime, json, pathlib, re, sys
from decimal import Decimal as D, InvalidOperation, ROUND_HALF_UP

STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
NUMBER = re.compile(r"^[£$€]?\s*(-?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:%|[A-Za-z][A-Za-z ]{0,24})?$")


def num(s):
    m = NUMBER.match(str(s or "").strip())
    try: return D(m.group(1).replace(",", "")) if m else None
    except InvalidOperation: return None


def money(x): return x.quantize(D(1), rounding=ROUND_HALF_UP)
def show(x): return format(x.normalize(), "f") if isinstance(x, D) else str(x)
def date(s):
    try: return datetime.date.fromisoformat(str(s or "").strip())
    except ValueError: return None


def rows(path):
    with open(path, newline="", encoding="utf-8") as f: return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def write(path, header, body):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="folder", required=True); ap.add_argument("--out"); ap.add_argument("--people")
    ap.add_argument("--check", action="store_true"); ap.add_argument("--review", action="store_true")
    ap.add_argument("--option"); ap.add_argument("--on")
    ap.add_argument("--audience", default="client", choices=["client", "internal"])
    a = ap.parse_args()
    src = pathlib.Path(a.folder); out = pathlib.Path(a.out) if a.out else src
    try:
        case = json.loads((src / "case.json").read_text(encoding="utf-8"))
        options, costs, benefits = rows(src / "options.csv"), rows(src / "costs.csv"), rows(src / "benefits.csv")
        actuals = rows(src / "actuals.csv") if a.review else []
        people = {r["name"] for r in rows(a.people)} if a.people else None
        years, rate = int(case["years"]), D(str(case["discount_rate"]))
    except (OSError, KeyError, ValueError, InvalidOperation) as e:
        print(f"could not run: {e}"); sys.exit(2)
    on = date(a.on) if a.on else datetime.date.today()
    if on is None: print("could not run: --on is not a date (YYYY-MM-DD)"); sys.exit(2)
    if case.get("confirmed") is not True or not all(str(case.get(k) or "").strip() for k in ("confirmed_by", "confirmed_on")):
        print("STOP case-unconfirmed: case.json's years and discount rate are not confirmed by a named person with the date"); sys.exit(1)
    if STAND_IN.search(str(case["confirmed_by"])):
        print(f"STOP stand-in-confirmer: confirmed_by '{case['confirmed_by']}' is a test or stand-in; a real person must confirm"); sys.exit(1)
    if not a.check and "received" in out.resolve().parts:
        print("STOP received: nothing is written inside a received/ folder"); sys.exit(1)
    cur, found = case.get("currency", ""), []
    def add(sev, where, msg): found.append((sev, where, msg))
    names, ids = {}, set()
    for o in options:
        if not re.fullmatch(r"OP-\d+", o["id"]) or o["id"] in names: add("BLOCKER", o["id"] or "(blank)", "option id is not OP-<n>, or is used twice")
        names[o["id"]] = o["option"]
        if not o["source"]: add("BLOCKER", o["id"], "option has no source")
    nothing = next((i for i, n in names.items() if n.lower() == "do nothing"), None)
    if nothing is None: add("BLOCKER", "options", "no 'Do nothing' option: every case compares with carrying on as now")
    flows = {i: [[D(0), D(0)] for _ in range(years)] for i in names}       # per year: [cost, benefit]
    one_off = {i: D(0) for i in names}
    for n, c in enumerate(costs, 2):
        where, amt, yr = f"costs.csv row {n}", num(c["amount"]), c["year"] or "1"
        if c["option"] not in names: add("BLOCKER", where, f"option '{c['option']}' is not in options.csv"); continue
        if c["kind"] not in ("one-off", "yearly"): add("BLOCKER", where, f"kind '{c['kind']}': one-off or yearly"); continue
        if amt is None: add("BLOCKER", where, f"amount '{c['amount']}' is not a number"); continue
        if not yr.isdigit() or not 1 <= int(yr) <= years: add("BLOCKER", where, f"year '{yr}' is not 1 to {years}"); continue
        if not c["source"]: add("BLOCKER", where, f"{c['item'] or 'cost'} has no source")
        for t in (range(int(yr) - 1, years) if c["kind"] == "yearly" else [int(yr) - 1]): flows[c["option"]][t][0] += amt
        if c["kind"] == "one-off": one_off[c["option"]] += amt
    noncash, facts_ben = {i: [] for i in names}, []
    for b in benefits:
        bid, amt, first = b["id"], num(b["amount_per_year"]), b["from_year"]
        if not re.fullmatch(r"B-\d+", bid) or bid in ids: add("BLOCKER", bid or "(blank)", "benefit id is not B-<n>, or is used twice")
        ids.add(bid)
        if b["option"] not in names: add("BLOCKER", bid, f"option '{b['option']}' is not in options.csv"); continue
        for col in ("measure", "target", "by", "owner", "source"):
            if not b[col]: add("BLOCKER", bid, f"no {col}")
        if b["by"] and date(b["by"]) is None: add("BLOCKER", bid, f"by '{b['by']}' is not a date (YYYY-MM-DD)")
        if b["owner"] and people is not None and b["owner"] not in people: add("BLOCKER", bid, f"owner '{b['owner']}' is not in people.csv")
        if b["kind"] == "cash":
            if amt is None or not first.isdigit() or not 1 <= int(first) <= years:
                add("BLOCKER", bid, f"a cash benefit needs amount_per_year and from_year 1 to {years}"); continue
            for t in range(int(first) - 1, years): flows[b["option"]][t][1] += amt
            money_text = f"{show(amt)} {cur} a year from year {first}"
        elif b["kind"] == "non-cash": noncash[b["option"]].append(b["benefit"]); money_text = "not counted in money"
        else: add("BLOCKER", bid, f"kind '{b['kind']}': cash or non-cash"); continue
        facts_ben.append([f"BEN-{bid[2:]}", "fact", f"{src.as_posix()}/benefits.csv#{bid}", case["confirmed_on"], a.audience,
                          f"{bid} {b['benefit']} ({b['kind']}, {names[b['option']]}): {b['measure']}; baseline {b['baseline']}; "
                          f"target {b['target']} by {b['by']}; owner {b['owner']}; {money_text}"])
    for i in names:
        if i != nothing and not any(c["option"] == i for c in costs): add("BLOCKER", i, f"{names[i]} has no cost")
        if i == nothing and not any(c["option"] == i for c in costs): add("note", i, "Do nothing has no cost: is carrying on as now really free?")
        if i != nothing and not any(b["option"] == i for b in benefits): add("note", i, f"{names[i]} has no benefit")
    factor = [1 / (1 + rate) ** t for t in range(years)]
    base = [f[1] - f[0] for f in flows[nothing]] if nothing else [D(0)] * years
    table, cash, facts = [], [], [["BC-0", "fact", f"{src.as_posix()}/case.json", case["confirmed_on"], a.audience,
                                   f"Appraisal over {years} years at a discount rate of {show(rate * 100)}% ({cur}); {len(names)} options; "
                                   f"year 1 not discounted; agreed by {case['confirmed_by']} on {case['confirmed_on']}"]]
    for i, name in names.items():
        net_t = [f[1] - f[0] for f in flows[i]]
        total, benefit = money(sum(f[0] for f in flows[i])), money(sum(f[1] for f in flows[i]))
        npv = money(sum(n * k for n, k in zip(net_t, factor)))
        vs = money(sum((n - b) * k for n, b, k in zip(net_t, base, factor)))
        run, payback = D(0), f"beyond year {years}"
        for t, (n, b) in enumerate(zip(net_t, base), 1):
            run += n - b
            if run >= 0: payback = f"year {t}"; break
        if i == nothing: payback = "-"
        row = [i, name, show(money(one_off[i])), show(total - money(one_off[i])), show(total), show(benefit), show(benefit - total),
               show(npv), show(vs), payback, "; ".join(noncash[i])]
        table.append(row)
        cash += [[i, t, show(f[0]), show(f[1]), show(f[1] - f[0]), f"{k:.6f}", show(money((f[1] - f[0]) * k))] for t, (f, k) in enumerate(zip(flows[i], factor), 1)]
        facts.append([f"BC-{i[3:]}", "fact", f"{out.as_posix()}/appraisal.csv#{i}", case["confirmed_on"], a.audience,
                      f"{i} {name}: one-off cost {row[2]}; yearly costs {row[3]}; total cost {row[4]} over {years} years; cash benefit {row[5]}; "
                      f"net {row[6]}; net present value {row[7]}; against doing nothing {row[8]}; payback {payback}"
                      + (f"; non-cash: {row[10]}" if row[10] else "")])
        print(f"{i} {name}: total cost {row[4]}, cash benefit {row[5]}, net {row[6]}, NPV {row[7]}, against doing nothing {row[8]}, payback {payback}")
    review, rfacts = [], []
    if a.review:
        latest = {}
        for r in actuals:
            d, v = date(r["on"]), num(r["value"])
            if d and v is not None and d <= on and (r["benefit"] not in latest or d >= latest[r["benefit"]][0]): latest[r["benefit"]] = (d, v, r["source"])
        for b in benefits:
            if a.option and b["option"] != a.option: continue
            target, baseline, by = num(b["target"]), num(b["baseline"]), date(b["by"])
            got = latest.get(b["id"])
            if got is None:
                if by and by < on: add("BLOCKER", b["id"], f"past its by date {by} with no measurement")
                suggest, lv, lon, gap = "Too early" if by and by >= on else "Not met", "", "", ""
            else:
                up = target > baseline if None not in (target, baseline) else None
                reached = up is not None and (got[1] >= target if up else got[1] <= target)
                suggest = "Met" if reached else ("Not met" if by and by < on else "judge: On track or At risk")
                lv, lon, gap = show(got[1]), got[0].isoformat(), show(abs(target - got[1])) if target is not None else ""
            review.append([b["id"], b["option"], b["benefit"], b["measure"], b["baseline"], b["target"], b["by"], lv, lon, gap, suggest, got[2] if got else ""])
            rfacts.append([f"BR-{b['id'][2:]}", "fact", f"{out.as_posix()}/benefits-review.csv#{b['id']}", lon or on.isoformat(), a.audience,
                           f"{b['id']} {b['benefit']}: target {b['target']} by {b['by']}; " + (f"latest {lv} on {lon}; {gap} from the target" if lv else "no measurement yet")
                           + f"; {suggest}"])
            print(f"{b['id']} {b['benefit']}: " + (f"latest {lv} on {lon}, target {b['target']}" if lv else "no measurement") + f": {suggest}")
    if a.review:
        tally = {s: sum(1 for r in review if r[10].startswith(s)) for s in ("Met", "Not met", "Too early", "judge")}
        rfacts.insert(0, ["BR-0", "fact", f"{out.as_posix()}/benefits-review.csv", on.isoformat(), a.audience,
                          f"Benefits reviewed on {on.isoformat()}: {len(review)}; Met {tally['Met']}; Not met {tally['Not met']}; "
                          f"Too early {tally['Too early']}; for the owner to judge {tally['judge']}"])
    for sev, where, msg in sorted(found, key=lambda f: (f[0] != "BLOCKER", f[1])): print(f"{sev} {where}: {msg}")
    blockers = sum(1 for f in found if f[0] == "BLOCKER")
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        if a.review:
            write(out / "benefits-review.csv", ["benefit", "option", "name", "measure", "baseline", "target", "by", "latest", "latest_on", "gap", "suggested", "source"], review)
        else:
            write(out / "appraisal.csv", ["option", "name", "one_off", "yearly", "total_cost", "cash_benefit", "net", "npv", "npv_vs_do_nothing", "payback", "non_cash"], table)
            write(out / "cashflow.csv", ["option", "year", "cost", "benefit", "net", "factor", "discounted_net"], cash)
        fname = "review-facts.csv" if a.review else "facts.csv"
        if blockers: print(f"{fname} not written: {blockers} blockers; any {fname} already there is out of date")
        else: write(out / fname, ["id", "kind", "where", "dated", "audience", "says"], rfacts if a.review else facts + facts_ben)
    print(f"{blockers} blockers, {len(found) - blockers} notes; {len(names)} options, {len(costs)} costs, {len(benefits)} benefits"
          + (f", {len(review)} reviewed" if a.review else "") + ("; nothing written (--check)" if a.check else ""))
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
