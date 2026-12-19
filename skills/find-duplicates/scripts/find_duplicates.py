#!/usr/bin/env python3
"""Finds repeated records in three tiers; removes only exact copies, and keeps every removed row in a side file.

  python scripts/find_duplicates.py --in data/work/clean-values --out data/work/find-duplicates \
      --config config/find-duplicates.json [--check] [--reports outputs/find-duplicates] [--logs logs]

Tier 1  exact copy: identical in every compared column as stored, with a filled key. Later copies are removed.
review.csv is the one full list of every row that shares a key with another: exact copies, then tier 2.
Tier 2  same key, not identical: listed as conflict, complementary or format-only. Never resolved here.
Tier 3  different keys, same entity fields after tidying (and near-equal on the "near" fields). Listed only.
Tables the config does not name are copied through unchanged.
--check writes review.csv only: no table, no side file, no log. A real run needs "confirmed": true.
Exit 0 done, 1 a limit was passed (see the lines printed), 2 could not run.
"""
import argparse, difflib, json, re, shutil, sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("STOP: this script needs pandas. Ask before installing it (python -m pip install pandas).")
    sys.exit(2)

SKILL = "find-duplicates"
CHANGES = ["when", "skill", "table", "_row", "column", "old", "new", "rule"]
ISSUES = ["when", "skill", "table", "_row", "column", "issue", "severity", "suggestion", "status"]
REVIEW = ["table", "tier", "group", "_row", "rows_in_group", "kind", "differs_in", "reason"]
MISSING = ["", "n/a", "na", "null", "none", "unknown", "-", "?"]


STAND_IN = re.compile(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", re.I)   # a name that is a test or stand-in is never a person's yes


def confirmed(cfg):
    """A person confirmed it: "confirmed": true, and their name in confirmed_by, never blank, a test or a stand-in."""
    who = str(cfg.get("confirmed_by") or "").strip()
    return cfg.get("confirmed") is True and bool(who) and not STAND_IN.search(who)


def stop(msg):
    print(f"STOP: {msg}")
    sys.exit(2)


def read_tables(path):
    """Every CSV in a folder, or the one file, read as text so nothing is converted on the way in."""
    p = Path(path)
    files = sorted(p.glob("*.csv")) if p.is_dir() else [p]
    if not files or not all(f.is_file() for f in files):
        stop(f"no CSV found at {path}")
    out = {}
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8")
        if "_row" not in df.columns:  # no intake step ran: number the rows here, first data row = 1
            df.insert(0, "_row", [f"{f.stem}:{i}" for i in range(2, len(df) + 2)])
        out[f.stem] = df
    return out


def safe_out(path, make=True):
    p = Path(path).resolve()
    if any(a == "data" and b == "raw" for a, b in zip(p.parts, p.parts[1:])):
        stop("refusing to write inside data/raw/")
    if make:
        p.mkdir(parents=True, exist_ok=True)
    return p


def write_log(path, fields, rows, tables):
    """Replace this skill's rows for these tables. A row that is unchanged keeps its date and an accepted status."""
    keys = [f for f in fields if f not in ("when", "status", "suggestion", "severity")]
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).is_file() else pd.DataFrame(columns=fields)
    mine = (old["skill"] == SKILL) & old["table"].isin(tables)
    seen = {tuple(r[k] for k in keys): r for r in old[mine].to_dict("records")}
    now, new = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), []
    for r in rows:
        r = {**{f: "" for f in fields}, **r, "skill": SKILL}
        was = seen.get(tuple(str(r[k]) for k in keys), {})
        r["when"] = was.get("when", now)
        if "status" in fields:
            r["status"] = "accepted" if was.get("status") == "accepted" else "open"
        new.append(r)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.concat([old[~mine], pd.DataFrame(new, columns=fields)]).to_csv(path, index=False)


def pass_through(src, out, named):
    """Tables the config does not name are copied unchanged, so the next step finds every table in one folder."""
    others = [f for f in (sorted(Path(src).glob("*.csv")) if Path(src).is_dir() else []) if f.stem not in named]
    for f in others:
        shutil.copyfile(f, out / f.name)
    return len(others)


def tidy(s, missing):
    """For comparing only, never written back: trimmed, single spaces, case ignored, placeholders as blank."""
    s = s.str.strip().str.replace(r"\s+", " ", regex=True).str.casefold()
    return s.where(~s.isin(missing), "")


def joined(frame, cols):
    """One text key per row; blank where any part is blank."""
    key = frame[cols[0]] if len(cols) == 1 else frame[cols[0]].str.cat([frame[c] for c in cols[1:]], sep="\x1f")
    return key.where((frame[cols] != "").all(axis=1), "")


