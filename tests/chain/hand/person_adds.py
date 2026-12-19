"""Plays the person for a chain test: adds one value to a list in a JSON config of the test project, and nowhere else.

  python person_adds.py <config file> <key> <value>      for example: config/forecast.json accept no-method-beats-baseline

Used where a stop rule fires by design on the fixture: the test reads the STOP line, then accepts the rule by name.
"""
import json, pathlib, sys
p, key, value = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
d = json.loads(p.read_text(encoding="utf-8"))
d[key] = sorted(set(d.get(key) or []) | {value})
p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
