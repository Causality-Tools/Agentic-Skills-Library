#!/usr/bin/env python3
"""protect-personal-data: apply a confirmed column plan to a table (a CSV): drop, pseudonymise, generalise,
scan free text, or keep.

  python scripts/pseudonymise.py --in data/work/find-duplicates --out data/work/protect-personal-data --config config/protect-personal-data.json --check
  python scripts/pseudonymise.py --in data/work/find-duplicates --out data/work/protect-personal-data --config config/protect-personal-data.json

--in is one CSV, or a stage folder. Every table of a folder needs its own entry in the config, with every column
classified: no table is copied through unseen.
--check applies the plan in memory and prints counts. It writes nothing and creates no key. Without --check the
config must hold "confirmed": true; the run writes <out>/<table>.csv and its rows in logs/changes.csv and
logs/issues.csv (--logs names another folder for the two logs; default logs). Pseudonyms are HMAC-SHA-256 with a key kept in private/ (made on first use, never printed).
The same key gives the same codes in every table and every run. Run leak_scan.py afterwards: this script does
not prove its own output. Exit 0 done, 1 done with blockers found, 2 could not run.
"""
import argparse, csv, datetime as dt, hashlib, hmac, json, os, pathlib, re, secrets, sys, unicodedata

try:
    import pandas as pd
except ImportError:
    print("protect-personal-data could not run: pandas is not installed"); sys.exit(2)

SKILL = "protect-personal-data"
ALLOWED = {"direct": {"drop", "pseudonymise"}, "indirect": {"drop", "pseudonymise", "generalise", "keep"},
           "sensitive": {"drop", "generalise", "keep"}, "free_text": {"drop", "scan"}, "safe": {"keep", "drop"}}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.])(?:(?:\+|00)[1-9][\d ().-]{6,16}\d"          # international
                   r"|0\d{2,5}[ -]?\d{3,4}[ -]?\d{3,4}"                        # national, leading 0
                   r"|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4})(?!\w)")                 # 3-3-4
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def stop(msg):
    print(f"protect-personal-data could not run: {msg}"); sys.exit(2)


def norm(v):
    """The form that is hashed and searched for: no accents, one case, single spaces."""
    v = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", v).strip().casefold()


def load_key(path, create):
    p = pathlib.Path(path)
    if p.parent.name != "private": stop("the key file must sit directly inside a private/ folder")
    if p.exists(): return bytes.fromhex(p.read_text(encoding="utf-8").strip())
    if not create: return secrets.token_bytes(32)          # a dry run uses a throwaway key and reports counts only
    p.parent.mkdir(parents=True, exist_ok=True); os.chmod(p.parent, 0o700)
    ignore = p.parent.parent / ".gitignore"                 # keep the key out of version control before it exists
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.exists() else []
    if not {"private/", "private", "/private/"} & {x.strip() for x in lines}:
        ignore.write_text("\n".join(lines + ["private/"]) + "\n", encoding="utf-8")
    key = secrets.token_bytes(32)
    with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f: f.write(key.hex() + "\n")
    return key


def generalise(values, spec):
    """Coarser values. A value that cannot be generalised becomes blank: it is never passed through."""
    how = spec.get("how")
    if how in ("month", "year"):
        n = 7 if how == "month" else 4
        return [v[:n] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else "" for v in values]
    if how == "bands":
        e = sorted(spec["edges"]); out = []
        for v in values:
            try: x = float(v)
            except ValueError: out.append(""); continue
            i = sum(x >= b for b in e)
            out.append(f"under {e[0]:g}" if i == 0 else f"{e[-1]:g}+" if i == len(e) else f"{e[i-1]:g} to under {e[i]:g}")
        return out
    if how == "lookup":
        ref = pd.read_csv(spec["file"], dtype=str, keep_default_na=False)
        m = dict(zip(ref[spec["from"]], ref[spec["to"]]))
        return [m.get(v, "") for v in values]
    if how == "prefix": return [v.strip()[:int(spec["length"])] for v in values]
    stop(f"unknown way to generalise: {how!r} (use month, year, bands, lookup or prefix)")


def merge_log(path, cols, rows, key, table):
    """Replace this skill's rows for this table. A row seen before keeps its first `when` and its `status`."""
    old = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if path.exists() else []
    mine = lambda r: r.get("skill") == SKILL and r.get("table") == table
    seen = {tuple(r[k] for k in key): r for r in old if mine(r)}
    for r in rows:
        prev = seen.get(tuple(r[k] for k in key))
        if prev: r.update({k: prev[k] for k in ("when", "status") if k in prev})
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows([r for r in old if not mine(r)] + rows)


def main():
    ap = argparse.ArgumentParser(description="Apply a confirmed personal-data plan to one table.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True); ap.add_argument("--check", action="store_true")
    ap.add_argument("--logs", default="logs")
    a = ap.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out)
    if not src.exists(): stop(f"nothing at {src}")
    if "/data/raw/" in out.resolve().as_posix() + "/": stop("--out is inside data/raw/, which is never written to")
    try: cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e: stop(f"config not readable ({e})")
    if not a.check and not confirmed(cfg):
        stop('the config does not hold "confirmed": true and their name in confirmed_by. A person sets it after reading the classification')
    files = sorted(src.glob("*.csv")) if src.is_dir() else [src]
    unplanned = [f.stem for f in files if not (cfg.get("tables") or {}).get(f.stem)]
    if unplanned or not files:            # fail closed: a table nobody classified is not passed on
        stop(f"the config has no entry for table(s) {unplanned}: classify every column of every table" if files else f"no CSV table in {src}")
    for f in files: planned(cfg, f.stem, list(pd.read_csv(f, dtype=str, nrows=0).columns))   # every plan is checked before any table is written
    for f in files: one(a, cfg, f, out)
    sys.exit(0)


