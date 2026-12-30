#!/usr/bin/env python3
"""Checks a backlog kept in a wiki, and says where each story stands. Reads only, but for --write-order.

    python3 -I scripts/check_backlog.py --in <wiki folder>                    every problem, then the counts
                                        --next                                what is in hand, ready, in test; free numbers
                                        --story T-0103                        one story, and where it and its needs stand
                                        --epics                               how much of each epic, and of each feature in it, is done
                                        --gate M1                             what can still be built in it; add --tried for what is still to be tried too
                                        --free T-E01 BUG                      the next free number in an epic, or in any other list of numbers in the wiki
                                        --against <old page or folder> ...    every number and commit there is still here, with its story
                                        --write-order                         its one write: the build order in Backlog.md
                                        --write-order --take-over             the same, over a table that another tool wrote, keeping its order

Pages read: Backlog.md, Backlog-*.md beside it, and a Backlog folder. The form is references/format.md, and where a
story stands is worked out as the AI Transformation extension works it out. The build order is the table between
<!-- order --> and <!-- /order --> on Backlog.md: by milestone, then as it already stands, each story after what it needs.
The counts, --next, --epics and --story include what other branches of the wiki on this computer have started or built, and say
which; problems, --gate and --write-order are of this folder alone. Git is asked for branches and pages, never to fetch or change.
--against takes a number to be an entry's own when it starts a heading, a table row or a list entry.
Not checked: that a commit exists or built what it says, that a check was run, that a conversion kept a story's meaning.
Exit 0 nothing wrong (--gate: nothing left to build), 1 problems found (--gate: something left), 2 could not run.
"""
import argparse, os, re, subprocess, sys, unicodedata
from pathlib import Path