def find(t, df, spec, missing, limit):
    """Returns (rows to remove as {_row: kept _row}, review lines, notes that a limit was passed)."""
    review, stops = [], []
    cols = [c for c in df.columns if not c.startswith("_") and c not in spec.get("ignore", [])]
    base = [c for c in cols if "__" not in c]  # compare the cleaned version of a column where there is one
    N = pd.DataFrame({c: tidy(df[c + "__clean"] if c + "__clean" in df.columns else df[c], missing) for c in base})
    key = [c for c in spec.get("key", []) if c in N.columns]
    if len(key) != len(spec.get("key", [])):
        stop(f"{t}: key column not found: {sorted(set(spec['key']) - set(key))}")
    K = joined(N, key) if key else pd.Series("", index=df.index)

    def add(tier, rows, kind, differs, reason):
        """One review line per row. A group is named by its first row, so the name outlives other groups being settled."""
        group = f"T{tier}-{df['_row'][list(rows)[0]]}"
        review.extend(dict(table=t, tier=tier, group=group, _row=r, rows_in_group=len(rows), kind=kind, differs_in=" ".join(differs), reason=reason)
                      for r in df["_row"][rows])

    # Tier 1: identical as stored. Removable only with a filled key: without one, identical rows may be real.
    first = df.groupby(cols, sort=False)["_row"].transform("first")
    later = df.duplicated(cols, keep="first")
    remove = dict(zip(df["_row"][later & (K != "")], first[later & (K != "")]))
    loose = df[df.duplicated(cols, keep=False) & (K == "")]
    for _, g in loose.groupby(cols, sort=False):
        add(1, g.index, "identical-no-key", [], "identical rows with no key: a person says whether one row is one thing")
    for _, g in df[df.duplicated(cols, keep=False) & (K != "")].groupby(cols, sort=False):   # listed, so that every row sharing a key is here
        add(1, g.index, "exact-copy", [], "identical rows with a filled key: exact copies of the first, which is the one kept")

    # Tier 2: same key among the rows that stay.
    stay = ~df["_row"].isin(remove) & (K != "") & K.duplicated(keep=False)
    for _, g in N[stay].groupby(K[stay], sort=False):
        if len(g) < 2:  # its other rows were exact copies
            continue
        distinct = {c: set(g[c]) - {""} for c in base}
        clash = [c for c in base if len(distinct[c]) > 1]
        gaps = [c for c in base if len(distinct[c]) == 1 and (g[c] == "").any()]
        raw = [c for c in cols if df.loc[g.index, c].nunique() > 1]
        kind, differs = ("conflict", clash) if clash else ("complementary", gaps) if gaps else ("format-only", raw)
        add(2, g.index, kind, differs, {"conflict": "same key, different values: check the source", "complementary":
            "same key, one row fills the other's blanks", "format-only": "same key, same values once tidied: clean, then run again"}[kind])

    # Tier 3: different keys, same entity fields. Union the matching pairs inside each block.
    ent = spec.get("entity") or {}
    same, near, sim = ent.get("same", []), ent.get("near", []), float(ent.get("min_similarity", 0.9))
    if same:
        if [c for c in same + near if c not in N.columns]:
            stop(f"{t}: entity column not found: {[c for c in same + near if c not in N.columns]}")
        B = joined(N, same)
        live = ~df["_row"].isin(remove) & (B != "") & ~df.index.isin(loose.index)
        lines = []
        for _, g in N[live].groupby(B[live], sort=False):
            if len(g) < 2 or len(g) > 200:
                stops += [f"{t}: a block of {len(g)} rows shares the entity fields; skipped as too weak"] if len(g) > 200 else []
                continue
            parent = {i: i for i in g.index}
            root = lambda i: i if parent[i] == i else root(parent[i])
            for x, i in enumerate(g.index):
                for j in g.index[x + 1:]:
                    if (K[i] == "" or K[i] != K[j]) and all(g.at[i, c] and g.at[j, c] and difflib.SequenceMatcher(
                            None, g.at[i, c], g.at[j, c]).ratio() >= sim for c in near):
                        parent[root(j)] = root(i)
            for members in pd.Series(g.index, index=[root(i) for i in g.index]).groupby(level=0, sort=False):
                rows = list(members[1])
                if len(rows) > 1:
                    typo = any(K[a] and K[b] and K[a] != K[b] and difflib.SequenceMatcher(None, K[a], K[b]).ratio() >= 0.8 for a in rows for b in rows)
                    lines.append((3, rows, "likely-same", [c for c in base if N.loc[rows, c].nunique() > 1],
                                  "different keys; same " + ", ".join(same) + ("; near-equal " + ", ".join(near) if near else "") + ("; the keys are nearly equal" if typo else "")))
        if 100 * sum(len(x[1]) for x in lines) > limit * len(df):
            stops.append(f"{t}: tier 3 would list {sum(len(x[1]) for x in lines)} of {len(df)} rows: the entity fields are too weak; nothing listed")
        else:
            for x in lines:
                add(*x)
    return remove, review, stops


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="a folder of CSV tables, or one CSV")
    ap.add_argument("--out", required=True, help="folder for the tables without their exact copies")
    ap.add_argument("--config", default="config/find-duplicates.json")
    ap.add_argument("--reports", default="outputs/find-duplicates")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true", help="review.csv only: no table, no side file, no log")
    a = ap.parse_args()
    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        stop(f"cannot read the config at {a.config}: {e}")
    if not a.check and not confirmed(cfg):
        stop('the config is not confirmed. Run with --check, show the result, and let a person set "confirmed": true and their name in confirmed_by.')
    data, out, rep = read_tables(a.src), safe_out(a.out, make=not a.check), safe_out(a.reports)
    missing = [str(m).strip().casefold() for m in cfg.get("missing", MISSING)]
    review, changes, issues, stops, lines = [], [], [], [], []
    for t, spec in cfg.get("tables", {}).items():
        if t not in data:
            stop(f"table '{t}' is in the config but not in {a.src}")
        df = data[t]
        if df["_row"].duplicated().any():
            stop(f"{t}: _row is not unique, so a removal could not be undone")
        remove, rev, st = find(t, df, spec, missing, float(cfg.get("max_review_pct", 5)))
        share = 100 * len(remove) / max(len(df), 1)
        if share > float(cfg.get("max_remove_pct", 5)):
            st.append(f"{t}: {len(remove)} of {len(df)} rows ({share:.1f}%) are exact copies, over the limit of {cfg.get('max_remove_pct', 5)}%: nothing removed")
            remove = {} if not a.check else remove
        review += rev
        stops += st
        kept, gone = df[~df["_row"].isin(remove)], df[df["_row"].isin(remove)]
        changes += [dict(table=t, _row=r, column="(row)", old="present", new=f"removed: exact copy of {k}", rule="exact-copy") for r, k in remove.items()]
        sev = {"conflict": "major", "identical-no-key": "major"}
        issues += [dict(table=t, _row=r["_row"], column=r["differs_in"], issue=f"tier {r['tier']} {r['kind']} in group {r['group']}: {r['reason']}",
                        severity=sev.get(r["kind"], "minor"), suggestion="a person decides which row stands; nothing was changed")
                   for r in rev if r["kind"] != "exact-copy"]   # an exact copy is a removal in logs/changes.csv, not an open issue
        issues += [dict(table=t, _row="", column="", issue=s, severity="blocker", suggestion="a person changes the config or the limit") for s in st]
        if not a.check:
            side = safe_out(out / "_removed")
            kept.to_csv(out / f"{t}.csv", index=False)
            gone.assign(kept_row=gone["_row"].map(remove)).to_csv(side / f"{t}.csv", index=False)
            back = pd.concat([pd.read_csv(out / f"{t}.csv", dtype=str, keep_default_na=False),
                              pd.read_csv(side / f"{t}.csv", dtype=str, keep_default_na=False).drop(columns="kept_row")])
            if not back.set_index("_row").loc[df["_row"]].equals(df.set_index("_row")):
                stop(f"{t}: kept rows plus removed rows do not rebuild the input")
        groups = lambda tier, kind=None: len({r["group"] for r in rev if r["tier"] == tier and kind in (None, r["kind"])})
        lines.append(f"{t}: rows in {len(df)}, exact copies {'found' if a.check else 'removed'} {len(remove)}, rows out {len(kept)}; "
                     f"tier 2 keys {groups(2)} (conflict {groups(2, 'conflict')}, complementary {groups(2, 'complementary')}, format-only {groups(2, 'format-only')}); "
                     f"tier 3 groups {groups(3)}; identical without a key {groups(1, 'identical-no-key')} groups")
    pd.DataFrame(review, columns=REVIEW).to_csv(rep / "review.csv", index=False)
    if not a.check:
        write_log(Path(a.logs) / "changes.csv", CHANGES, changes, list(cfg.get("tables", {})))
        write_log(Path(a.logs) / "issues.csv", ISSUES, issues, list(cfg.get("tables", {})))
        lines.append(f"tables copied through unchanged: {pass_through(a.src, out, cfg.get('tables', {}))}")
    for s in stops:
        print("LIMIT:", s)
    print(f"mode: {'check (review list only)' if a.check else 'apply (kept rows plus removed rows rebuild the input)'}")
    print("\n".join(lines))
    sys.exit(1 if stops else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        stop(f"a config or table is not in the expected form ({type(e).__name__}: {e})")
