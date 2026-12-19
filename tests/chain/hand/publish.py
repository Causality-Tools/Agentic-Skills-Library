"""publish-to-wiki, written for this project: puts the checked report on the stand-in wiki the way its pages do.

  python scripts/publish.py --wiki <clone> --report outputs/data-report/<date>/report.md --page Events-Report-<date> --published <date>
"""
import argparse, pathlib, re, shutil

ap = argparse.ArgumentParser()
for k in ("wiki", "report", "page", "published"): ap.add_argument("--" + k, required=True)
a = ap.parse_args()
wiki, report = pathlib.Path(a.wiki), pathlib.Path(a.report)
text = report.read_text(encoding="utf-8")
data_to = re.search(r"\*\*Data to:\*\* (\d{4}-\d\d-\d\d)", text).group(1)
lines = text.split("\n")
status = f"**Status:** Draft · data to {data_to} · published {a.published} · source report `{report.name}` of the data-report issue {data_to}"
lines = [lines[0], "", status] + [l for l in lines[1:] if not l.startswith("**Data to:**")]
img = wiki / "images" / a.page; img.mkdir(parents=True, exist_ok=True)
def bring(m):
    src = report.parent / m.group(2); shutil.copyfile(src, img / src.name)
    return f"![{m.group(1)}](images/{a.page}/{src.name})"
body = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", bring, "\n".join(lines))
body = body.replace("File paths start from this report's folder.", "The tables are kept with the report in the project, not on this wiki.")
(wiki / f"{a.page}.md").write_text(body, encoding="utf-8")
side = wiki / "_Sidebar.md"; s = side.read_text(encoding="utf-8"); entry = f"  - [{a.page.replace('-', ' ')}]({a.page})"
if entry not in s:
    side.write_text(s.replace("- [Reports](Reports)\n", "- [Reports](Reports)\n" + entry + "\n"), encoding="utf-8")
print(f"page {a.page}.md written, images {len(list(img.iterdir()))}, sidebar lines {len(side.read_text(encoding='utf-8').splitlines())}")
