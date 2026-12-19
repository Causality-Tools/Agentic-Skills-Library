"""Checks a bid's cost lines and the buyer's pricing form, never changing either.

    python3 -I check_pricing.py --in bids/<bid> [--form <xlsx>] [--term <start> <end>] [--out bids/<bid>/pricing] [--check]

--in     the bid folder; reads pricing/costs.csv, pricing/assumptions.csv and supplied/ where they exist.
--form   a pricing workbook: the buyer's blank form (to see its structure) or a person's filled copy.
--term   the contract's first and last day, YYYY-MM-DD: a rate source that ends before the term does is a blocker.
--out    writes check.csv there. Without it, or with --check, nothing is written.

Finds arithmetic that does not add up; rates with no source, or a source not indexed, from a stand-in or test,
ending inside the term, not giving that rate, or saying it came from an earlier bid; out-of-scope items costed
or priced; hidden parts that hold something; formulas with no saved value; form quantities that differ from
costs.csv or are empty; assumptions agreed with no name or date, or by a stand-in or test.
Exit 0 done, 1 blockers found, 2 could not run. The last lines are counts only.
"""
import argparse, csv, pathlib, re, sys

COLS = "line item section scope quantity unit rate rate_source cost form_ref answer_ref notes".split()
QTY = re.compile(r"\b(quantity|qty|days|hours|units|number|sessions)\b", re.I)
RATE = re.compile(r"\b(rate|unit price|unit cost|price per)\b", re.I)
TOT = re.compile(r"\b(line total|total|amount|cost|price)\b", re.I)
TOL = 0.01
TESTY = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes
OLD = re.compile(r"last year|previous bid|earlier bid|old bid|last bid|from memory|guess", re.I)
VALID = re.compile(r"valid\b[^.\n]*?(\d{4}-\d{2}-\d{2})", re.I)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
found, seen = [], set()


def note(sev, where, issue, detail=""):
    if (where, issue, detail) not in seen:  # one line per finding
        seen.add((where, issue, detail)); found.append({"where": where, "severity": sev, "issue": issue, "detail": detail})


def num(v):
    try:
        return None if v is None or isinstance(v, bool) else float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return r.fieldnames or [], [{k: (v or "").strip() for k, v in row.items() if k} for row in r]


def sources(bid):
    """Each supplied document: who supplied it, its text where readable, and the day its rates end."""
    out, idx = {}, bid / "supplied" / "index.csv"
    if not idx.is_file():
        return out
    for r in read(idx)[1]:
        fp = bid / "supplied" / r.get("file", "")
        text = fp.read_text(encoding="utf-8", errors="replace") if fp.is_file() and fp.suffix in (".md", ".csv", ".txt") else None
        valid = r.get("valid_to", "")
        if not valid and text and VALID.search(text):
            valid = VALID.search(text).group(1)
        out[r.get("id", "")] = {"by": r.get("supplied_by", ""), "text": text, "valid_to": valid}
    return out


def spellings(v):
    return {str(int(v)), f"{int(v):,}", f"{v:.2f}", f"{v:,.2f}"} if v == int(v) else {f"{v:.2f}", f"{v:,.2f}", f"{v:g}"}


def check_source(w, row, rt, srcs, term):
    sid = row["rate_source"].split("#")[0].strip()
    src = srcs.get(sid)
    if not src:
        return note("blocker", w, "rate source not in supplied/index.csv", sid) if srcs else None
    if TESTY.search(src["by"]): note("blocker", sid, "rate source supplied by a stand-in or test: not approved", src["by"])
    if term and src["valid_to"] and src["valid_to"] < term[1]:
        note("blocker", sid, "rate source ends inside the term", f"valid to {src['valid_to']}, term ends {term[1]}")
    elif term and not src["valid_to"]:
        note("minor", sid, "rate source gives no end date: ask its owner")
    if src["text"] is not None and rt is not None:
        pats = [re.compile(rf"(?<![\d.,]){re.escape(x)}(?!\d)") for x in spellings(rt)]
        hits = [ln for ln in src["text"].splitlines() if any(p.search(ln) for p in pats)]
        if not hits:
            note("major", w, "rate not found in its source", f"{row['rate']} in {sid}")
        elif all(OLD.search(ln) for ln in hits):
            note("blocker", w, "source says the rate came from an earlier bid or memory", hits[0].strip()[:160])