NUM = r"[A-Z][A-Z0-9]{0,9}-[0-9]{1,6}"
TITLE = re.compile(rf"^(#{{1,6}})\s+({NUM})[\s:]+(.*?)\s*#*$")
MILESTONE = re.compile(r"M[0-9]{1,3}")
KEYED = re.compile(r"^(needs|waits for|then|doing|done|checked):\s*(.*)$", re.I)
COMMITS = re.compile(r"[0-9a-f]{7,40}(?:,\s*[0-9a-f]{7,40})*", re.I)
NOTHING = re.compile(r"|[-–—]|none|nothing", re.I)
CHECK = re.compile(r"^\s{0,3}(?:[-*+]|[0-9]+[.)])\s+")
# A fact that means one of the six but is not written as it, so the story would silently stand wrong.
NEARLY = re.compile(r"^(needs?|waits?|waiting|blocked|depends?|then|doing|in progress|in test|done|closed|built|checked|tested|status|state)\b", re.I)
ENTRY = re.compile(rf"^\s*(?:#{{1,6}}\s+|\|\s*(?:[0-9]+\s*\|\s*)?|(?:[-*+]|[0-9]+[.)])\s+(?:\[[ xX]\]\s+)?)[*_~`\[]*({NUM})\b")
MARK = re.compile(r"^\s*<!--\s*(/?)order\s*-->")
EMAIL = re.compile(r"(?<![\w.+-])(?!git@)[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# An epic, or a feature in one, is a heading over its stories. An older backlog names its epics in a table instead.
GROUP = re.compile(r"(?:#{1,6}\s+)?(epic|feature):\s+(\S.*?)\s*#*$", re.I)
EPIC = re.compile(r"\s*\|\s*\**([A-Z][A-Z0-9]*)-E([0-9]+)\**\s*\|\s*([^|]*)")
LABEL = re.compile(r"\s{0,3}(?:#{1,6}\s+)?[*_]*acceptance criteria[*_]*(?:\s*#*$|:[*_]*\s*(.*)$)", re.I)
USER = re.compile(r"as(?:\s+(?:an?|the))?\s+\S[\s\S]*?,?\s+i(?:\s+would\s+like|[’']d\s+like|\s+want|\s+need|\s+wish|\s+can)(?:\s+to)?\s+\S[\s\S]*?,?\s+so\s+that\s+\S", re.I)
BUILT = ("Done", "In test")
HEAD = "| # | Story | Milestone | Where it stands |"


def stop(why): print(f"could not run: {why}"); sys.exit(2)
def numbers(text): return re.findall(rf"\b{NUM}\b", text)
def natural(name): return [(0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.findall(r"[0-9]+|[^0-9]+", name)]
def rank(milestone): return int(milestone[1:]) if milestone else 10 ** 6
def plain(text): return re.sub(r"\*\*(.+?)\*\*", r"\1", re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)).strip()


def slug(heading):
    """A heading's own link, as GitHub makes it: letters, marks, figures, spaces, dashes and underscores."""
    kept = lambda c: c in " -" or unicodedata.category(c)[0] in "LM" or unicodedata.category(c) in ("Nd", "Nl", "Pc")
    return "".join(filter(kept, heading.strip().lower())).replace(" ", "-")


def epics_in(pages): return {f"{m[1]}-{m[2]}" for m in map(EPIC.match, lines_of(pages.get("Backlog", ""))) if m}


def no_epic(number, epics):
    """Whether a story's epic is missing: T-0103 is in T-E01. A prefix with no epics at all, such as GH-214, needs none."""
    return number[:-2] not in epics and any(e.split("-")[0] == number.split("-")[0] for e in epics)


def held(all_, where):
    """Stories nobody can build yet: they wait for a person or a thing, or need one that does. One in hand, or to put right, is not."""
    out = set()
    for n in in_order(all_)[0]:
        if where[n][0] in ("Waits for", "Needs") and (all_[n]["waits"] or out & set(all_[n]["needs"])): out.add(n)
    return out


def free(what, folder, pages, taken):
    """The next free number in an epic (T-E01), or in any list of numbers that the wiki keeps (BUG)."""
    m = re.fullmatch(r"([A-Z][A-Z0-9]*)-E([0-9]+)", what)
    if m:
        if f"{m[1]}-{m[2]}" not in epics_in(pages): stop(f"{what} is not in the table of epics on Backlog")
        n = max([int(t[-2:]) for t in taken if re.fullmatch(rf"{m[1]}-{m[2]}[0-9]{{2}}", t)], default=0) + 1
        if n > 99: stop(f"{what} has no number left after {m[1]}-{m[2]}99: start another epic")
        return f"{m[1]}-{m[2]}{n:02}"
    if not re.fullmatch("[A-Z][A-Z0-9]{0,9}", what): stop(f"{what} is neither an epic, such as T-E01, nor the letters of a list, such as BUG")
    used = [d for f in folder.rglob("*.md") for d in re.findall(rf"\b{what}-([0-9]{{1,6}})\b", f.read_text(encoding="utf-8", errors="replace"))]
    wide = max(map(len, used), key=[len(d) for d in used].count, default=3)     # another project's ADR-0029 is not one of our ADR-026
    return f"{what}-{max((int(d) for d in used if len(d) == wide), default=0) + 1:0{wide}}"


def lines_of(text):
    """A page's lines, with code blocks and comments left empty, so that no example is a story."""
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"<!--(?!\s*/?order\s*-->)[\s\S]*?-->", lambda m: re.sub(r"[^\n]", "", m[0]), text)
    out, fence = [], None
    for line in text.split("\n"):
        m = re.match(r"\s{0,3}(`{3,}|~{3,})", line)
        out.append("" if fence or m else line)
        if fence:
            if m and m[1][0] == fence[0] and len(m[1]) >= len(fence): fence = None
        elif m: fence = m[1]
    return out


def depth(lines, i):
    m = re.match(r"(#{1,6})\s+\S", lines[i])
    if m: return len(m[1])
    if not lines[i].strip() or CHECK.match(lines[i]) or re.match(r"\s*[|>]", lines[i]) or i + 1 >= len(lines): return 0
    return 1 if re.match(r"=+\s*$", lines[i + 1]) else 2 if re.match(r"-{3,}\s*$", lines[i + 1]) else 0


def facts_in(line):
    m = re.match(r"^([*_])(?![*_\s])(.*[^\s*_])\s*\1$", line.strip())
    facts = [f.strip() for f in re.split(r"\s+·\s+", m[2]) if f.strip()] if m else []
    known = lambda f: MILESTONE.fullmatch(f) or KEYED.match(f) or re.fullmatch("Must|Should|Could|[SML]", f)
    return facts if any(known(f) for f in facts) else None


