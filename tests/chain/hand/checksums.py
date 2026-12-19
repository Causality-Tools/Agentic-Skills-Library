"""Checks a checksum list as `shasum -a 256 -c` would, with the standard library only: every line's file has that SHA-256."""
import hashlib, pathlib, sys

lst = pathlib.Path(sys.argv[1]); bad = n = 0
for line in lst.read_text(encoding="utf-8").splitlines():
    if not line.strip(): continue
    want, name = line.split(None, 1); n += 1
    f = lst.parent / name.lstrip("*")
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != want: bad += 1; print(f"NOT OK: {name}")
print(f"checksum lines {n}, not OK {bad}")
sys.exit(1 if bad or not n else 0)