def check_costs(bid, term):
    path = bid / "pricing" / "costs.csv"
    if not path.is_file():
        return note("minor", "pricing/costs.csv", "no cost lines yet") or []
    srcs = sources(bid)
    cols, rows = read(path)
    miss = [c for c in COLS if c not in cols]
    if miss:
        note("blocker", "pricing/costs.csv", "missing columns", ", ".join(miss))
        return []
    for row in rows:
        w = f"costs.csv line {row['line'] or '?'}"
        q, rt, c = num(row["quantity"]), num(row["rate"]), num(row["cost"])
        if row["scope"] not in ("in", "out", "unclear"): note("major", w, "scope is not in, out or unclear", row["scope"])
        if row["scope"] == "out" and (c or rt):
            note("blocker", w, "out-of-scope item costed", row["item"])
            continue
        if row["rate_source"]: check_source(w, row, rt, srcs, term)
        elif row["rate"]: note("blocker", w, "rate with no source", f"{row['item']}: {row['rate']}")
        if row["scope"] == "in" and not row["rate"]:
            note("major", w, "gap: no rate", row["item"])
        elif row["scope"] == "unclear" and not row["rate"]:
            note("major", w, "unclear scope: not costed until answered", row["item"])
        if q is not None and rt is not None:
            if c is None or abs(q * rt - c) > TOL:
                note("blocker", w, "quantity times rate is not the cost", f"{row['quantity']} x {row['rate']} = "
                     f"{q * rt:.2f}, cost says {row['cost'] or 'nothing'}")
    return rows


def check_assumptions(bid):
    path = bid / "pricing" / "assumptions.csv"
    cols, rows = read(path) if path.is_file() else (["agreed_by", "agreed_on"], [])
    if "agreed_by" not in cols or "agreed_on" not in cols:
        note("major", "pricing/assumptions.csv", "missing columns", "agreed_by, agreed_on")
    for row in rows:
        w, by = f"assumptions.csv {row.get('id') or '?'}", row.get("agreed_by", "")
        if row.get("status") == "agreed" and not (by and DATE.match(row.get("agreed_on", ""))):
            note("blocker", w, "agreed with no name or no date")
        if TESTY.search(by): note("blocker", w, "a stand-in or test is not an agreement", by)


def header(ws):
    for row in ws.iter_rows():
        cols = {}
        for cell in row:
            t = str(cell.value) if isinstance(cell.value, str) else ""
            key = next((k for k, pat in (("qty", QTY), ("rate", RATE), ("total", TOT)) if t and k not in cols
                        and pat.search(t) and not (k == "total" and RATE.search(t))), None)
            if key and cell.column not in cols.values():
                cols[key] = cell.column
        if len(cols) == 3:
            return row[0].row, cols
    return None, None


def label(ws, r, before):
    return " ".join(str(v).strip() for v in (ws.cell(r, c).value for c in range(1, before)) if v not in (None, ""))


