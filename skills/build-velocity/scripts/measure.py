#!/usr/bin/env python3
"""Says where the hours of a build went, and keeps the pace on a page. Prints totals only: never a word of a commit or a session.

    git log --reverse --no-merges --numstat --format='@%ct %h %s' | python3 -I scripts/measure.py --commits -
                                        ... --commits - --record <Velocity.md> --left 40 --found 0      its one write: a row on the page
    git log --reverse --numstat --format='@%ct %h [%p] %s' <joined branch> | python3 -I scripts/measure.py --commits - --together
                                        several groups building at once; --record goes with it too
    python3 -I scripts/measure.py --session <session>.jsonl [...]

--commits   a story is a commit whose title starts with a number such as T-0103. --story '<pattern>' changes that.
            A bug's or a decision's number (BUG, TD, ADR, CVE) is none, and a story named again, as when it is mended, counts once.
            --backlog <wiki folder> counts only the stories on that backlog, which is surest. Its minutes are those since the story before, so work committed between two stories counts in the second. A story
            with a gap of over --pause minutes in it (default 120) had a break, and is not timed. --tests '<pattern>' says
            which files are tests. Hours left are worked out from the last 20 stories: five are too few for that.
--together  when several groups build at once, the minutes between two commits say nothing about one story. So it counts the stories
            joined, each once, however many a title starts with, and the minutes of work that went by for each. Middle and average
            are both that figure, and longest is the longest time with no story finished. A row ends at the branch's newest commit.
--gates     a file with a line for each gate or full check: when it began and ended, as 2026-01-31T10:00:00Z or in seconds. Those
            minutes are taken out of the story they fell in, and given apart. With --together they are only given: building goes on.
--record    adds a row for the stories since the last one, once there are as many as the page's Every. --left is how many stories
            are still to build, --found how many faults in the product the full check found that the small checks had missed. A test that was
            wrong or out of date is not one: say so in the last column. The first row is
            the start, and covers every story so far. Asked twice, it adds nothing.
--session   Claude Code's own record of a session. Its form is not published and may change. Gaps over --idle minutes
            (default 20) are left out. Time when any tool ran counts once, however many ran together. The rest is Claude
            writing and thinking, or waiting for a person's yes. A command left running in the background counts only while waited for.
Not measured: how busy the processors were, what each check found, whether a test was needed.
Exit 0 done, whatever the pace; 2 could not run.
"""
import argparse, json, re, statistics, sys
from datetime import datetime, timezone
from pathlib import Path

STORY = r"(?!(?:BUG|TD|ADR|CVE)-)[A-Z][A-Z0-9]{0,9}-[0-9]{1,6}\b"
TESTS = r"(^|/)(tests?|testing|__tests__|spec|specs|fixtures[^/]*)/|[._-](test|spec)s?\.[a-z]+$|(^|/)test_[^/]*$"
CODE = r"\.(rs|tsx?|m[jt]s|c[jt]s|jsx?|py|go|java|kt|cs|rb|php|swift|c|cc|cpp|h|hpp|sql|css|scss|vue|svelte|sh)$"
KINDS = [("tests and checks", r"\b(cargo (test|nextest)|pytest|unittest|node --test|vitest|jest|playwright|go test|dotnet test|mvn|gradle|ctest|tox|(make|npm|pnpm|yarn)\b[^|;&]*\b(test|check|ci|gate|small|verify)\w*)"),
         ("build and lint", r"\b(cargo|tsc|eslint|biome|ruff|mypy|docker|podman|webpack|esbuild|vite|(make|npm|pnpm|yarn)\b)"),
         ("waiting", r"\b(sleep|until|while)\b")]


def stop(why): print(f"could not run: {why}"); sys.exit(2)
def middle(numbers): return statistics.median(numbers) if numbers else 0


def moment(word): return float(word) if re.fullmatch(r"\d{9,11}(\.\d+)?", word) else datetime.fromisoformat(word.replace("Z", "+00:00")).timestamp()


def gates_in(path):
    """When each gate ran. Two that overlap are one."""
    try: lines = open(path, encoding="utf-8").read().splitlines()
    except (OSError, UnicodeDecodeError) as e: stop(f"the gates: {e}")
    found, out = [], []
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"): continue
        try: a, b = map(moment, line.replace(",", " ").split()[:2])
        except ValueError: stop(f"line {n} of the gates does not start with two moments")
        if b < a: stop(f"line {n} of the gates ends before it begins")
        found.append((a, b))
    for a, b in sorted(found):
        if out and a <= out[-1][1]: out[-1] = (out[-1][0], max(b, out[-1][1]))
        else: out.append((a, b))
    return out


