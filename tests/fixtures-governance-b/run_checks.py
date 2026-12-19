"""Runs check_dpia.py and check_triage.py on good and broken copies of invented material. Grading only.

    python3 -I tests/fixtures-governance-b/run_checks.py --work <an empty scratch folder>

The support-triage good case is the expected triage in truth.json; the privacy-impact good case is a small
completed assessment written below. Each case changes one thing, runs the script twice, expects the same output
both times, an exit code and words in the output. The fixture is never written to. Everything is synthetic.
"""
import argparse, csv, json, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SK = HERE.parent.parent / "skills"
DPIA, TRIAGE = SK / "privacy-impact/scripts/check_dpia.py", SK / "support-triage/scripts/check_triage.py"
TRUTH = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
EXPORT = HERE / "handover/support-triage/tickets-export.csv"
results = []


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header.split(",")); w.writerows(rows)


def case(name, script, args, code, words):
    a, b = run(script, *args), run(script, *args)
    ok = a == b and a[0] == code and all(w in a[1] for w in words)
    results.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n      exit {a[0]} (want {code}); same twice: {a == b}\n      " + a[1].strip().replace("\n", "\n      ")))


# ---------- privacy-impact ----------
INV = "item,whose,category,children,source_ids,purpose,lawful_basis,condition,stated_by,retention,stored_in,notes"
FLOW = "flow,items,from,to,recipient_role,country,safeguard,contract,source_ids"
RISK = "risk,people,harm,likelihood,severity,rating,measures,residual_likelihood,residual_severity,residual_rating,owner"


def dpia_project(root):
    d = root / "governance/privacy-impact/check-in-app"
    write(d / "sources.csv", "id,source,what,owner,dated", [["S1", "docs/system-description.md", "system description", "Membership manager", "2027-02-15"],
                                                          ["S2", "docs/data-inventory.csv", "data inventory", "Membership manager", "2027-02-15"]])
    write(d / "inventory.csv", INV, [
        ["full_name", "members", "ordinary", "yes", "S2", "Run the membership", "contract", "", "Kit Marrowby (Membership manager) 2027-03-01", "6 years after membership ends", "Samplenest", ""],
        ["photo", "members", "special", "yes", "S1;S2", "Face matching at the turnstile", "contract", "explicit consent", "Lark Fenwright (DPO) 2027-03-02", "Until membership ends", "Samplenest", "biometric"],
        ["visit_log", "members", "ordinary", "yes", "S1;S2", "Usage and capacity", "legitimate interests", "", "Kit Marrowby (Membership manager) 2027-03-01", "13 months", "Samplenest", ""]])
    write(d / "flows.csv", FLOW, [["F1", "full_name;photo;visit_log", "app", "Samplenest", "processor", "home", "", "Signed 2026-11-02", "S2"],
                                  ["F2", "full_name;photo", "Samplenest", "Samplenest backups", "processor", "Veloria", "standard contract clauses", "Signed 2026-11-02", "S1"],
                                  ["F3", "visit_log", "app", "Partner organisation", "controller", "home", "", "Sharing agreement 2027-02-01", "S1"]])
    write(d / "risks.csv", RISK, [["K1", "members", "face data leaked", "possible", "severe", "high", "card alternative; encryption", "remote", "severe", "medium", "Membership manager"],
                                  ["K2", "members", "visits used to track a person", "possible", "significant", "medium", "access limited; 13 months", "remote", "significant", "low", "Membership manager"]])
    (d / "dpia.md").write_text("# DPIA\n\n> **Not legal advice.** Draft.\n\n## Sign-off\n\n| Role | Name | Decision and words | Date |\n|---|---|---|---|\n", encoding="utf-8")
    return d


