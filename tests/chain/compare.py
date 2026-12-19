"""Shows that two runs of a chain test agree: the same files, and the same bytes once what must differ is masked.

  python3 tests/chain/compare.py <work folder of one run> <work folder of another>

Compares project/ and wiki/ of the two work folders. What must differ between runs and is masked: clock times, the
pseudonyms and the hashes that follow from each project's own random key, byte counts of files that hold them, and
the work folder's own path. Workbooks, Parquet files and the key itself are counted as expected to differ.
Prints counts and file names only. Exit 0 if nothing else differs, 1 otherwise.
"""
import pathlib, re, sys

a, b = (pathlib.Path(p).resolve() for p in sys.argv[1:3])
MASK = [(re.compile(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)?"), b"<when>"), (re.compile(rb"person-[0-9a-f]{16}"), b"<pseudonym>"),
        (re.compile(rb"\b[0-9a-f]{64}\b"), b"<sha256>"), (re.compile(rb"\b[0-9a-f]{16}\b"), b"<sha256 start>"), (re.compile(rb'"bytes": \d+'), b'"bytes": <n>')]


def files(root):
    return {p.relative_to(root).as_posix() for sub in ("project", "wiki") for p in (root / sub).rglob("*") if p.is_file()}


def masked(data, root):
    data = data.replace(str(root).encode(), b"<work>")
    for rx, to in MASK: data = rx.sub(to, data)
    return data


fa, fb = files(a), files(b)
only, same, after, expected, diff = sorted(fa ^ fb), 0, [], [], []
for f in sorted(fa & fb):
    x, y = (a / f).read_bytes(), (b / f).read_bytes()
    if x == y: same += 1
    elif f.endswith((".xlsx", ".parquet")) or f.endswith("private/pseudonym.key"): expected.append(f)
    elif masked(x, a) == masked(y, b): after.append(f)
    else: diff.append(f)
print(f"{len(fa & fb)} files in both: {same} identical, {len(after)} identical once times, pseudonyms, hashes and paths are masked, "
      f"{len(expected)} binary or key (expected to differ), {len(diff)} DIFFERENT, {len(only)} in one run only")
for f in diff: print("  DIFFERENT:", f)
for f in only: print("  ONE ONLY:", f)
sys.exit(1 if diff or only else 0)
