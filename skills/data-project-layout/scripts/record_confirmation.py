#!/usr/bin/env python3
"""Records a yes that a person gave in words: sets "confirmed": true in one config, with their words, name and the day.

    python scripts/record_confirmation.py --config config/<skill>.json --by "<name>" --words "<their exact words>"
                                          [--on YYYY-MM-DD] [--logs logs] [--check]

--config  the config the person was shown and said yes to. It must already hold a "confirmed" key
--by      the person's own name or initials, as they give it
--words   what they said, word for word. Never written for them, never shortened to "yes"
--on      the day they said it, if that is not today
--logs    the folder of decisions.md (default: logs)
--check   change nothing: say what would be recorded

It writes "confirmed": true and, beside it, "confirmed_by", "confirmed_on", "confirmed_words" and "confirmed_how",
and adds one line to logs/decisions.md. It changes no other key of the config and proves that by reading the file
back. It refuses, and confirms nothing, when the name or the words are empty: a yes is never inferred. It cannot
tell whether the words are a yes; whoever runs it must be sure they are, for this config as it now stands.
Exit 0 done (or already recorded), 2 could not run.
"""
import argparse, json, re, sys
from datetime import date, datetime, timezone
from pathlib import Path

HOW = "said in words, recorded for them"
MINE = ("confirmed_by", "confirmed_on", "confirmed_words", "confirmed_how")


def stop(message):
    print(f"could not run: {message} Nothing was confirmed.", file=sys.stderr)
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--by", default="")
    ap.add_argument("--words", default="")
    ap.add_argument("--on", default="")
    ap.add_argument("--logs", default="logs")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    path, who, words = Path(a.config), a.by.strip(), a.words.strip()
    if "/data/raw/" in path.resolve().as_posix():
        stop("the config is inside data/raw/, which is never written to.")
    try:
        text = path.read_text(encoding="utf-8")
        old = json.loads(text)
    except (OSError, ValueError) as e:
        stop(f"cannot read {path} as JSON ({e}).")
    if not isinstance(old, dict) or "confirmed" not in old:
        stop(f'{path} has no "confirmed" key: it is not a config that a person confirms.')
    if re.search(r"(?<![\w-])(?:stand[- ]?in|test)(?![\w-])", who, re.I):
        stop('--by is a test or stand-in. Only the person who said yes is recorded.')
    if not who:
        stop('say who confirmed: --by "<their name or initials>".')
    if not words:
        stop('--words is empty. Quote what the person said, word for word; a yes is never inferred.')
    try:
        on = date.fromisoformat(a.on).isoformat() if a.on else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    except ValueError:
        stop(f"--on is the day the person said it, as YYYY-MM-DD; got {a.on!r}.")
    record = dict(zip(MINE, (who, on, words, HOW)))
    if old.get("confirmed") is True and all(old.get(k) == v for k, v in record.items()):
        print(f"{path}: already confirmed by {who} on {on}; nothing changed")
        return
    new = {}
    for k, v in old.items():                                # the same keys in the same order, the record beside the flag
        if k not in MINE:
            new[k] = True if k == "confirmed" else v
        if k == "confirmed":
            new.update(record)
    flag = re.compile(r'"confirmed"\s*:\s*(false|true)')
    lead = re.search(r'\n([ \t]*)"confirmed"', text)
    beside = "".join(f',\n{lead.group(1) if lead else " "}{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in record.items())
    out = flag.sub(lambda m: '"confirmed": true' + beside, text) if len(flag.findall(text)) == 1 and not any(k in old for k in MINE) else ""
    try:
        kept = json.loads(out) == new                       # the file as it was, but for the flag and the record
    except ValueError:
        kept = False
    if not kept:
        out = json.dumps(new, indent=1, ensure_ascii=False) + "\n"
    rest = lambda d: {k: v for k, v in d.items() if k != "confirmed" and k not in MINE}
    if rest(json.loads(out)) != rest(old):
        stop("the config would not read back the same.")
    line = f'- {on} | decision | {path.as_posix()} confirmed: "{" ".join(words.replace("|", "/").split())}" | decided by {who.replace("|", "/")}\n'
    if a.check:
        print(f"check only, nothing written: {path} would be confirmed by {who} on {on}, {len(words)} characters of their words recorded")
        return
    path.write_text(out, encoding="utf-8")
    logs = Path(a.logs)
    logs.mkdir(parents=True, exist_ok=True)
    with open(logs / "decisions.md", "a", encoding="utf-8") as f:
        f.write(line)
    print(f"{path}: confirmed by {who} on {on}; their words ({len(words)} characters) are recorded beside the flag and in {logs.as_posix()}/decisions.md")


if __name__ == "__main__":
    main()
