"""publish-to-wiki's word list: every name, email and phone in the raw requests, kept in private/. Run from the project folder."""
import csv, pathlib

rows = list(csv.DictReader(open("data/raw/requests.csv", encoding="utf-8")))
words = sorted({r[c].strip() for r in rows for c in ("requester_name", "requester_email", "phone") if r[c].strip()})
pathlib.Path("private").mkdir(exist_ok=True)
pathlib.Path("private/wordlist.txt").write_text("\n".join(words) + "\n", encoding="utf-8")
print(f"words {len(words)}")