def parts_of(lines):
    """A story's own words, and how many checks follow them. The words "Acceptance criteria" are neither; what is on their line is a check."""
    text, checks, listed, inline = [], 0, False, False
    for l in lines:
        m = LABEL.match(l)
        if m:
            listed, inline = False, bool(m[1]); checks += inline
            continue
        if CHECK.match(l): listed = True; checks += 1
        elif not re.match(r"\s+\S", l): listed = False
        if listed or not l.strip(): inline = False
        if not listed and not inline: text.append(l)
    return plain("\n".join(text)), checks


def story(page, line, number, title, body):
    first = next((i for i, l in enumerate(body) if l.strip()), 0)
    facts = facts_in(body[first] if body else "")
    text, checks = parts_of(body[first + 1:] if facts else body)
    keyed = {m[1].lower(): m[2].strip() for m in map(KEYED.match, facts or []) if m}
    needs, done = keyed.get("needs", ""), keyed.get("done")
    wrong = ("the line of facts under its title cannot be read" if facts is None
             else "what it needs is not a story's number" if not NOTHING.fullmatch(needs) and not numbers(needs)
             else "Done, but it names no commit" if done is not None and not COMMITS.fullmatch(done)
             else "Checked, but not done" if "checked" in keyed and done is None else None)
    return dict(id=number, title=plain(title), page=page, line=line + 1, facts=facts or [], needs=numbers(needs), done=done,
                milestone=next((f for f in facts or [] if MILESTONE.fullmatch(f)), None), waits=keyed.get("waits for"),
                then=keyed.get("then"), doing=keyed.get("doing"), checked=keyed.get("checked"), wrong=wrong,
                checks=checks, told=bool(USER.match(re.split(r"\n\s*\n", text)[0])), group=None, text="\n".join(body).strip())


def read(pages):
    """Every story by its number, in build order; milestone names; dropped numbers; headings that nearly are stories; epics and features."""
    found, names, order, dropped, nearly, groups, table = {}, {}, [], set(), [], [], {}
    def group(level, name, within):     # by its name, so that an epic written on two pages is still one
        at = next((i for i, g in enumerate(groups) if (g[0], g[1].lower(), g[2]) == (level, name.lower(), within)), None)
        if at is None: at = len(groups); groups.append((level, name, within))
        return at
    for name, text in sorted(pages.items(), key=lambda p: (p[0] != "Backlog", natural(p[0]))):
        lines, ordering, dropping = lines_of(text), False, 0
        epic = feature = None           # each is (its place in groups, how deep its heading is), until a heading as high
        inside = 9                      # how deep the story's heading is: a deeper one is the story's own
        for i, line in enumerate(lines):
            m = MARK.match(line)
            if m: ordering = not m[1]
            if ordering and (re.match(r"\s*\|", line) or CHECK.match(line)): order += numbers(line)[:1]
            m = re.match(r"\s*\|\s*\**(M[0-9]{1,3})\**\s*\|\s*([^|]*?)\s*\|", line)
            if m and m[2]: names.setdefault(m[1], plain(m[2]))
            deep = depth(lines, i)
            if deep and deep <= inside:
                inside = 9
                if feature and deep <= feature[1]: feature = None
                if epic and deep <= epic[1]: epic = None
                m = GROUP.match(line)
                if m and m[1].lower() == "epic": epic, feature = (group("epic", plain(m[2]), None), deep), None
                elif m: feature = (group("feature", plain(m[2]), epic[0] if epic else None), deep)
            m = EPIC.match(line) if name == "Backlog" else None
            if m and f"{m[1]}-{m[2]}" not in table: table[f"{m[1]}-{m[2]}"] = group("epic", plain(m[3]) or f"{m[1]}-E{m[2]}", None)
            if deep and (not dropping or deep <= dropping): dropping = deep if re.match(r"(#+\s+)?dropped\b", line, re.I) else 0
            if dropping and ENTRY.match(line): dropped.add(ENTRY.match(line)[1])
            m = TITLE.match(line)
            if not m:
                if re.match(rf"#{{1,6}}\s+[^\w]*{NUM}\b", line): nearly.append((name, i + 1))
                continue
            inside, end = min(inside, len(m[1])), i + 1
            while end < len(lines) and not 0 < depth(lines, end) <= len(m[1]): end += 1
            if m[2] in found: found[m[2]]["wrong"] = "two stories have this number"
            else:
                found[m[2]] = story(name, i, m[2], m[3], lines[i + 1:end])
                found[m[2]]["group"] = (feature or epic or [None])[0]
    place = {n: i for i, n in reversed(list(enumerate(order)))}
    for s in found.values():
        if s["group"] is not None: continue
        if no_epic(s["id"], table): s["wrong"] = s["wrong"] or "its epic is not in the table of epics on Backlog"
        else: s["group"] = table.get(s["id"][:-2])
    return {s["id"]: s for s in sorted(found.values(), key=lambda s: place.get(s["id"], 10 ** 6))}, names, dropped, nearly, groups