def within(gates, a, b): return sum(max(0, min(b, d) - max(a, c)) for c, d in gates) / 60


def stories_on(folder):
    """The numbers of the stories on a wiki's backlog: the headings that start with one."""
    folder = Path(folder); pages = [*folder.glob("Backlog*.md"), *(folder / "Backlog").rglob("*.md")]
    try: found = {n for p in pages for n in re.findall(r"^#{1,6} +([A-Z][A-Z0-9]{0,9}-[0-9]{1,6})\b", p.read_text(encoding="utf-8"), re.M)}
    except (OSError, UnicodeDecodeError) as e: stop(f"the backlog: {e}")
    if not found: stop(f"no story was found on a Backlog page in {folder}")
    return found


def read(text, story, tests, pause, gates=(), only=None):
    rows, last, spent, broken, told = [], None, 0, False, set()
    for line in text.splitlines():
        if m := re.match(r"@(\d+) ([0-9a-f]{7,40})(?: \[([0-9a-f ]*)\])? (.*)$", line):
            named = re.match(rf"(?:(?:{story})(?:\s*(?:,|&|\+|and\b)\s*)*)+", m[4])
            # A pattern with no number in it, such as "feat:", names no story twice: each commit is one.
            names = {x[0] if re.search(r"\d", x[0]) else m[2] for x in re.finditer(story, named[0])} if named else set()
            if only is not None: names &= only
            at, is_story = int(m[1]), bool(names - told); told |= names; gap = 0 if last is None else (at - last) / 60
            if gap > 0: gap = max(gap - within(gates, last, at), 0)
            # Nobody can say how long a story took if it was the first commit of all, or had a break in it.
            if 0 <= gap <= pause and not (last is None and is_story): spent += gap
            else: broken = True
            rows.append({"at": at, "hash": m[2], "from": None if m[3] is None else m[3].split(), "names": names, "story": is_story, "min": spent if is_story and not broken else None, "test": 0, "product": 0}); last = at
            if is_story: spent, broken = 0, False
        elif rows and (m := re.match(r"(\d+)\t\d+\t(.+)$", line)):
            kind = "test" if re.search(tests, m[2]) else "product" if re.search(CODE, m[2]) else None
            if kind and re.search(CODE, m[2]): rows[-1][kind] += int(m[1])
    if not rows: stop("no commits. The first lines of this script have the git command")
    return rows


def times(rows): return [r["min"] for r in rows if r["min"] is not None]
def per_line(rows): return sum(r["test"] for r in rows) / (sum(r["product"] for r in rows) or 1)


def place(rows, short): return next((i for i, r in enumerate(rows) if r["hash"].startswith(short) or short.startswith(r["hash"])), None)


def together(rows, pause, after=None):
    """The commits that came in after one of them, however old they are; the stories in those; the minutes of work since; each wait for a story."""
    if any(r["from"] is None for r in rows): stop("--together needs each commit's parents. The first lines of this script have the git command")
    by, old, todo = {r["hash"]: r for r in rows}, set(), [] if after is None else [rows[after]["hash"]]
    while todo:
        h = todo.pop()
        if h in by and h not in old: old.add(h); todo += by[h]["from"]
    fresh = sorted((r for r in rows if r["hash"] not in old), key=lambda r: r["at"]); known = set().union(*(by[h]["names"] for h in old)) if old else set()
    last = rows[after]["at"] if after is not None else fresh[0]["at"] if fresh else 0; stories, spent, wait, waits, breaks = 0, 0, 0, [], 0
    for r in fresh:
        gap = max(r["at"] - last, 0) / 60; last = max(last, r["at"])
        if gap > pause: breaks += 1; gap = 0
        spent += gap; wait += gap; new = r["names"] - known; known |= new; stories += len(new)
        if new: waits.append(wait); wait = 0
    if breaks: print(f"{breaks} breaks of over {pause:.0f} minutes with no commit, left out. If work went on in one, the pace looks quicker than it was")
    return fresh, stories, spent, waits


def side_by_side(rows, pause):
    _, stories, spent, waits = together(rows, pause)
    print(f"{len(rows)} commits, {stories} stories joined in {spent / 60:.1f} hours of work")
    if stories and spent: print(f"minutes for each story joined: {spent / stories:.0f}, or {60 * stories / spent:.1f} stories an hour. Longest time with no story finished: {max(waits):.0f} minutes")


