"""Runs win_rates.py and check_pricing.py on the invented material and on broken copies of it.

    python3 -I tests/fixtures-bids-more/run_checks.py --work <an empty scratch folder>

Each case copies a project into <work>/<case>/, changes one thing, runs a script twice, and expects the same
output both times, a given exit code and given words. The fixture itself is never written to. Prints one line
a case and a count; exit 1 if any case fails. Everything here is synthetic.
"""
import argparse, hashlib, pathlib, shutil, subprocess, sys
import openpyxl

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
RATES, PRICING = SKILLS / "win-loss-review/scripts/win_rates.py", SKILLS / "pricing-notes/scripts/check_pricing.py"
BID = "bids/example-downs-2027"
FILLED, BLANK = f"{BID}/answers/files/pricing-schedule.xlsx", f"{BID}/received/pricing-schedule.xlsx"
REASONS = """bid,reason,effect,status,evidence,source
fictional-parks-2026,Price was the lowest received,for,evidenced,"Price 40.00 of 40",received/feedback-letter.md#2
fictional-parks-2026,No priority 1 times in the support answer,against,evidenced,"Q2 2 of 5",received/feedback-letter.md#3 Q2
fictional-parks-2026,Case study old and not comparable,against,evidenced,"Q3 2 of 5",received/feedback-letter.md#3 Q3
fictional-parks-2026,Lost on price,against,contradicted,"Price 40.00 of 40",supplied/S-04-debrief-notes.md; received/feedback-letter.md#2
fictional-parks-2026,Evaluators preferred the incumbent,against,asserted,,supplied/S-04-debrief-notes.md
"""
COSTS = """line,item,section,scope,quantity,unit,rate,rate_source,cost,form_ref,answer_ref,notes
1,Hosting and licence,Licence,in,1,year,9400,S-01#row 4,9400.00,pricing-schedule.xlsx#Price!D4,,
2,Configuration,Implementation,in,30,day,610,S-01#row 1,18300.00,pricing-schedule.xlsx#Price!D5,Q2,
3,Training,Training,in,4,session,480,S-01#row 2,1920.00,pricing-schedule.xlsx#Price!D6,Q2,
4,Service manager,Service,in,24,day,560,S-01#row 3,13440.00,pricing-schedule.xlsx#Price!D7,Q3,
5,Solution design,Implementation,in,5,day,,,,pricing-schedule.xlsx#Price!D8,,no approved rate
6,Data migration,Out of scope,out,,,,,,,,specification 4.2
7,Exit and handover,Exit,in,3,day,610,S-01#row 1,1830.00,pricing-schedule.xlsx#Price!D10,,
8,Accessibility audit,Standards,unclear,,,,,,,,specification 3.2
"""
ASSUME = """id,assumption,why,effect_on_cost,owner,status,agreed_by,agreed_on
A-01,Service manager 24 days not 46,plan and answer Q3 differ,+22 days x S-01 row 3 = 12320.00,Delivery lead,{status},{by},{on}
"""
results = []


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def digest(folder):
    return hashlib.sha256(b"".join(p.read_bytes() for p in sorted(pathlib.Path(folder).rglob("*")) if p.is_file())).hexdigest()


def sub(path, old, new):
    t = path.read_text(encoding="utf-8"); assert old in t, (path.name, old)
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


def fix_form(path, extra=0):
    wb = openpyxl.load_workbook(path); ws = wb["Price"]
    ws["F5"] = 28500
    for c in ("D9", "E9", "F9"): ws[c] = None
    ws["B9"] = "Other items (describe)"
    ws["D10"], ws["E10"], ws["F10"] = 3, 950, 2850
    ws["F11"] = 18000 + 28500 + 2400 + 21600 + 5500 + 2850 + extra
    wb.save(path)


def case(name, project, script, args, code, words=(), absent=(), change=None, after=None):
    d = WORK / name
    shutil.copytree(HERE / project, d)
    if change: change(d)
    first = run(script, *args, cwd=d); second = run(script, *args, cwd=d)
    out, why = first[1], []
    if first != second: why.append("second run differs")
    if first[0] != code: why.append(f"exit {first[0]}, expected {code}")
    why += [f"missing '{w}'" for w in words if w not in out]
    why += [f"unexpected '{w}'" for w in absent if w in out]
    if after: why += after(d)
    results.append((name, why))
    print(f"{'ok  ' if not why else 'FAIL'} {name}" + (f": {'; '.join(why)}\n{out}" if why else ""))


def good_outcomes(d):
    o = d / "bids/outcomes.csv"
    sub(o, "71.5,100,70.0", "61.5,100,70.0")
    sub(o, "lost,2025-05-20,55,100,,,,,score from a phone call", "lost,2025-05-20,,,,,,,")
    sub(o, "pending,,,,,,,,awaiting result", "lost,2026-11-14,73.0,100,78.5,2,4,received/feedback-letter.md,")
    (d / "bids/reasons.csv").write_text(REASONS, encoding="utf-8")