def planned(cfg, table, columns):
    """The table's plan, once every column has a class and an action that class allows."""
    plan = (cfg.get("tables") or {}).get(table) or stop(f"the config has no entry for table '{table}'")
    cols = [c for c in columns if c != "_row"]
    unlisted, gone = [c for c in cols if c not in plan], [c for c in plan if c not in cols]
    if unlisted or gone:
        stop(f"table {table}: every column needs a class and an action. Not in the config: {unlisted}. In the config but not the table: {gone}")
    for c in cols:
        cls, act = plan[c].get("class"), plan[c].get("action")
        if act not in ALLOWED.get(cls, ()):
            stop(f"table {table}, column {c}: class {cls!r} cannot take action {act!r} (allowed: {sorted(ALLOWED.get(cls, []))})")
    return plan


def one(a, cfg, src, out):
    """Apply the plan to one table."""
    df = pd.read_csv(src, dtype=str, keep_default_na=False)
    table, now = src.stem, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    plan = planned(cfg, table, list(df.columns))
    if "_row" not in df.columns: df.insert(0, "_row", [f"{table}:{i}" for i in range(2, len(df) + 2)])
    cols = [c for c in df.columns if c != "_row"]
    key = load_key(cfg.get("key_file", "private/pseudonym.key"), create=not a.check)
    known = sorted({norm(v) for c in cols if plan[c]["class"] == "direct" for v in df[c]}, key=len, reverse=True)
    known = [v for v in known if len(v) >= 4]               # values of the direct columns, to look for inside free text
    known = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, known)) + r")(?!\w)") if known else None
    res, changes, issues, quasi = pd.DataFrame({"_row": df["_row"]}), [], [], []

    def log(col, rows, rule, new="[changed]"):
        changes.extend(dict(when=now, skill=SKILL, table=table, _row=r, column=col, old="[changed]", new=new, rule=rule) for r in rows)

    def issue(col, what, suggestion):
        issues.append(dict(when=now, skill=SKILL, table=table, _row="*", column=col, issue=what, severity="major",
                           suggestion=suggestion, status="open"))

    for c in cols:
        spec, raw = plan[c], df[c]
        act, name = spec["action"], spec.get("as", c)
        if act == "drop":
            log(c, ["*"], "drop", new=""); print(f"  {c}: {spec['class']}, dropped"); continue
        if act == "keep":
            new = list(raw)
        elif act == "pseudonymise":
            dom = spec.get("domain", c)
            code = lambda v: f"{dom}-" + hmac.new(key, f"{dom}\x1f{norm(v)}".encode(), hashlib.sha256).hexdigest()[:16]
            new = [code(v) if norm(v) else "" for v in raw]
            if len(set(new)) != len({norm(v) for v in raw}):
                stop(f"column {c}: two different values were given the same code; do not release, report this")
        elif act == "generalise":
            new = generalise(list(raw), spec)
        else:                                               # scan: remove a whole cell that holds a known identifier or a contact shape
            hit = lambda v: (known and known.search(norm(v))) or EMAIL.search(v) or PHONE.search(v)
            new = ["[removed]" if v and hit(v) else v for v in raw]
        diff = [r for r, o, n in zip(df["_row"], raw, new) if o != n]
        lost = sum(1 for o, n in zip(raw, new) if o and not n)
        if act != "keep": log(c, diff, act)
        if spec["class"] == "indirect": quasi.append(name)
        res[name] = new
        print(f"  {c}: {spec['class']}, {act}" + (f" ({spec.get('how')})" if act == "generalise" else "")
              + (f" as {name}" if name != c else "") + (f", {len(diff)} cells changed" if act != "keep" else "")
              + (f", {lost} could not be generalised and are blank" if lost else ""))
        if act == "generalise" and 100 * lost / max(1, sum(raw != "")) > 5:
            issue(c, f"not_generalised: {lost} filled values were blanked",
                  "clean the column first (dates must be ISO, numbers plain, lookup values exact)")
    k, rows_small = int(cfg.get("k", 5)), 0
    if quasi:                                               # k-anonymity on the indirect identifiers that are left
        sizes = res.groupby(quasi, dropna=False).size()
        small, rows_small = int((sizes < k).sum()), int(sizes[sizes < k].sum())
        print(f"  groups on the indirect identifiers left ({', '.join(quasi)}): {len(sizes)}; "
              f"under {k} rows: {small} groups holding {rows_small} of {len(res)} rows")
        if small:
            issue("+".join(quasi), f"small_groups: {small} groups under {k} rows hold {rows_small} rows",
                  "generalise further or drop a column before this table goes beyond the team")
    if not a.check:
        out.mkdir(parents=True, exist_ok=True)
        res.to_csv(out / f"{table}.csv", index=False)
        merge_log(pathlib.Path(a.logs) / "changes.csv", CHANGES, changes, ("_row", "column", "rule"), table)
        merge_log(pathlib.Path(a.logs) / "issues.csv", ISSUES, issues, ("_row", "column", "issue"), table)
    print(("CHECK ONLY, nothing written: " if a.check else "DONE: ")
          + f"{table}, {len(res)} rows, {len(res.columns) - 1} of {len(cols)} columns left, {len(changes)} change records, "
          + f"{rows_small} rows in groups under {k}. Run leak_scan.py next")


if __name__ == "__main__":
    main()
