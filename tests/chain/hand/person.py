"""Plays the person for a chain test: sets keys in a JSON config of the test project, and nowhere else.

  python person.py <config file> key=value [a.b=value ...]      a value is read as JSON where it parses, else as text
"""
import json, sys, pathlib
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text(encoding="utf-8"))
for kv in sys.argv[2:]:
    k, v = kv.split("=", 1); cur = d; ks = k.split(".")
    for x in ks[:-1]: cur = cur[x]
    try: v = json.loads(v)
    except ValueError: pass
    cur[ks[-1]] = v
p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
