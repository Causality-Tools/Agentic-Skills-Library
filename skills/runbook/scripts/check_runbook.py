#!/usr/bin/env python3
"""Checks one runbook, or every .md runbook in a folder, against the template. Reads only; runs nothing.

    python scripts/check_runbook.py --in operations/runbooks[/<task>.md] [--roles operations/roles.txt]
                                    [--trials private/runbook-trials.csv] [--approvals private/runbook-approvals.csv]

--roles   the project's roles, one per line. Each "Escalate to:" must name one. Without it, a target that has no
          role word in it is reported as looking like a person's name.
--trials  runbook,tried_on,tried_by,author,result,words. A runbook marked ready needs a row with its file name,
          result "passed" and tried_by different from author.
--approvals  runbook,approved_on,approved_by,role,words. A runbook marked ready also needs a row with its file
          name, a yyyy-mm-dd date, the approver's name and their words. A tried_by or approved_by with
          stand-in or test as a whole word (any case), or an author written STAND-IN or TEST, is refused.

Checks: the six sections in order; Status draft or ready; steps numbered 1, 2, 3 ...; each step has a command
block (or a "Manual:" line), a non-empty "Expect:" that is not a GAP, and an "If not:"; a command that matches a
destructive or state-changing pattern (pause, activate, switch, stop ...) has a "Check first:" line, not a GAP,
before it in the same step (the pattern list is not complete); "Check it worked" and
"Undo" say something real; GAP: lines are counted. Standard library only. Exit 0 no blockers, 1 blockers found,
2 could not run. Writes nothing; running twice gives the same result.
"""
import argparse, csv, re, sys
from pathlib import Path

SECTIONS = ["When to use", "Before you start", "Steps", "Check it worked", "Undo", "Stop and escalate"]
DESTRUCTIVE = re.compile(
    r"\brm\s+-\w*[rf]|\b(drop|truncate)\s+(table|database|schema)\b|\bdelete\s+from\b|\bkubectl\s+(delete|drain|scale)\b"
    r"|\bterraform\s+destroy\b|--force\b|--purge\b|\bmkfs\b|\bdd\s+if=|\b(reboot|shutdown)\b|\bsystemctl\s+(stop|restart)\b"
    r"|\bdocker\s+(rm|rmi|system\s+prune)\b|\bgit\s+(push\s+-f|reset\s+--hard|clean\s+-\w*f)|\b(az|aws|gcloud)\b.*\b(delete|rm|remove)\b"
    r"|\bredis-cli\b.*\bflush(all|db)\b|\bdropdb\b|\bUPDATE\s+\w+\s+SET\b"
    r"|\s(pause|activate|deactivate|switch|switchover|failover|promote|demote|disable|stop|retire|revoke|purge|flush"
    r"|cordon|drain|scale|rollback|migrate|truncate|delete|remove|destroy|kill)\b", re.I)
ROLE_WORDS = re.compile(r"\b(engineer|lead|manager|owner|on-call|on call|team|desk|admin\w*|duty|officer|support|operator"
                        r"|architect|director|head|analyst|developer|specialist|rota|controller|responder|commander)\b", re.I)
EMPTY = re.compile(r"^\s*(-\s*)?(none|n/?a|tbd|todo|tbc|-|\.\.\.)?\.?\s*$", re.I)
TRIALS = ["runbook", "tried_on", "tried_by", "author", "result", "words"]
APPROVALS = ["runbook", "approved_on", "approved_by", "role", "words"]
STANDIN = re.compile(r"(?<![\w-])(STAND-IN|TEST)(?![\w-])")
NAME_STANDIN = re.compile(r"(?<![\w-])(stand-in|test)(?![\w-])", re.I)  # in a name, any case
GAP = re.compile(r"^\W*GAP:", re.I)


def stop(message): print(f"could not run: {message}", file=sys.stderr); sys.exit(2)


def sections(text):
    """Returns [(title, body)] for each '## ' heading, outside code blocks."""
    out, title, body, fence = [], None, [], False
    for line in text.splitlines():
        if line.startswith("```"): fence = not fence
        if not fence and line.startswith("## "):
            if title is not None: out.append((title, "\n".join(body)))
            title, body = line[3:].strip(), []
        elif title is not None: body.append(line)
    if title is not None: out.append((title, "\n".join(body)))
    return out


def steps(body):
    """Splits the Steps section into [(number text, title, lines)] at '### ' headings outside code blocks."""
    out, fence = [], False
    for line in body.splitlines():
        if line.startswith("```"): fence = not fence
        m = None if fence else re.match(r"^###\s+(\S+?)\.?\s+(.*)$", line)
        if m: out.append((m.group(1), m.group(2), []))
        elif out: out[-1][2].append(line)
    return out


