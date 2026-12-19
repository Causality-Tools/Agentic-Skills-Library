#!/usr/bin/env python3
"""disclosure-check: lay a long table of counts out as the two-way table disclosure_check.py reads.

  python scripts/count_table.py --in outputs/summarise-data/summary.csv --rows region --cols channel --value numerator \
      --where measure=orders --where group_by=region+channel --out data/work/disclosure-check/orders_by_region_channel.csv [--check]

--in is a table with one row per combination (summarise-data's summary.csv, or any table of counts).
--rows and --cols name the two label columns, --value the column holding the count. --where keeps the rows where
a column equals a value; give it once per condition. A combination with no row is written as 0.
Writes one CSV: first column the row labels, one column per category, whole numbers, no totals. It is a draft,
not for release, so it refuses to write inside outputs/ or data/raw/. --check prints the counts and writes
nothing. Exit 0 done, 2 could not run.
"""
import argparse, pathlib, sys

try:
    import pandas as pd
except ImportError as e:
    print(f"disclosure-check could not run: {e.name} is not installed"); sys.exit(2)


def stop(msg):
    print(f"could not run: {msg}"); sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description="Lay a long table of counts out as a two-way count table.")
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--rows", required=True); ap.add_argument("--cols", required=True); ap.add_argument("--value", required=True)
    ap.add_argument("--where", action="append", default=[]); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out); where = out.resolve().as_posix()
    if "/data/raw/" in where or "/outputs/" in where: stop("--out is inside data/raw/ or outputs/: a draft count table goes in data/work/disclosure-check/")
    try: df = pd.read_csv(a.src, dtype=str, keep_default_na=False)
    except (OSError, ValueError) as e: stop(f"table not readable ({e})")
    for cond in a.where:
        col, _, val = cond.partition("=")
        if col not in df.columns: stop(f"--where column {col} is not in the table")
        df = df[df[col] == val]
    for col in (a.rows, a.cols, a.value):
        if col not in df.columns: stop(f"column {col} is not in the table")
    df = df[(df[a.rows] != "") & (df[a.cols] != "")]                       # a blank label is a total over that column, not a cell
    if df.empty: stop("no rows left: check --where and the two label columns")
    if df.duplicated([a.rows, a.cols]).any(): stop("a combination appears more than once: add a --where so each cell has one row")
    num = pd.to_numeric(df[a.value], errors="coerce")
    if num.isna().any() or (num < 0).any() or (num != num.round()).any(): stop(f"column {a.value} must hold whole numbers, 0 or more")
    wide = df.assign(_n=num.astype(int)).pivot(index=a.rows, columns=a.cols, values="_n")
    empty = int(wide.isna().sum().sum()); wide = wide.fillna(0).astype(int)
    print(f"rows kept {len(df)}; table {wide.shape[0]} rows by {wide.shape[1]} columns; combinations with no row, written as 0: {empty}; "
          f"smallest count {int(wide.to_numpy().min())}; total {int(wide.to_numpy().sum())}")
    if a.check:
        print("CHECK ONLY, nothing written"); sys.exit(0)
    out.parent.mkdir(parents=True, exist_ok=True)
    wide.rename_axis(columns=None).reset_index().to_csv(out, index=False)
    print(f"DONE: wrote {out.name}")


if __name__ == "__main__":
    main()
