"""The test, playing the person: accepts the repeated-key blockers (6 identifiers entered twice with different values)
so that the run can go on. Changes only the status cell of those lines, as a person would in a spreadsheet.

  python person_accepts.py <project> <date> <who>
"""
import pathlib, sys

proj, day, who = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
p = proj / "logs/issues.csv"
out, n = [], 0
for line in p.read_text(encoding="utf-8").split("\n"):
    cells = line.split(",")
    if len(cells) > 6 and cells[1] in ("data-validate", "data-model") and cells[4] == "request_id" and ",blocker," in line and line.endswith(",open"):
        line = line[:-len("open")] + "accepted"; n += 1
    out.append(line)
p.write_text("\n".join(out), encoding="utf-8")
with open(proj / "logs/decisions.md", "a", encoding="utf-8") as f:
    f.write(f"- {day} | decision | 6 request identifiers are each on two rows with different values; both rows are kept and the findings "
            f"accepted until the source is checked | decided by {who}\n")
print(f"accepted {n} lines")