def commits(rows):
    done = [r for r in rows if r["story"]]; timed = times(rows)
    print(f"{len(rows)} commits, {len(done)} stories, {len(timed)} of them timed")
    if timed:
        m = middle(timed); slow = [x for x in timed if x > 2 * m]
        print(f"minutes for a story: middle {m:.0f}, average {statistics.mean(timed):.0f}, shortest {min(timed):.0f}, longest {max(timed):.0f}")
        print(f"over twice the middle: {len(slow)} stories, with {100 * sum(slow) / (sum(timed) or 1):.0f}% of the time")
    if len(done) >= 9:
        cut = [done[i * len(done) // 3:(i + 1) * len(done) // 3] for i in range(3)]
        print("lines of test added for each line of product: " + ", ".join(f"{n} third {per_line(c):.2f}" for n, c in zip(("first", "middle", "last"), cut)))
    if len(timed) < 10: print("fewer than 10 stories timed: too few for a trend")


BAD = ("Slipping", "Check too small")
NOTES = r"Side by side\.|Gates: \d+ minutes\."


def record(rows, page, left, found, side=False, pause=120, gates=()):
    """Adds one row to the page, for the stories since its last row. Changes nothing else on it."""
    try: text = open(page, encoding="utf-8").read()
    except OSError as e: stop(e.strerror)
    goal = re.search(r"^Goal: (\d+) minutes · Limit: (\d+) minutes · Every: (\d+) stor", text, re.M); table = re.search(r"<!-- velocity -->(.*?)(\n*)<!-- /velocity -->", text, re.S)
    if not goal: stop("the page has no goal yet. The owner sets it: Goal: 20 minutes · Limit: 40 minutes · Every: 5 stories")
    if not table: stop("the page has no table between <!-- velocity --> and <!-- /velocity -->")
    goal, limit, every = map(int, goal.groups()); recent = times(rows)[-20:]; at = None; old = [[c.strip() for c in l.strip().strip("|").split("|")] for l in table[1].splitlines() if re.match(r"\|\s*\d{4}-", l)]
    if any(len(r) != 13 for r in old): stop("a row of the table does not have its 13 columns")
    if old:
        last = old[-1]; at = place(rows, last[1])
        if at is None: stop(f"{last[1]}, where the last row ended, is not in this history. If it joined other work, leave --no-merges out of the git command")
    began, newest = rows[at]["at"] if old else rows[0]["at"], rows[-1]
    if side: rows, stories, spent, waits = together(rows, pause, at); timed = [spent / stories] * stories if spent and stories else []; recent = timed
    else: rows = rows[at + 1:] if old else rows; timed = times(rows); stories = sum(r["story"] for r in rows)
    if old and stories < every: print(f"{stories} of {every} stories since the last row. Nothing added"); return 0
    if old and last[11] in BAD and not re.sub(NOTES, "", last[12]).strip(): print(f"the row before says {last[11]}, with no reason yet: write it in its last column")
    if not timed: stop("no story here can be timed")
    average, m, over = statistics.mean(timed), middle(timed), 0 if side else sum(t > limit for t in timed); hours = left * statistics.mean(recent) / 60; slipped, stands = "", "Start"
    if old:
        # What was left then, less the time these stories took. Anything more than that is slippage, whether from the pace or from added stories.
        slip = hours - (float(last[9]) - sum(timed) / 60); slipped = f"{slip:+.1f}"; added = left - (int(last[8]) - stories)
        stands = BAD[1] if found >= 2 else "On goal" if m <= goal and over <= max(1, len(timed) / 5) else "Improving" if m <= 0.9 * float(last[4 if side or "Side by side." in last[12] else 3]) else BAD[0]
        print(f"slipped {slipped} hours since the last check" + (f", with {added} stories added to the backlog" if added > 0 else ""))
    end = newest if side else [r for r in rows if r["story"]][-1]; gate = within(gates, began, end["at"]); day = datetime.fromtimestamp(end["at"], timezone.utc).strftime("%Y-%m-%d")
    row = [day, end["hash"], stories, f"{m:.0f}", f"{average:.0f}", f"{max(waits if side else timed):.0f}", f"{per_line(rows):.2f}", found, left, f"{hours:.1f}", slipped, stands,
           " ".join(["Side by side."] * side + [f"Gates: {gate:.0f} minutes."] * (gate >= 1))]
    cut = table.end(1); open(page, "w", encoding="utf-8").write(text[:cut] + "\n| " + " | ".join(map(str, row)) + " |" + text[cut:])
    if gate >= 1: print(f"gates took {gate:.0f} minutes" + ("" if side else ", in no story's time, nor in the hours left"))
    if side: print(f"{stands}: {m:.0f} minutes for each story joined, against a goal of {goal}. About {hours:.0f} hours left, for {left} stories")
    else: print(f"{stands}: middle {m:.0f} minutes against a goal of {goal}, {over} of {len(timed)} stories over {limit}. About {hours:.0f} hours left, for {left} stories")
    run = [r[11] for r in old] + [stands]
    if run[-3:] == ["On goal"] * 3 and found == 0: print("three in a row on goal: suggest lowering it by a tenth in the next report")
    if stands in BAD: print("find why, change one thing and write both in the last column")
    return 0


def text_of(content): return content if isinstance(content, str) else json.dumps(content or "")


def session(path, idle):
    try: lines = open(path, encoding="utf-8", errors="replace")
    except OSError as e: stop(e.strerror)
    seen, at, uses, sizes, sums, long = set(), [], {}, {}, 0, 0
    with lines:
        for line in lines:
            try: o = json.loads(line)
            except ValueError: continue
            if not isinstance(o, dict) or o.get("type") not in ("user", "assistant") or o.get("isSidechain") or o.get("uuid") in seen: continue
            try: t = datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
            except (KeyError, ValueError, AttributeError): continue
            if o.get("uuid"): seen.add(o["uuid"])
            at.append(t); sums += bool(o.get("isCompactSummary")); message = o.get("message") or {}; use = message.get("usage") or {}
            if use: sizes[message.get("id")] = sum(use.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            for part in message.get("content") if isinstance(message.get("content"), list) else []:
                if part.get("type") == "tool_use": uses[part.get("id")] = [t, None, part.get("name") or "", str((part.get("input") or {}).get("command") or "")]
                elif part.get("type") == "tool_result" and part.get("tool_use_id") in uses:
                    uses[part["tool_use_id"]][1] = t; long += len(text_of(part.get("content"))) > 20000
    if len(at) < 2: stop("this is not a Claude Code session, or it is empty")
    at.sort(); gaps = [(a, b) for a, b in zip(at, at[1:]) if b - a <= idle * 60]; active = sum(b - a for a, b in gaps)
    spans, kinds = [], {}
    for start, end, name, command in uses.values():
        if end is None or end - start > idle * 60: continue
        kind = next((k for k, p in KINDS if re.search(p, command)), "other commands") if name == "Bash" else "reading and editing files" if name in ("Read", "Edit", "Write", "Grep", "Glob") else "other tools"
        spans.append((start, end)); n, s = kinds.get(kind, (0, 0)); kinds[kind] = (n + 1, s + end - start)
    busy, upto = 0, 0
    for a, b in sorted(spans):
        if b > upto: busy += b - max(a, upto); upto = b
    hours = lambda s: f"{s / 3600:.1f} h"; share = 100 * busy / active if active else 0
    print(f"{hours(active)} of work: a tool running {hours(busy)} ({share:.0f}%), Claude writing and thinking {hours(max(active - busy, 0))} ({max(100 - share, 0):.0f}%)")
    for k, (n, s) in sorted(kinds.items(), key=lambda x: -x[1][1]): print(f"  {k}: {hours(s)} in {n} uses")
    if spans: print("  (tools that ran together are each counted here, so these can add up to more)")
    print(f"summed up and carried on: {sums} times. Read each time, in the middle: {middle([s for s in sizes.values() if s]) / 1000:.0f} thousand tokens. Results over 20,000 characters: {long}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--commits"); p.add_argument("--session", nargs="+", default=[]); p.add_argument("--story", default=STORY); p.add_argument("--backlog"); p.add_argument("--tests", default=TESTS)
    p.add_argument("--pause", type=float, default=120); p.add_argument("--idle", type=float, default=20)
    p.add_argument("--together", action="store_true"); p.add_argument("--gates"); p.add_argument("--record"); p.add_argument("--left", type=int); p.add_argument("--found", type=int); a = p.parse_args(); code = 0
    if not a.commits and not a.session: stop("give it --commits or --session")
    if a.record and (not a.commits or a.left is None or a.found is None or min(a.left, a.found) < 0): stop("--record needs --commits, --left and --found")
    for pattern in (a.story, a.tests):
        try: re.compile(pattern)
        except re.error: stop(f"not a pattern: {pattern}")
    if a.commits:
        try: text = sys.stdin.read() if a.commits == "-" else open(a.commits, encoding="utf-8", errors="replace").read()
        except OSError as e: stop(e.strerror)
        gates = gates_in(a.gates) if a.gates else []; rows = read(text, a.story, a.tests, a.pause, () if a.together else gates, stories_on(a.backlog) if a.backlog else None)
        if a.record: code = record(rows, a.record, a.left, a.found, a.together, a.pause, gates)
        else:
            side_by_side(rows, a.pause) if a.together else commits(rows)
            if gates: print(f"gates took {within(gates, min(r['at'] for r in rows), max(r['at'] for r in rows)):.0f} minutes")
    for i, path in enumerate(a.session, 1): print(f"session {i} of {len(a.session)}"); session(path, a.idle)
    sys.exit(code)


if __name__ == "__main__": main()