def path_of(at, groups):
    """The epic a story is in, then its feature."""
    if at is None: return ""
    return " > ".join(([groups[groups[at][2]][1]] if groups[at][2] is not None else []) + [groups[at][1]])


def say_epics(all_, where, groups):
    def line(what, name, those, step):
        told = {w: sum(where[n][0] == w for n in those) for w in ("In progress", "In test", "Ready", "To put right")}
        more = "".join(f", {v} {w[0].lower() + w[1:]}" for w, v in told.items() if v)
        print(f"{step}{what}{name}: {sum(where[n][0] == 'Done' for n in those)} of {len(those)} done{more}")
    under = lambda i: [n for n, s in all_.items() if s["group"] is not None and (s["group"] == i or groups[s["group"]][2] == i)]
    for i, (level, name, within) in enumerate(groups):
        if within is not None: continue
        line(f"{level.capitalize()}: ", name, under(i), "")
        for j, g in enumerate(groups):
            if g[2] == i: line("Feature: ", g[1], under(j), "  ")
    loose = [n for n, s in all_.items() if s["group"] is None]
    if loose: line("", "In no epic", loose, "")


def stands(s, all_):
    """Where a story stands: (what, why). The first that fits, in the order of references/format.md."""
    if s["wrong"]: return "To put right", s["wrong"]
    if s["done"] is not None: return ("In test", s["then"]) if s["then"] and not s["checked"] else ("Done", "")
    missing = [n for n in s["needs"] if n not in all_]
    if missing: return "To put right", f"needs {', '.join(missing)}, which is not in the backlog"
    if s["doing"] is not None: return "In progress", s["doing"]
    if s["waits"]: return "Waits for", s["waits"]
    needs = [n for n in s["needs"] if all_[n]["done"] is None or all_[n]["wrong"]]
    return ("Needs", ", ".join(needs)) if needs else ("Ready", "")


def in_order(all_):
    """By milestone, then as they already stand, each after what it needs. Also the stories in a ring, and the milestone each comes under."""
    out, state, ring, early, moved = [], {}, [], {n: rank(s["milestone"]) for n, s in all_.items()}, True
    while moved:                    # a story belongs with the earliest milestone that needs it, so a second run moves nothing
        moved = False
        for s in all_.values():
            for n in s["needs"]:
                if early.get(n, 0) > early[s["id"]]: early[n] = early[s["id"]]; moved = True
    def add(number):
        state[number] = "open"
        for n in all_[number]["needs"]:
            if n not in all_: continue
            if state.get(n) == "open": ring.append((number, n))
            elif n not in state: add(n)
        state[number] = "placed"; out.append(number)
    for n in sorted(all_, key=early.get):
        if n not in state: add(n)
    return out, ring, early


def order_table(all_, names):
    (order, _, under), last = in_order(all_), None
    called = {rank(m): f"{m}: {names.get(m, '')}".rstrip(": ") for m in (s["milestone"] for s in all_.values()) if m}
    rows = [] if called else [HEAD, "| --- | --- | --- | --- |"]
    for i, number in enumerate(order, 1):
        s, (what, why) = all_[number], stands(all_[number], all_)
        if called and under[number] != last:
            last = under[number]
            rows += [*([""] if rows else []), f"### {called.get(last, 'No milestone')}", "", HEAD, "| --- | --- | --- | --- |"]
        what = {"Done": f"Done {s['done']}", "In test": f"In test {s['done']}", "In progress": f"**In progress** {why}", "Ready": "**Ready**",
                "To put right": f"**To put right**: {why}"}.get(what, f"{what} {why}").strip()
        cell = lambda text: re.sub(r"(?<!\\)\|", r"\\|", text)
        name = f"{number} {s['title']}"
        link = cell(name) if "/" in s["page"] else f"[{cell(name)}]({'' if s['page'] == 'Backlog' else s['page']}#{slug(name)})"
        rows.append(f"| {i} | {link} | {s['milestone'] or '–'} | {cell(what)} |")
    return rows


