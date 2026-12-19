# The checks that need judgement

The script proves what can be proved from the files. These three need reading. Each ends in a list of findings
with evidence, kept apart from the script's FAIL lines.

## Duplicated subjects

One subject has one owning page. A duplicate is two pages that both state the same fact, not two pages that
mention the same word.

1. Open `wiki_pages.csv`. Sort by `opens` and by page name: pages whose names differ by one word, or that open
   with nearly the same sentence, are the first candidates.
2. List every heading in the wiki with its page. A heading text that appears on 2 or more pages is a candidate,
   apart from the headings every page of a kind shares.
3. Search for the wiki's main nouns (each product area, each process) and count the pages that explain it and do
   not merely link to it.
4. Read both candidates. Report a pair only when both state the fact. Say:
   - **Same and agreeing**: one should link to the other. Name the page that should own it: the one the index
     files under that subject, or the one with more links in.
   - **Same and disagreeing**: quote nothing private, give both lines, and rank it high. A reader cannot tell
     which is true. Do not decide which is right: say what in the code or the decision log would settle it.
5. A page that restates a decision in its own words is a duplicate of the decision log. It should link to the
   entry.

## Stale pages

A page is stale when what it describes has moved and it has not. File dates mean nothing in a clone: use the
commit record.

1. For each page, the date it last changed: `git -C <wiki clone> log -1 --format=%cs -- <page file>`.
2. Work out what the page describes: the repository paths, file names, commands and settings it names. A product
   area page describes its area's code. A how-we-work page describes the pipeline and contributing files.
3. Count the commits to those paths since the page's date:
   `git -C <repo> log --since=<date> --oneline -- <path> | wc -l`.
4. Report a page as stale when it is unchanged for 90 days or more and its code has 10 or more commits since.
   Use the wiki's own numbers if its conventions page gives any.
5. For the 5 stalest pages, test it: pick 3 checkable statements from the page (a command, a path, a setting
   name) and look for each in the code. Report how many of the 3 still hold. That is the evidence; the dates
   alone only say where to look.
6. Pages that describe no code (goals, glossary) are not stale by this test. List them as "not judged", with
   their age.
7. A decisions page is never stale: old entries are meant to stand. A backlog page is stale when it marks as
   open something the tracker or the commit record shows as done.

If the repositories are not in the workspace, say that staleness was not checked. Do not guess from the age alone.

## Private things in a public wiki

The script's `--public` scan finds shapes: email addresses, home folder paths, private network addresses,
key-like strings. It cannot know a name.

1. Ask what the project calls private, or read it from the project's rules: client names, people, internal
   product or host names, prices.
2. Run the project's own privacy check on the wiki if it has one. Its result outranks this skill's.
3. Search the pages for each private term the person gave. Keep the list of terms out of the report and out of
   the wiki.
4. Look at the images: a screenshot can show a name, an address bar or a notification. List each screenshot as
   "looked at" or "not looked at".
5. Report page, line and kind ("a person's name", "a host address"). Never the text.
6. Say plainly that a thing removed from a page is still in the wiki's history, and that clearing history is the
   maintainer's decision, not a fix a skill makes.

## Ranking

| Rank | What | Why first |
|---|---|---|
| 1 | Private things in a public wiki | Harm grows each day it stays |
| 2 | Pages that disagree; stale pages that failed the 3-statement test | A reader acts on something false |
| 3 | Broken links and anchors, missing images, index entries with no page | A reader is stopped |
| 4 | Pages missing from the index | A true page nobody finds |
| 5 | Pages over the size limit, placeholders, open gaps, weak names | Upkeep |

Within a rank, put the page with the most links in first: more readers pass through it.
