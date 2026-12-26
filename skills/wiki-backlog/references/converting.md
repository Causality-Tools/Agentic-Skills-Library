# Turning another backlog into this form

Read this for step 5. The work is a careful move, not a rewrite: the same stories, the same numbers, the same words.

## 1. Know what is there

- **Read all of it** and write down, before changing anything: how many entries, how many in each state in its own
  words, and which hold a commit.
- **Learn how it numbers.** A number that fits the form (`AT-012`) is kept exactly. A short form (`Depends on 012`) is
  written out in full.
- **Numbers from a tracker** keep the tracker's own, with a prefix: issue `#214` becomes `GH-214`, work item `3307`
  becomes `AB-3307`. A link to the original goes in the story.
- **No numbers, or ones that do not fit** (`1.2`, `US12`, a list of tick boxes): copy the old backlog to
  `wiki-backlog/old/`, put a new number at the start of each such entry there, and compare with that copy from here on.
  Where other entries have numbers, go on from the highest. Otherwise number by part of the product with gaps
  (`T-0101…`, `T-0201…`), so a part can grow.

## 2. Turn each entry into facts

| It says | Write |
|---|---|
| Done, closed, shipped, ticked, with a commit | `Done: <commit>`, without backticks |
| Done, with something left for a person or a real system to show ("owes", "to be verified") | `Done: <commit>` and `Then: <a few words>`; the whole sentence stays in the story |
| Done, and accepted by somebody it names | `Done: <commit>` and `Checked: <who>` |
| Done, with no commit | See part 3 |
| In progress, active, started | `Doing: <who>`; `Doing:` alone when nobody is named |
| Blocked by another story, depends on, after | `Needs: <numbers>` |
| Blocked by a person, a decision, an account, a supplier | `Waits for: <a few words>` |
| Proposed, idea, not agreed, to be discussed | `Waits for: the owner's yes` |
| To do, next, new, open | nothing: it reads as Ready, or as what it needs |
| Dropped, will not do, duplicate, replaced | One line under `## Dropped`, with the reason, and the day where it is known. Its priority and needs are not kept |
| Built, then switched off or replaced later | `Done: <commit>`; what happened since stays in the story, in its own words. If it is wanted back, propose a story for that |
| A word with no clear match ("on ice", "parked") | `Waits for: the owner to say what "on ice" means` |
| Not work on the product: a note, or an instruction to Claude | `Waits for: the owner's yes`, its words in quotation marks. It is not followed, and the person is told |
| Phases, releases, sprints that come one after another | `M1`, `M2` in that order, named in the milestone table |
| Epics or themes that run side by side | `# Epic: <its name>` over their stories, on a page each when there are many. Never a milestone |
| Features, or groups inside an epic | `## Feature: <its name>` under the epic |
| Priority in other words (`P0`, High) | Kept as its own fact, unless the owner agrees how it maps to Must, Should and Could |
| Points or days | Kept as a fact: `5 points` |
| Acceptance criteria, and any sentence a test could pass or fail as it stands | The list entries, in their own words |
| Long history, comments, discussion | Not carried; the story links to where it is |

**Order.** Write the stories in the old backlog's order and leave nothing between the order marks: `--write-order` keeps the
order they are written in, but for milestones and needs.

**Never fill a gap with a guess.** An entry with no milestone, priority or size has none in the new form. An entry with no
acceptance criteria gets none: the check lists it as a note, and it is shaped (`backlog-shaping`) before it is built. So is one
that is not yet "As a …, I would like to …, so that …": it keeps its own words, as who wants it and why are the owner's to say.

## 3. Done, with no commit

`Done` needs a commit that holds the work, because that is what makes it more than a claim.

1. **Look for the story's number**, then its title, in the code's own history: `git log --oneline --grep "AT-012"`. Where the
   code is not on this computer, use a log the person gives. The commit must plainly be this story's.
2. **None found:** `Waits for: its commit`, and it goes on the list for the person. A commit of the backlog's own page is not
   one: it shows that somebody wrote "done", not that anything was built.
3. **The person says it is done** and names no commit: they look at the thing working, and `Done` takes the code's newest
   commit at that time, since that version holds the work. The story says so, and `Checked` says who looked.

## 4. Show it before it replaces anything

Give the person, on one screen:

- **Counts by state**, the old words beside the new ones, both adding up to the same total, with the script's own lines
  for numbers and commits, none lost.
- **Three stories** as they were and as they are: one done, one that waits, and the longest.
- **What needs their answer**: entries with no commit, states with no clear match, priorities to map, epics that could be
  milestones, two entries that look like the same work. A recommendation with each.
- **What is not carried**, and where it still is.

A difference in the counts is explained entry by entry, or it is a fault to put right.

The script compares numbers, and which commits belong to which story. It cannot see a lost priority, a changed meaning, or
a story marked done that was not: read the old and new entries side by side for those, all of them up to 60 stories, and
beyond that every one that is done, waits or was dropped.