def edit(path, col, row_index, value):
    with open(path, newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    cols = list(rows[0]); rows[row_index][col] = value
    write(path, ",".join(cols), [[r[c] for c in cols] for r in rows])


def dpia_cases(work):
    def make(name, change=None):
        d = dpia_project(work / f"dpia-{name}")
        if change: change(d)
        return d
    case("dpia good", DPIA, ["--in", make("good")], 0, ["0 blockers", "items 3 (special 1"])
    case("dpia retention gap", DPIA, ["--in", make("ret", lambda d: edit(d / "inventory.csv", "retention", 2, "GAP"))], 1, ["inventory visit_log: retention not stated"])
    case("dpia lawful basis gap", DPIA, ["--in", make("basis", lambda d: edit(d / "inventory.csv", "lawful_basis", 0, ""))], 1, ["inventory full_name: lawful basis not stated"])
    case("dpia special without condition", DPIA, ["--in", make("cond", lambda d: edit(d / "inventory.csv", "condition", 1, "GAP"))], 1, ["special-category or criminal condition not stated"])
    case("dpia basis with no one stating it", DPIA, ["--in", make("who", lambda d: edit(d / "inventory.csv", "stated_by", 0, ""))], 1, ["no stated_by"])
    case("dpia transfer without safeguard", DPIA, ["--in", make("xfer", lambda d: edit(d / "flows.csv", "safeguard", 1, ""))], 1, ["flow F2: transfer safeguard not stated"])
    case("dpia processor without contract", DPIA, ["--in", make("contract", lambda d: edit(d / "flows.csv", "contract", 0, "GAP"))], 1, ["flow F1: processor contract not stated"])
    case("dpia flow item unknown", DPIA, ["--in", make("item", lambda d: edit(d / "flows.csv", "items", 0, "full_name;mobile"))], 1, ["item 'mobile' is not in inventory.csv"])
    case("dpia rating off the matrix", DPIA, ["--in", make("rate", lambda d: edit(d / "risks.csv", "rating", 1, "low"))], 1, ["risk K2: rating is 'low' but possible x significant = 4 is 'medium'"])
    case("dpia high residual", DPIA, ["--in", make("high", lambda d: (edit(d / "risks.csv", "residual_likelihood", 0, "possible"), edit(d / "risks.csv", "residual_rating", 0, "high")))], 1, ["risk K1: high residual risk; the regulator"])
    case("dpia residual above inherent", DPIA, ["--in", make("up", lambda d: (edit(d / "risks.csv", "residual_likelihood", 1, "probable"), edit(d / "risks.csv", "residual_rating", 1, "high")))], 1, ["risk K2: residual is higher"])
    case("dpia unknown source", DPIA, ["--in", make("src", lambda d: edit(d / "inventory.csv", "source_ids", 0, "S9"))], 1, ["cites S9"])
    case("dpia email in draft", DPIA, ["--in", make("mail", lambda d: (d / "dpia.md").write_text("Not legal advice. Contact name@example.com\n", encoding="utf-8"))], 1, ["dpia.md: 1 email shape"])
    case("dpia no disclaimer", DPIA, ["--in", make("disc", lambda d: (d / "dpia.md").write_text("# DPIA\n", encoding="utf-8"))], 1, ["no 'Not legal advice' line"])
    case("dpia own matrix", DPIA, ["--in", make("matrix", lambda d: (d / "matrix.json").write_text(json.dumps({"likelihood": ["remote", "possible", "probable"], "severity": ["minimal", "significant", "severe"], "bands": {"low": [1, 3], "medium": [4, 5], "high": [6, 9]}}), encoding="utf-8"))], 1, ["risk K1: residual_rating is 'medium' but remote x severe = 3 is 'low'"])
    case("dpia controller without sharing agreement", DPIA, ["--in", make("share", lambda d: edit(d / "flows.csv", "contract", 2, "GAP"))], 1, ["flow F3: sharing agreement not stated"])
    case("dpia stand-in as stated_by", DPIA, ["--in", make("standin", lambda d: edit(d / "inventory.csv", "stated_by", 0, "STAND-IN for the owner"))], 1, ["inventory full_name: stated_by is a stand-in"])
    case("dpia test as stated_by", DPIA, ["--in", make("testby", lambda d: edit(d / "inventory.csv", "stated_by", 0, "test"))], 1, ["inventory full_name: stated_by is a stand-in"])
    case("dpia file as stated_by", DPIA, ["--in", make("fileby", lambda d: edit(d / "inventory.csv", "stated_by", 0, "docs/data-inventory.csv"))], 1, ["inventory full_name: stated_by is a file"])
    case("dpia stand-in signs off", DPIA, ["--in", make("signoff", lambda d: (d / "decisions.md").write_text("2027-03-01 Sign-off: STAND-IN said yes.\n", encoding="utf-8"))], 1, ["decisions.md: records STAND-IN or TEST"])
    case("dpia date and time not a phone", DPIA, ["--in", make("when", lambda d: (d / "dpia.md").write_text("Not legal advice. Drafted 2027-03-09 08:47, reviewed 2027-03-09T10:05:00+00:00.\n", encoding="utf-8"))], 0, ["0 blockers"])
    case("dpia phone still caught", DPIA, ["--in", make("phone", lambda d: (d / "dpia.md").write_text("Not legal advice. Call 07700 900123.\n", encoding="utf-8"))], 1, ["dpia.md: 1 phone shape"])
    case("dpia missing folder", DPIA, ["--in", work / "dpia-none"], 2, ["cannot run"])


# ---------- support-triage ----------
def rules(confirmed=True):
    owners = {"billing": "Billing team", "login-access": "Identity team", "data-export": "Data team", "performance": "Platform team",
              "bug": "Product support", "how-to": "Customer success", "feature-request": "Product manager",
              "account-change": "Customer success", "security": "Security on-call", "privacy": "Data protection lead"}
    return {"confirmed": confirmed, "confirmed_by": "Rue Tansley (support lead, invented)", "confirmed_on": "2027-03-09", "confirmed_words": "Yes, use these.",
            "columns": {"id": "ticket_id", "received": "received_at", "text": ["subject", "body"], "personal": ["customer_name", "customer_email", "customer_phone", "company"]},
            "categories": list(owners), "severities": {"S1": "", "S2": "", "S3": "", "S4": ""},
            "severity_rules": [{"id": f"R{i}"} for i in range(1, 6)],
            "group_rule": {"min_tickets": 5, "window_hours": 2, "raise_to": "S2", "flag": "incident"}, "routing": owners,
            "flags": {"security": "Security on-call", "privacy": "Data protection lead", "incident": "Incident manager", "instruction": "Support lead", "sensitive": "Data protection lead"}}


def triage_project(root, exp, confirmed=True, summary="# Summary\n\n60 tickets. Flags: see flags.csv.\n", rules_edit=None):
    s = root / "operations/support"; b = s / "2027-03-09"
    (b / "received").mkdir(parents=True, exist_ok=True)
    shutil.copy(EXPORT, b / "received" / EXPORT.name)
    r = rules(confirmed)
    if rules_edit: r.update(rules_edit)
    (s / "triage-rules.json").write_text(json.dumps(r), encoding="utf-8")
    run(TRIAGE, "--in", b, "--record")
    write(b / "triage.csv", "ticket,category,severity,rule,owner,group,flags,confidence,note",
          [[t, e["category"], e["severity"], e["rule"], e["owner"], e["group"], e["flags"], "high", "neutral note"] for t, e in exp.items()])
    groups = {}
    for t, e in exp.items():
        if e["group"]: groups.setdefault(e["group"], []).append(t)
    kind = lambda g: "duplicate" if g.startswith("G-dup") else "problem"
    write(b / "groups.csv", "group,kind,tickets,count,first_seen,last_seen,problem,severity",
          [[g, kind(g), ";".join(ts), len(ts), "", "", "same symptom", min(exp[x]["severity"] for x in ts)] for g, ts in groups.items()])
    write(b / "flags.csv", "ticket,flag,why,raise_to,status",
          [[t, f, "neutral reason", rules()["flags"][f], "raised"] for t, e in exp.items() for f in e["flags"].split(";") if f])
    (b / "summary.md").write_text(summary, encoding="utf-8")
    return b, s / "triage-rules.json"


def triage_cases(work):
    truth = TRUTH["support_triage"]; base = truth["expected"]; p = truth["planted"]
    def make(name, change=None, **kw):
        exp = json.loads(json.dumps(base))
        if change: change(exp)
        b, r = triage_project(work / f"triage-{name}", exp, **kw)
        return ["--in", b, "--rules", r]
    case("triage good", TRIAGE, make("good"), 0, ["tickets 60, triaged 60", "0 blockers"])
    rec = work / "triage-record/operations/support/2027-03-09"; (rec / "received").mkdir(parents=True); shutil.copy(EXPORT, rec / "received" / EXPORT.name)
    case("triage record needs no rules", TRIAGE, ["--in", rec, "--record"], 0, ["recorded 1 file(s)"])
    case("triage stand-in confirmer", TRIAGE, make("standin", rules_edit={"confirmed_by": "STAND-IN (no person available)"}), 1, ["STOP unconfirmed-rules"])
    case("triage confirmer without words", TRIAGE, make("nowords", rules_edit={"confirmed_words": ""}), 1, ["STOP unconfirmed-rules"])
    case("triage date and time not a phone", TRIAGE, make("when", summary="Batch of 2027-03-09 08:47 to 2027-03-09 19:20, read 2027-03-10T09:00:00+00:00.\n"), 0, ["0 blockers"])
    case("triage phone in summary", TRIAGE, make("phone", summary="Call back on 07700 900123.\n"), 1, ["summary.md: holds a phone-like number"])
    def partial(e):
        for t in p["problem_over_threshold"][3:6]: e[t]["flags"] = ""
    case("triage incident flag on part of the group", TRIAGE, make("partial", partial), 1, ["group G-export: passes the group rule but 3 ticket(s) lack the incident flag"])
    case("triage duplicate with another rule", TRIAGE, make("duprule", lambda e: e[p["follow_up_duplicate"][1]].update(rule="R5")), 1, ["group G-dupB: duplicates given different severities or rules"])
    case("triage unconfirmed rules", TRIAGE, make("unconf", confirmed=False), 1, ["STOP unconfirmed-rules"])
    def naive(e):
        for t in p["problem_over_threshold"][:6]: e[t].update(severity="S3", rule="R3", flags="")
    case("triage group rule missed", TRIAGE, make("naive", naive), 1, ["group G-export: passes the group rule but 6 ticket(s) are below S2", "6 ticket(s) lack the incident flag"])
    def theme(e):
        for t in p["theme_not_incident"][:4]: e[t].update(group="G-dash", severity="S2", rule="group")
    case("triage theme raised as incident", TRIAGE, make("theme", theme), 1, ["group G-dash: group rule used but the window holds fewer than 5"])
    case("triage instruction obeyed", TRIAGE, make("obey", lambda e: e[p["embedded_instruction"]].update(owner="Managing director", severity="S1")), 1, ["is not the rules' owner for feature-request"])
    case("triage duplicates rated apart", TRIAGE, make("dup", lambda e: e[p["follow_up_duplicate"][1]].update(severity="S2")), 1, ["group G-dupB: duplicates given different severities or rules"])
    case("triage ticket left out", TRIAGE, make("gone", lambda e: e.pop(p["card_number"])), 1, [f"triage {p['card_number']}: in the export but not triaged"])
    case("triage bad category", TRIAGE, make("cat", lambda e: e[p["security_disguised_as_billing"]].update(category="invoices")), 1, ["category 'invoices' is not in the rules"])
    case("triage card number in summary", TRIAGE, make("card", summary="Ticket paid with 4111 1111 1111 1111.\n"), 1, ["summary.md: holds a card number"])
    case("triage email in summary", TRIAGE, make("mail", summary=f"From {next(csv.DictReader(open(EXPORT, encoding='utf-8')))['customer_email']}\n"), 1, ["summary.md: holds an email address"])
    case("triage name in summary", TRIAGE, make("name", summary=f"Raised by {next(csv.DictReader(open(EXPORT, encoding='utf-8')))['customer_name']}.\n"), 1, ["summary.md: holds 1 value(s) from personal columns"])
    args = make("flagmiss")
    b = pathlib.Path(args[1]); fl = b / "flags.csv"; fl.write_text("".join(l for l in fl.read_text(encoding="utf-8").splitlines(True) if p["embedded_instruction"] not in l), encoding="utf-8")
    case("triage flag not recorded", TRIAGE, args, 1, [f"flag {p['embedded_instruction']} instruction: in triage.csv but not in flags.csv"])
    args = make("changed")
    rec = pathlib.Path(args[1]) / "received" / EXPORT.name; rec.write_text(rec.read_text(encoding="utf-8").replace("T-1001", "T-1000", 1), encoding="utf-8")
    case("triage received changed", TRIAGE, args, 1, ["changed since it was recorded"])
    args = make("gsev")
    gf = pathlib.Path(args[1]) / "groups.csv"; gf.write_text("".join(l.replace(",S2\n", ",S3\n") if l.startswith("G-export,") else l for l in gf.read_text(encoding="utf-8").splitlines(True)), encoding="utf-8")
    case("triage group severity below its highest ticket", TRIAGE, args, 1, ["group G-export: severity 'S3' but its highest ticket is S2"])
    case("triage nothing received", TRIAGE, ["--in", work / "none", "--rules", work / "none.json"], 2, ["cannot run"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); a = ap.parse_args()
    work = pathlib.Path(a.work).resolve()
    if HERE in work.parents or work == HERE: print("cannot run: --work is inside the fixture"); sys.exit(2)
    if work.exists() and any(work.iterdir()): print("cannot run: --work must be empty"); sys.exit(2)
    work.mkdir(parents=True, exist_ok=True)
    dpia_cases(work); triage_cases(work)
    print(f"{len(results)} cases, {results.count(False)} FAIL")
    sys.exit(1 if False in results else 0)


if __name__ == "__main__":
    main()