def marks_in(raw):
    """A page's lines as they are, which of them are the marks round the build order, and whether its table is another tool's."""
    lines, marks = raw.split("\n"), [i for i, l in enumerate(lines_of(raw)) if MARK.match(l)]
    table = [l.strip() for l in lines[marks[0] + 1:marks[1]] if l.strip()] if len(marks) == 2 else []
    return lines, marks, table, any(re.match(r"\|\s*:?-{3}", l) and table[i - 1] != HEAD for i, l in enumerate(table) if i)


def few(those): return ", ".join(those[:10]) + (f" and {len(those) - 10} more" if those[10:] else "")


def problems(pages, all_, names, dropped, nearly, groups):
    bad, notes, at = [], [], lambda s: f"{s['page']}:{s['line']} {s['id']}"
    bad += [f"{p}:{l} this heading starts with a number but is not a story: ### NUMBER Title, with nothing round the number" for p, l in nearly]
    for s in all_.values():
        what, why = stands(s, all_)
        if what == "To put right": bad.append(f"{at(s)} {why}")
        if s["done"] is not None and s["doing"] is not None: bad.append(f"{at(s)} is Done and still has Doing")
        if s["done"] is not None and not s["wrong"]:
            early = [n for n in s["needs"] if n not in all_ or all_[n]["done"] is None]
            if early: bad.append(f"{at(s)} is Done, but {', '.join(early)}, which it needs, is not")
        late = [n for n in s["needs"] if n in all_ and s["milestone"] and all_[n]["milestone"] and rank(all_[n]["milestone"]) > rank(s["milestone"])]
        if late: bad.append(f"{at(s)} needs {', '.join(late)}, from a later milestone")
        bad += [f"{at(s)} the fact '{f}' is not one the form knows, so it changes nothing" for f in s["facts"] if NEARLY.match(f) and not KEYED.match(f)]
        if s["id"] in dropped: bad.append(f"{at(s)} is also listed as dropped")
        if what not in BUILT and not s["wrong"] and not s["checks"]: notes.append(f"{at(s)} has no acceptance criteria yet")
    open_ = [n for n, s in all_.items() if stands(s, all_)[0] not in BUILT and not s["wrong"]]
    untold = [n for n in open_ if not all_[n]["told"]]
    if untold: notes.append(f"{len(untold)} not built yet with no user story, As a ..., I would like to ..., so that ...: {few(untold)}")
    loose = [n for n in open_ if groups and all_[n]["group"] is None]
    if loose: notes.append(f"{len(loose)} not built yet and under no epic: {few(loose)}")
    bad += [f"{at(all_[a])} and {b} need each other, in a ring" for a, b in in_order(all_)[1]]
    bad += [f"{name}:{i} holds an email address" for name, text in pages.items() for i, l in enumerate(lines_of(text), 1) if EMAIL.search(l)]
    _, marks, table, other = marks_in(pages.get("Backlog", ""))
    if other: notes.append("Backlog the build order has columns of its own, so it is not checked here: use what the project writes it with")
    elif len(marks) == 2 and table != [l for l in order_table(all_, names) if l]: bad.append("Backlog the build order is out of date: run --write-order")
    return bad, notes


def load(folder):
    if not folder.is_dir(): stop(f"there is no folder {folder}")
    files = [p for p in folder.glob("*.md") if re.fullmatch(r"Backlog(-.*)?\.md", p.name)] + [p for p in (folder / "Backlog").rglob("*.md") if p.is_file()]
    if not files: stop(f"{folder} has no Backlog page")
    try: return {p.relative_to(folder).as_posix()[:-3]: p.read_text(encoding="utf-8") for p in files}
    except UnicodeDecodeError as e: stop(f"a page is not UTF-8 text: {e}")


