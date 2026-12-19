"""Copies a config into the test project under the column names of the data in front of it.

  python columns.py <config in tests/chain/configs> <config in the project> [old=new ...]

The configs are written for the columns of plain intake output (occurred, logged, finished, group). On the
preparation chain's output those are occurred_on__clean, logged_on__clean, finished_on__clean and team, so every
key or text value that is exactly an old name is written as the new one. With no pair it is a plain copy.
"""
import json, pathlib, sys

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
names = dict(p.split("=", 1) for p in sys.argv[3:])


def rename(v):
    if isinstance(v, dict): return {names.get(k, k): rename(x) for k, x in v.items()}
    if isinstance(v, list): return [rename(x) for x in v]
    return names.get(v, v) if isinstance(v, str) else v


dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(json.dumps(rename(json.loads(src.read_text(encoding="utf-8"))), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