def check_steps(body, add):
    found = steps(body)
    if not found: add("blocker", "Steps", "no numbered steps ('### 1. ...')"); return
    for i, (num, title, lines) in enumerate(found, 1):
        w = f"step {num}"
        if num != str(i): add("major", w, f"numbered '{num}', expected {i}")
        text, fence, checked, has_cmd, flagged = "\n".join(lines), False, False, False, False
        for line in lines:
            if line.startswith("```"): fence = not fence; continue
            if not fence and line.strip().startswith("Check first:"):
                said = line.split(":", 1)[1].strip()
                if len(said) > 3 and not GAP.match(said): checked = True
            if fence:
                has_cmd = has_cmd or bool(line.strip())
                if DESTRUCTIVE.search(line) and not checked and not flagged:
                    flagged = True
                    add("blocker", w, f"a destructive or state-changing command with no 'Check first:' before it: {line.strip()[:60]}")
        if not has_cmd and not re.search(r"^Manual:\s*\S", text, re.M): add("blocker", w, "no command block and no 'Manual:' line")
        m = re.search(r"^Expect:[ \t]*(.*)$", text, re.M)
        if not m or len(m.group(1).strip(" .<>")) < 3: add("blocker", w, "no expected output ('Expect: ...')")
        elif GAP.match(m.group(1)): add("major", w, "the expected output is a GAP: ask the person")
        if not re.search(r"^If not:\s*\S", text, re.M): add("major", w, "no 'If not:' saying what to do when it fails")


def check_escalation(body, roles, add):
    targets = re.findall(r"Escalate to:\s*([^,.;\n]+)", body)
    if not targets: add("blocker", "Stop and escalate", "no 'Escalate to: <role>' line")
    if not re.search(r"\d", body): add("major", "Stop and escalate", "no stop condition carries a number")
    for t in targets:
        t = re.sub(r"\s+(through|via|on|by)\s+.*$", "", t.strip(), flags=re.I).strip()
        if GAP.match(t): add("blocker", "Stop and escalate", "an escalation role is a GAP: waiting for the person"); continue
        if roles is not None:
            if t.lower() not in roles: add("blocker", "Stop and escalate", f"'{t}' is not a role in the roles file")
        elif not ROLE_WORDS.search(t): add("blocker", "Stop and escalate", f"'{t}' looks like a person, not a role")


def check_one(path, roles, trials, approvals):
    found, text = [], path.read_text(encoding="utf-8")
    add = lambda sev, where, what: found.append((sev, where, what))
    parts = sections(text)
    titles = [t for t, _ in parts]
    at = -1
    for s in SECTIONS:
        if s not in titles: add("blocker", "page", f"no '## {s}' section"); continue
        if titles.index(s) < at: add("major", "page", f"'## {s}' is out of order")
        at = max(at, titles.index(s))
    body = dict(parts)
    m = re.search(r"\*\*Status:\*\*\s*(\w+)", text)
    status = m.group(1).lower() if m else ""
    if status not in ("draft", "ready"): add("blocker", "page", "no '**Status:** draft' or 'ready' line")
    if "Steps" in body: check_steps(body["Steps"], add)
    for s in ("Check it worked", "Undo"):
        if s in body and EMPTY.match(re.sub(r"<!--.*?-->", "", body[s], flags=re.S)):
            add("blocker", s, "says nothing: write it, or 'cannot be undone' and what to do instead")
    if "Stop and escalate" in body: check_escalation(body["Stop and escalate"], roles, add)
    gaps = len(re.findall(r"\bGAP:", text))
    if gaps: add("major", "page", f"{gaps} GAP line(s) still open")
    mine = lambda rows: [r for r in rows if r["runbook"] in (path.name, path.stem)]
    for r in mine(trials):
        if NAME_STANDIN.search(r["tried_by"]) or STANDIN.search(r["author"]): add("blocker", "trials", f"a trial by '{r['tried_by']}' for '{r['author']}' names a stand-in, not a person")
    for r in mine(approvals):
        if NAME_STANDIN.search(r["approved_by"]): add("blocker", "approvals", f"approved_by '{r['approved_by']}' is a stand-in, not a person")
    if status == "ready":
        ok = [r for r in mine(trials) if r["result"].lower() == "passed" and not (NAME_STANDIN.search(r["tried_by"]) or STANDIN.search(r["author"]))
              and r["tried_by"].strip().lower() not in ("", r["author"].strip().lower())]
        if not ok: add("blocker", "page", "marked ready with no passed trial by someone other than the author")
        yes = [r for r in mine(approvals) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["approved_on"]) and r["approved_by"]
               and r["words"] and not NAME_STANDIN.search(r["approved_by"])]
        if not yes: add("blocker", "page", "marked ready with no approval recorded (name, date and words)")
        if gaps: add("blocker", "page", "marked ready with GAP lines open")
    return found


def read_record(path, columns):
    """A private record (trials or approvals); a path that is not there yet reads as empty."""
    if not path or not Path(path).is_file(): return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        if r.fieldnames != columns: stop(f"{path} must have exactly these columns: {','.join(columns)}")
        return [{k: (v or "").strip() for k, v in row.items()} for row in r]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="path", required=True)
    ap.add_argument("--roles")
    ap.add_argument("--trials")
    ap.add_argument("--approvals")
    a = ap.parse_args()
    target = Path(a.path)
    if target.is_dir(): files = sorted(target.glob("*.md"))
    elif target.is_file(): files = [target]
    else: stop(f"{target} is not there")
    if not files: stop(f"no .md runbooks in {target}")
    roles = None
    if a.roles:
        p = Path(a.roles)
        if not p.is_file(): stop(f"{p} is not there")
        roles = {l.strip().lower() for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
    trials, approvals = read_record(a.trials, TRIALS), read_record(a.approvals, APPROVALS)
    blockers = total = 0
    for f in files:
        found = check_one(f, roles, trials, approvals)
        for sev, where, what in found: print(f"{sev}: {f.name}: {where}: {what}")
        total += len(found); blockers += sum(1 for x in found if x[0] == "blocker")
    print(f"{len(files)} runbooks, {total} findings, {blockers} blockers")
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