def rates_file(want, present=True):
    def check(d):
        f = d / "bids/win-rates.csv"
        if not present: return ["win-rates.csv written"] if f.exists() else []
        return [] if f.exists() and want in f.read_text(encoding="utf-8") else [f"win-rates.csv lacks '{want}'"]
    return check


def with_costs(text=COSTS, form_fix=False, extra=0, assume=None, supplier=None):
    def change(d):
        (d / BID / "pricing").mkdir(parents=True, exist_ok=True)
        (d / BID / "pricing/costs.csv").write_text(text, encoding="utf-8")
        if form_fix: fix_form(d / FILLED, extra)
        if assume: (d / BID / "pricing/assumptions.csv").write_text(ASSUME.format(**assume), encoding="utf-8")
        if supplier: sub(d / BID / "supplied/index.csv", "Finance lead", supplier)
    return change


def hide_sheet(d):
    wb = openpyxl.load_workbook(d / BLANK); ws = wb.create_sheet("Old rates"); ws["A1"] = "old"; ws.sheet_state = "hidden"
    wb.save(d / BLANK)


def main():
    global WORK
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True)
    WORK = pathlib.Path(ap.parse_args().work).resolve()
    if WORK.exists() and any(WORK.iterdir()): print("--work must be an empty folder"); return 2
    WORK.mkdir(parents=True, exist_ok=True)
    before = digest(HERE)
    W, P, out = "win-loss", "pricing", ["--in", "bids", "--out", "bids"]
    case("w-as-given", W, RATES, out, 0, ["lost, but our_score 71.5", "scores or rank with no feedback file",
         "win_rate left empty; quote '2 of 2'", "no reasons.csv"], after=rates_file("data-platform,2,2,0,,0.34,1.00"))
    case("w-good", W, RATES, out, 0, ["implementation\t2 of 5 won, 1 other", "all\t6 of 11 won, 2 other"],
         ["blocker\t", "lost, but"], change=good_outcomes, after=rates_file("implementation,5,2,3,0.40,0.12,0.77,1,\n"))
    case("w-check-writes-nothing", W, RATES, ["--in", "bids", "--check"], 0, ["written: no"], change=good_outcomes,
         after=rates_file("", present=False))
    case("w-reason-no-evidence", W, RATES, out, 1, ["evidenced with no evidence or no source"], change=lambda d: (
         good_outcomes(d), sub(d / "bids/reasons.csv", '"Q2 2 of 5",received/feedback-letter.md#3 Q2', ",")),
         after=rates_file("", present=False))
    case("w-two-sources-missing", W, RATES, out, 0, ["source received/no-such-letter.md is not in"], change=lambda d: (
         good_outcomes(d), sub(d / "bids/reasons.csv", "; received/feedback-letter.md#2", "; received/no-such-letter.md")))
    case("w-mostly-asserted", W, RATES, out, 0, ["the review is mostly opinion"], change=lambda d: (good_outcomes(d),
         (d / "bids/reasons.csv").write_text(REASONS.replace(",evidenced,", ",asserted,", 2), encoding="utf-8")))
    case("w-score-above-max", W, RATES, out, 1, ["is above max_score"], change=lambda d: sub(d / "bids/outcomes.csv", "81.0,100,81.0", "810,100,81.0"))
    case("w-duplicate", W, RATES, out, 1, ["appears twice"], change=lambda d: sub(d / "bids/outcomes.csv",
         "trial-district-2025,", "mock-utilities-2026,"))
    case("w-bad-result", W, RATES, out, 1, ["result 'lose' is not one of"], change=lambda d: sub(d / "bids/outcomes.csv", ",lost,2025-11-03", ",lose,2025-11-03"))
    case("w-missing-letter", W, RATES, out, 1, ["feedback file received/feedback-letter.md is not in"],
         change=lambda d: (d / "bids/imaginary-harbour-2026/received/feedback-letter.md").unlink())
    case("w-since", W, RATES, ["--in", "bids", "--check", "--since", "2026-01-01"], 0, ["all\t2 of 5 won, 2 other"], change=good_outcomes)
    case("w-stop-received", W, RATES, ["--in", "bids", "--out", "bids/fictional-parks-2026/received"], 1, ["STOP received"])
    case("w-no-register", W, RATES, out, 2, ["no outcomes.csv"], change=lambda d: (d / "bids/outcomes.csv").unlink())
    form = ["--in", BID, "--form", FILLED, "--out", f"{BID}/pricing"]
    case("p-blank-form", P, PRICING, ["--in", BID, "--form", BLANK], 0, ["hidden row holds something", "line table under row 3"], ["line not filled"])
    case("p-filled-as-given", P, PRICING, form, 1, ["quantity times rate is not the line total", "out-of-scope item priced",
         "line not filled (hidden row)", "gap: no rate",
         "form quantity cell is empty", "unclear scope: not costed until answered"], change=with_costs(),
         after=lambda d: [] if "out-of-scope item priced" in (d / BID / "pricing/check.csv").read_text() else ["check.csv incomplete"])
    case("p-fixed", P, PRICING, form, 0, ["cost lines: 8 (1 gaps, 1 unclear, 1 out)", "44890.00", "blockers: 0"], ["line not filled (hidden row)", "rate not found", "form quantity cell is empty"], change=with_costs(form_fix=True))
    case("p-rate-no-source", P, PRICING, form, 1, ["rate with no source"], change=with_costs(COSTS.replace(",day,,,,pricing", ",day,900,,4500.00,pricing"), True))
    case("p-cost-arithmetic", P, PRICING, form, 1, ["quantity times rate is not the cost"], change=with_costs(COSTS.replace("18300.00", "18000.00"), True))
    case("p-out-costed", P, PRICING, form, 1, ["out-of-scope item costed"], change=with_costs(COSTS.replace("out,,,,,,", "out,8,day,610,S-01#row 1,4880.00"), True))
    case("p-unknown-source", P, PRICING, form, 1, ["rate source not in supplied/index.csv"], change=with_costs(COSTS.replace("S-01#row 4", "S-09#row 4"), True))
    case("p-total-wrong", P, PRICING, form, 1, ["total is not the sum of its lines"], change=with_costs(form_fix=True, extra=100))
    case("p-quantity-differs", P, PRICING, form, 0, ["form quantity differs from costs.csv"],
         change=with_costs(COSTS.replace("24,day,560,S-01#row 3,13440.00", "46,day,560,S-01#row 3,25760.00"), True))
    term = form + ["--term", "2027-05-01"]
    case("p-term-ends-inside", P, PRICING, term + ["2028-04-30"], 1, ["rate source ends inside the term\tvalid to 2027-09-30"], change=with_costs(form_fix=True))
    case("p-term-within", P, PRICING, term + ["2027-09-30"], 0, ["blockers: 0"], ["ends inside"], change=with_costs(form_fix=True))
    case("p-bad-term", P, PRICING, term + ["2027-01-01"], 2, ["--term needs two dates"])
    case("p-old-bid-rate", P, PRICING, form, 1, ["source says the rate came from an earlier bid"],
         change=with_costs(COSTS.replace(",day,,,,pricing", ",day,900,S-02#row 4,4500.00,pricing"), True))
    case("p-rate-not-in-source", P, PRICING, form, 0, ["rate not found in its source"], change=with_costs(COSTS.replace("9400,S-01#row 4,9400.00", "9500,S-01#row 4,9500.00"), True))
    case("p-stand-in-supplier", P, PRICING, form, 1, ["supplied by a stand-in or test"], change=with_costs(form_fix=True, supplier="Finance lead (TEST STAND-IN)"))
    case("p-assumption-stand-in", P, PRICING, form, 1, ["a stand-in or test is not an agreement"],
         change=with_costs(form_fix=True, assume={"status": "agreed", "by": "Delivery lead (TEST STAND-IN)", "on": "2026-12-12"}))
    case("p-assumption-no-name", P, PRICING, form, 1, ["agreed with no name or no date"], change=with_costs(form_fix=True, assume={"status": "agreed", "by": "", "on": ""}))
    case("p-assumption-named", P, PRICING, form, 0, ["blockers: 0"], change=with_costs(form_fix=True, assume={"status": "agreed", "by": "Sam Sample", "on": "2026-12-12"}))
    case("p-assumption-named-standing", P, PRICING, form, 0, ["blockers: 0"], ["stand-in"], change=with_costs(form_fix=True, assume={"status": "agreed", "by": "Jo Standing", "on": "2026-12-12"}))
    case("p-hidden-sheet", P, PRICING, ["--in", BID, "--form", BLANK], 0, ["hidden sheet: read it in full"], change=hide_sheet)
    case("p-stop-received", P, PRICING, ["--in", BID, "--out", f"{BID}/received"], 1, ["STOP received"])
    case("p-no-form", P, PRICING, ["--in", BID, "--form", f"{BID}/nothing.xlsx"], 2, ["no form"])
    if digest(HERE) != before: results.append(("fixture-unchanged", ["the fixture was written to"]))
    for p in HERE.rglob("__pycache__"): shutil.rmtree(p)
    fails = sum(1 for _, w in results if w)
    print(f"{len(results)} cases, {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
