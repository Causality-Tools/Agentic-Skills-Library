"""The log contract of CONVENTIONS.md, checked after every stage of a chain test.

  python logcheck.py <project> <state file> <skill[,skill...]>

logs/changes.csv and logs/issues.csv each keep one header with the exact columns, Unix line ends, a full UTC `when`
on every line, and the same number of cells on every line. Since the last call, no skill's row count has fallen and
no line of another skill has changed, moved or gone, except: a skill named in the third argument may replace its own
lines (a rerun does), and `person` there means a person edited the status cell of some lines. Counts only are printed.
The state file holds the lines seen last time; it lives in the work folder, never in the project. Exit 1 on any fault.
"""
import collections, csv, io, json, pathlib, re, sys

HEAD = {"changes.csv": "when,skill,table,_row,column,old,new,rule", "issues.csv": "when,skill,table,_row,column,issue,severity,suggestion,status"}
WHEN = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
proj, state_p, ran = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), set(sys.argv[3].split(","))
prev = json.loads(state_p.read_text(encoding="utf-8")) if state_p.is_file() else {}
now, bad = {}, 0
for name, head in HEAD.items():
    f = proj / "logs" / name
    if not f.is_file():
        if name in prev: print(f"  LOGFAULT {name}: the file is gone"); bad += 1
        continue
    raw = f.read_bytes().decode("utf-8"); lines = raw.split("\n")
    rows = [r for r in csv.reader(io.StringIO(raw, newline=""))]
    body = [r for r in rows[1:] if r]
    width = len(head.split(","))
    faults = []
    if lines[0] != head: faults.append("the header is not the columns of CONVENTIONS")
    if sum(l.startswith("when,skill") for l in lines) != 1: faults.append("more than one header")
    if "\r" in raw: faults.append("carriage returns")
    if not raw.endswith("\n"): faults.append("no final newline")
    if any(len(r) != width for r in body): faults.append("lines with the wrong number of cells")
    if any(not WHEN.fullmatch(r[0]) for r in body): faults.append("a `when` that is not a full UTC time")
    counts = collections.Counter(r[1] if len(r) > 1 else "" for r in body)
    old = prev.get(name, {})
    for k, v in old.get("counts", {}).items():
        if counts.get(k, 0) < v:
            if k in ran: print(f"  note {name}: {k} replaced its own lines, {v} -> {counts.get(k, 0)}")
            else: faults.append(f"lines of {k} fell {v} -> {counts.get(k, 0)}")
    cut = (lambda r: r[:-1]) if "person" in ran and name == "issues.csv" else (lambda r: r)   # a person changes status only
    keep = [cut(r) for r in old.get("rows", []) if r[1] not in ran]
    here = [cut(r) for r in body if len(r) > 1 and r[1] not in ran]
    seen = set(map(tuple, keep))
    if [r for r in keep if tuple(r) not in set(map(tuple, here))]: faults.append("another skill's lines were changed or are gone")
    elif keep != [r for r in here if tuple(r) in seen][:len(keep)] and len(seen) == len(keep): faults.append("another skill's lines were reordered")
    now[name] = {"counts": dict(counts), "rows": body}
    bad += len(faults)
    print(f"  log {name}: {'ok' if not faults else 'LOGFAULT ' + '; '.join(faults)} {dict(counts)}")
state_p.write_text(json.dumps(now), encoding="utf-8")
sys.exit(1 if bad else 0)