def check_form(path, costs):
    try:
        import openpyxl
        wf, wv = openpyxl.load_workbook(path), openpyxl.load_workbook(path, data_only=True)
    except ImportError:
        print("openpyxl is not installed: it is needed to read the form"); sys.exit(2)
    except Exception as e:  # unreadable workbook
        print(f"cannot read {path.name}: {e}"); sys.exit(2)
    out_items = [r["item"].lower() for r in costs if r["scope"] == "out" and r["item"]]
    filled = set()
    for ws in wf.worksheets:
        vs, name = wv[ws.title], ws.title
        print(f"info\tsheet {name}: {ws.sheet_state}, {ws.max_row} rows, {ws.max_column} columns")
        if ws.sheet_state != "visible":
            note("major", f"{path.name}#{name}", f"{ws.sheet_state} sheet: read it in full")
        for r in (r for r in range(1, ws.max_row + 1) if ws.row_dimensions[r].hidden):
            text = [str(c.value) for c in ws[r] if c.value not in (None, "")]
            if text: note("major", f"{path.name}#{name}!{r}", "hidden row holds something", " | ".join(text)[:200])
        for key in (k for k, d in ws.column_dimensions.items() if d.hidden):
            note("major", f"{path.name}#{name}!{key}", "hidden column: read it")
        formulas = [c for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
        for cell in (c for c in formulas if vs[c.coordinate].value is None):
            note("minor", f"{path.name}#{name}!{cell.coordinate}", "formula with no saved value", "open it in a spreadsheet program")
        print(f"info\tsheet {name}: {len(formulas)} formulas")
        h, cols = header(vs)
        if not h:
            continue
        print(f"info\tsheet {name}: line table under row {h}")
        lines, since_sub, empty = [], [], []
        for r in range(h + 1, vs.max_row + 1):
            q, rt, t = (num(vs.cell(r, cols[k]).value) for k in ("qty", "rate", "total"))
            lab = label(vs, r, min(cols.values()))
            where = f"{path.name}#{name}!{r}"
            if re.search(r"total", lab, re.I) and t is not None:
                if re.search(r"incl", lab, re.I) or (re.search(r"\b(tax|vat)\b", lab, re.I) and not re.search(r"excl", lab, re.I)):
                    note("minor", where, "total with tax not checked", lab)
                    continue
                part = since_sub if re.search(r"sub", lab, re.I) else lines
                if abs(sum(part) - t) > TOL:
                    note("blocker", where, "total is not the sum of its lines", f"{lab}: {t:.2f}, lines add to {sum(part):.2f}")
                if part is since_sub:
                    since_sub = []
                continue
            if q is not None and rt is not None and t is not None and abs(q * rt - t) > TOL:
                note("blocker", where, "quantity times rate is not the line total", f"{lab}: {q:g} x {rt:g} = {q * rt:.2f}, total says {t:.2f}")
            if t is not None:
                lines.append(t); since_sub.append(t)
            elif lab:
                empty.append((where, lab, vs.row_dimensions[r].hidden))
            if lab and (t or rt) and any(o in lab.lower() or lab.lower() in o for o in out_items):
                note("blocker", where, "out-of-scope item priced", lab)
        filled.update([name] if lines else [])
        for where, lab, hidden in (empty if lines else []):
            note("major", where, "line not filled" + (" (hidden row)" if hidden else ""), lab)
    for row in costs:
        m = re.match(r"^(.+?)#(.+)!([A-Z]+\d+)$", row["form_ref"])
        if not m or m.group(1) != path.name or m.group(2) not in wv.sheetnames or not row["quantity"]: continue
        v = num(wv[m.group(2)][m.group(3)].value)
        if v is None and m.group(2) in filled:
            note("major", row["form_ref"], "form quantity cell is empty", f"costs.csv {row['quantity']} ({row['item']})")
        elif v is not None and abs(v - num(row["quantity"])) > TOL:
            note("major", row["form_ref"], "form quantity differs from costs.csv", f"form {v:g}, costs.csv {row['quantity']} ({row['item']})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--form")
    ap.add_argument("--term", nargs=2, metavar=("START", "END"))
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    bid = pathlib.Path(a.inp)
    if a.out and "received" in pathlib.Path(a.out).parts:
        print("STOP received: will not write inside a bid's received/ folder"); return 1
    if not bid.is_dir() or (a.term and not (all(DATE.match(d) for d in a.term) and a.term[0] <= a.term[1])):
        print(f"no bid folder {bid}" if not bid.is_dir() else "--term needs two dates, YYYY-MM-DD, start first"); return 2
    costs = check_costs(bid, a.term)
    check_assumptions(bid)
    if a.form:
        form = pathlib.Path(a.form)
        if not form.is_file():
            print(f"no form {form}"); return 2
        check_form(form, costs)
    order = {"blocker": 0, "major": 1, "minor": 2}; found.sort(key=lambda f: (order[f["severity"]], f["where"]))
    for f in found:
        print(f"{f['severity']}\t{f['where']}\t{f['issue']}" + (f"\t{f['detail']}" if f["detail"] else ""))
    if a.out and not a.check:
        out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
        with open(out / "check.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, ["where", "severity", "issue", "detail"], lineterminator="\n")
            w.writeheader(); w.writerows(found)
    cost = sum(num(r["cost"]) or 0 for r in costs if r["scope"] != "out")
    n = {k: sum(f["severity"] == k for f in found) for k in order}
    gaps = sum(r["scope"] == "in" and not r["rate"] for r in costs)
    print(f"cost lines: {len(costs)} ({gaps} gaps, {sum(r['scope'] == 'unclear' for r in costs)} unclear, "
          f"{sum(r['scope'] == 'out' for r in costs)} out), cost of lines in or unclear scope: {cost:.2f}")
    print(f"blockers: {n['blocker']}, major: {n['major']}, minor: {n['minor']}")
    return 1 if n["blocker"] else 0


if __name__ == "__main__":
    sys.exit(main())