def far(s):
    """How far along a story is by its own facts: tried or with nothing to try, built, started, or none of them."""
    return 0 if not s or s["wrong"] else (2 if s["then"] and not s["checked"] else 3) if s["done"] is not None else 1 if s["doing"] is not None else 0


def same(a, b): return bool(b) and all(a[k] == b[k] for k in ("title", "facts", "text"))


def across(folder, mine):
    """The backlog with what the wiki's other branches on this computer add, as the extension reads it, and their names.
    `mine` is what the folder's own pages hold, and is given back when nothing is further on or this is not in Git."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_NAMESPACE")}
    env |= {"GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    def git(*args):
        return subprocess.run(["git", "--no-pager", "-c", "core.quotePath=false", "-c", "core.fsmonitor=false", *args], cwd=folder, env=env, capture_output=True, check=True, timeout=60).stdout.decode("utf-8", "replace")
    known = {}
    def held(commit):
        if commit not in known:
            files = [l.split("\t", 1) for l in git("ls-tree", "-r", commit).splitlines()]
            files = [(f, about.split()[2]) for about, f in files if about.startswith("100") and re.fullmatch(r"Backlog(-[^/]*)?\.md|Backlog/.*\.md", f)]
            known[commit] = read({f[:-3]: git("cat-file", "blob", blob) for f, blob in files})
        return known[commit]
    try:
        refs = git("for-each-ref", "--no-merged=HEAD", "--sort=-committerdate", "--format=%(objectname) %(committerdate:unix) %(refname:short)", "refs/heads", "refs/remotes")
        head, tips, newest, branches = git("rev-parse", "--verify", "HEAD^{commit}").strip(), {}, None, []
        for commit, at, name in (l.split(" ", 2) for l in refs.splitlines()):
            newest = newest or int(at)      # one left alone for 30 days beside the newest is taken to be given up
            if commit not in tips and len(tips) < 30 and int(at) >= newest - 30 * 86400: tips[commit] = name
        for commit, name in tips.items():
            try: left = git("merge-base", "HEAD", commit).strip()
            except subprocess.CalledProcessError: continue      # it shares no history with this one
            branches.append((name, held(commit), held(left), left == head))
        committed = held(head)
    except (OSError, ValueError, subprocess.SubprocessError): return mine, []
    # A branch with all that is here and more built is the backlog itself: its new stories, its order and its epics.
    def further(b):     # how many it has built that are not built here, and then how many it has brought on at all
        on = [far(s) for n, s in b[1][0].items() if far(s) > far(mine[0].get(n))]
        return sum(f > 1 for f in on), len(on)
    lead = max((b for b in branches if b[3] and further(b)[1]), key=further, default=None)
    base = lead[1] if lead else mine
    all_, names, dropped, nearly, groups = dict(base[0]), *base[1:]
    out = [lead[0]] if lead else []
    def group_in(theirs, at):
        if at is None: return None
        level, name, within = theirs[at]; parent = group_in(theirs, within)
        return next((i for i, g in enumerate(groups) if (g[0], g[1].lower(), g[2]) == (level, name.lower(), parent)), None)
    def add(theirs, was, name=None):
        for n, s in theirs[0].items():
            now = all_.get(n)
            if same(s, was[0].get(n)) or now and same(s, now): continue
            # What is being written here counts as it is written. One that only another branch has is a proposal until it is started.
            if far(s) < far(now) if name is None else far(s) <= far(now): continue
            all_[n] = {**s, "group": now["group"] if now else group_in(theirs[4], s["group"])}
            if name and name not in out: out.append(name)
    if lead: add(mine, committed)
    for b in branches:
        if b is not lead: add(b[1], b[2], b[0])
    return ((all_, names, dropped, nearly, groups), out) if out else (mine, [])


def against(old, pages, all_, dropped):
    files = [f for o in old for f in (sorted(o.rglob("*.md")) if o.is_dir() else [o])]
    if not files or not all(f.is_file() for f in files): stop("the old backlog is not there")
    text = "\n".join("\n".join(lines_of(f.read_text(encoding="utf-8"))) for f in files)
    before = {m[1] for m in map(ENTRY.match, text.split("\n")) if m}
    if not before: stop("no entry in the old backlog starts with a number such as T-0103: number a copy of it first")
    # Seven or more hex characters: a commit when in backticks, or when it has both a digit and a letter. A date has not.
    commits = lambda t: {c for c in re.findall(r"\b[0-9a-f]{7,40}\b", t) if f"`{c}`" in t or re.search("[0-9]", c) and re.search("[a-f]", c)}
    own, entry = {}, None           # what the old backlog says under each number
    for line in text.split("\n"):
        m = ENTRY.match(line)
        entry = m[1] if m else None if re.match(r"\s*[|#]", line) else entry
        if entry: own[entry] = own.get(entry, "") + line + "\n"
    now, bad, notes = "\n".join(pages.values()), [], []
    lost, gone = sorted(before - set(all_) - dropped, key=natural), sorted(c for c in commits(text) if c not in now)
    for n, s in all_.items():
        had, done = commits(own.get(n, "")), re.findall("[0-9a-f]{7,40}", s["done"] or "")
        bad += [f"commit {c} was {n}'s in the old backlog and is not in {n} now" for c in sorted(had - set(gone)) if c not in f"{s['done']} {s['text']}"]
        notes += [f"{n} is Done with {c}, which the old backlog did not give it: say where it came from" for c in done if not any(c.startswith(h) or h.startswith(c) for h in had)]
    print(f"numbers: {len(before)} before; {len(before & set(all_))} are stories now, {len(before & dropped - set(all_))} dropped, {len(lost)} lost; "
          f"{len(set(all_) - before)} new")
    print(f"commits: {len(commits(text))} before; {len(gone)} lost")
    boxes = sum(bool(re.match(r"\s*[-*+]\s+\[[ xX]\]", l) and not ENTRY.match(l)) for l in text.split("\n"))
    if boxes: notes.append(f"{boxes} tick boxes there start with no number, so they are not counted: if they are stories, number a copy first")
    return bad + [f"{n} was in the old backlog and is not in this one" for n in lost] + [f"commit {c} was in the old backlog and is not in this one" for c in gone], notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="folder", type=Path, required=True)
    ap.add_argument("--next", action="store_true"); ap.add_argument("--epics", action="store_true"); ap.add_argument("--story"); ap.add_argument("--gate")
    ap.add_argument("--against", type=Path, nargs="+"); ap.add_argument("--write-order", action="store_true")
    ap.add_argument("--take-over", action="store_true"); ap.add_argument("--tried", action="store_true"); ap.add_argument("--free", nargs="+")
    a = ap.parse_args()
    sys.setrecursionlimit(20000)
    pages = load(a.folder)
    all_, names, dropped, nearly, groups = read(pages)
    if not all_: stop("no story was found: a story is a heading such as '### T-0101 Its title', with a line of facts under it. A list in another form is converted first")
    whole, a.also = across(a.folder, (all_, names, dropped, nearly, groups))
    also = f"With work on {', '.join(a.also)} that this folder does not have yet"
    if a.story or a.epics or a.next: all_, names, dropped, nearly, groups = whole
    where = {n: stands(s, all_) for n, s in all_.items()}
    say = lambda n: f"{n} {all_[n]['title']} ({', '.join([all_[n]['page'], *([all_[n]['milestone']] if all_[n]['milestone'] else [])])})"
    if a.story:
        s = all_.get(a.story) or stop(f"{a.story} is not in the backlog")
        print(f"{say(a.story)}, line {s['line']}\n" + (f"In {path_of(s['group'], groups)}\n" if s["group"] is not None else "") + f"{': '.join(filter(None, where[a.story]))}\n\n{s['text']}\n")
        for n in s["needs"]: print(f"needs {say(n)}: {where[n][0]}" if n in all_ else f"needs {n}: not in the backlog")
        return 0
    if a.gate:
        those = [n for n, s in all_.items() if s["milestone"] == a.gate] or stop(f"no story is in {a.gate}")
        waiting = held(all_, where)
        wait, test = [n for n in those if n in waiting], [n for n in those if where[n][0] == "In test"]
        left = [n for n in those if where[n][0] not in BUILT and n not in wait]
        print(f"{a.gate} {names.get(a.gate, '')}: {len(those) - len(left) - len(wait)} of {len(those)} built".replace(" :", ":"))
        for title, some in (("Still to build", left), ("Waiting for somebody", wait), ("Built, and still to be tried", test)):
            if some: print(f"{title}: {len(some)}" + "".join(f"\n  {where[n][0]}{': ' + where[n][1] if where[n][1] else ''} | {say(n)}" for n in some))
        shut = left or a.tried and (wait or test)
        if a.also: print(f"Counted in this folder alone: there is more on {', '.join(a.also)}")
        print("Something is left." if shut else "Everything that can be built is built." if wait or test else "All of it is built.")
        return 1 if shut else 0
    if a.epics:
        if not groups: stop("the backlog has no epics: one is a heading such as '# Epic: Visitors' over its stories")
        say_epics(all_, where, groups)
        if a.also: print(also)
        return 0
    if a.free:
        print("Next free: " + ", ".join(free(w, a.folder, pages, set(all_) | dropped) for w in a.free))
        return 0
    if a.next:
        print(f"{sum(w in BUILT for w, _ in where.values())} of {len(all_)} built" + (f"\n{also}" if a.also else ""))
        for what, title in (("To put right", "To put right"), ("In progress", "In progress"), ("Ready", "Ready, in order"), ("In test", "In test: built, still to be tried")):
            those = [n for n in in_order(all_)[0] if where[n][0] == what]
            print(f"{title}: {len(those)}" + "".join(f"\n  {say(n)}{': ' + where[n][1] if where[n][1] else ''}{' - no acceptance criteria yet' if what == 'Ready' and not all_[n]['checks'] else ''}" for n in those[:10]) + ("\n  ..." if those[10:] else ""))
        ask = [n for n in in_order(all_)[0] if where[n][0] == "Waits for" and all(where[m][0] in BUILT for m in all_[n]["needs"])]
        print(f"Waiting only for somebody: {len(ask)}" + "".join(f"\n  {say(n)}: {where[n][1]}" for n in ask))
        if epics_in(pages): print("Next free number: ask with --free and the epic, such as --free T-E01"); return 0
        taken = set(all_) | dropped
        for page in sorted({s["page"] for s in all_.values()}, key=natural):
            prefix, digits = max((s["id"] for s in all_.values() if s["page"] == page), key=natural).rsplit("-", 1)
            n = int(digits) + 1
            while f"{prefix}-{n:0{len(digits)}}" in taken: n += 1
            print(f"Next free number on {page}: {prefix}-{n:0{len(digits)}}")
        return 0
    if a.write_order:
        file = a.folder / "Backlog.md"
        raw = file.read_bytes().decode("utf-8") if file.is_file() else ""
        lines, marks, _, other = marks_in(raw)
        if len(marks) != 2: stop("Backlog.md needs one <!-- order --> and one <!-- /order -->, each on its own line, where the build order goes")
        if other and not a.take_over: stop("the build order has columns of its own, so something else writes it: use that, or --take-over to replace it and keep its order")
        end = "\r" * lines[marks[0]].endswith("\r")
        new = "\n".join(lines[:marks[0] + 1] + [l + end for l in ("", *order_table(all_, names), "")] + lines[marks[1]:])
        if new != raw:
            part = file.with_name(".Backlog.md.part"); part.write_bytes(new.encode("utf-8")); os.replace(part, file)
        print("build order " + ("written" if new != raw else "already right"))
        pages = load(a.folder); all_, names, dropped, nearly, groups = read(pages)
    bad, notes = problems(pages, all_, names, dropped, nearly, groups)
    if a.against:
        more = against(a.against, pages, all_, dropped)
        bad, notes = bad + more[0], notes + more[1]
    for b in bad: print(f"WRONG {b}")
    for n in notes: print(f"note  {n}")
    all_ = whole[0] if a.also else all_
    counts, where = {}, {n: stands(s, all_) for n, s in all_.items()}
    for what, _ in where.values(): counts[what] = counts.get(what, 0) + 1
    on = len({s["page"] for s in all_.values()})
    print(f"{len(all_)} stories on {on} page{'s' * (on != 1)}: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items(), key=lambda c: -c[1])))
    if a.also: print(also)
    print(f"{len(bad)} problems, {len(notes)} notes")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
