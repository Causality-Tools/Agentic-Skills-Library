---
name: publish-to-wiki
description: Puts a finished report, its figures and its tables into the project's local wiki clone in that wiki's own conventions - GitHub wiki (flat pages, _Sidebar.md) or Azure DevOps wiki (folders, .order files) - with images beside the page, every relative link checked, no personal data, and a leak check before anything is staged. Commits only when asked and never pushes. Use when asked to publish, post, add or update a report, figure, table or results page on the wiki. Not for writing the report (use data-report) or clearing figures for release (use disclosure-check).
metadata:
  category: Report & publish
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team B wiki-publisher"
---

# Publish to wiki

Answers: **Is this report on the wiki the way the wiki expects, with working links and nothing that should not be there?**

## When to use

A report, figure or table is finished and checked, and it belongs on the project's wiki.

Not for: writing or changing the report (use `data-report`); deciding which counts may be shown (use
`disclosure-check`); attaching datasets (use `export-dataset`, then link to where the package is kept); keeping
the wiki's other pages true as work changes (use `wiki-page`, or the workspace wiki skill for its kind); auditing the whole wiki (use `wiki-health`).

## Needs

- The wiki as a local Git clone. If there is none, ask for its location; do not clone or create one.
- The finished material: a report that passed its own check, its figures, its tables of aggregates.
- From the person: where the page belongs (its parent or section), its title, and who can read the
  wiki. A wiki the public can read needs `disclosure-check` to have cleared every table first.
- `config/publish-to-wiki.json`: `personal` column names, and `wordlist`, a file in `private/` with one
  known personal value per line (names, identifiers) that must never appear. Python, for the check.

## Steps

1. **Look first, in the clone.** Run `git status` and stop if it is not clean or not on the wiki's own
   branch. Find the kind of wiki: `_Sidebar.md` and flat pages (GitHub), or `.order` files and folders
   (Azure DevOps). Open two existing pages near where the new one will sit and copy what they do:
   file naming, title line, link style, where images live, any header or status block.
   The rules for each kind are in [references/wiki-conventions.md](references/wiki-conventions.md).
2. **Say the plan** before writing: the page's file name and place, which navigation file gains a
   line, which images and tables go with it, and whether a page of that name already exists.
3. **Write the page** as a new file, or update the existing one in place, keeping any text people
   added by hand. A report arrives with its own title and status line: both are replaced, never kept
   beside the wiki's. The title follows the neighbouring pages (where the wiki shows the file name as
   the title, the page has no title line). Then one status line: data-to date, date published, source
   report, "Draft" or the status a person gave. Keep headings, tables and citations as the report has them.
4. **Bring the figures** into the place this wiki already uses: a folder named after the page (GitHub),
   or the one shared `.attachments/` folder, each file named with the page's name first (Azure DevOps).
   Rewrite each image link and keep its alt text. An SVG goes in only if the wiki already shows one.
   Otherwise make a PNG by a route in the reference that installs nothing, and look at the picture.
5. **Bring the tables** as Markdown tables in the page when they have 30 rows or fewer. A longer table
   stays a file: attach it only if this wiki already attaches files, otherwise say where it is kept.
   Never bring a record-level table.
6. **Fix the links.** Rewrite links between report sections and to other pages in this wiki's style.
   Remove links to files on your own disk.
7. **Add the page to the navigation.** GitHub: one line in `_Sidebar.md`. Azure DevOps: two files
   change, one line in the folder's `.order` and a link in the parent page. Add nothing twice.
8. **Check before staging**, with the script's full path. From the project folder:
   `python <this skill's folder>/scripts/check_wiki.py --in <wiki clone> --pages <page.md> --config config/publish-to-wiki.json --out logs`
   From any other folder, the wiki clone included, give `--config` and `--out` as full paths as well.
   No line may say FAIL: a link to a heading that is not there fails too. Then run any check the wiki
   itself ships and read the page once as rendered text: names, places and small groups the scan
   cannot know.
9. **Leak scan before it is shared.** When `protect-personal-data` is installed and the project has
   `config/protect-personal-data.json`, run that skill's leak scan over the page and its figures in the clone, by its own
   documented command: `python <its folder>/scripts/leak_scan.py --in <what is about to be shared> --source
   <the stage folder its plan was applied to> --config config/protect-personal-data.json --out logs`. It must
   end `LEAK SCAN CLEAN`. On a hit, stop and follow that skill's step for a failed scan. With no such skill or
   plan, say in the reply that no leak scan was run.
10. **Stage only your files**, by name: `git add <page> <its figures> <each navigation file>`. Show
    `git status` and `git diff --cached --stat`. Add one dated line to the project's
    `logs/decisions.md` saying what was put where. Stop here.
11. **Commit only when the person asks**, with a message naming the page and the data-to date. Never
    push: tell them the command and leave it to them.

## Outputs

In the wiki clone, staged and not committed: the page; its figures, in its own folder or in
`.attachments/`; and the navigation, one changed file on GitHub and two on Azure DevOps. In the project:
`logs/wiki_check.csv` (`page,level,problem`) and the line in `logs/decisions.md`.

## Rules

- Never push, never commit unasked, never `git add -A` or `git add .`, never rewrite history.
- Never touch pages you were not asked to change, beyond the one navigation line.
- No personal data: no names, contact details, record identifiers, `_row` values or free text about
  people; no home folder paths, machine names, keys or internal addresses.
- Nothing from `private/`, `data/raw/` or `logs/` goes into the clone.
- Images are files in the clone. Never link an image from another site or from your disk.
- An unchecked report is published only with "Draft" in its status line.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

`check_wiki.py` checks the rules with a name. One that fires ends the run: exit 1, the first line
`STOP <name>: ...` (`logs/wiki_check.csv` is written all the same). Only `page-too-large` can be accepted:
a person adds it to `"accept"` in the config. Never add it yourself.

- `leak`: the check reports 1 or more leaks, or the scan of step 9 does. Do not delete the line and
  carry on: find how it got there.
- `check-failed`: any other FAIL. `page-too-large`: over 10 images or 200 KB. Split it, and ask how.
- The clone has uncommitted changes, or the page already exists with edits you did not make.
- A table to be shown has a group of fewer than 10 records and `disclosure-check` has not seen it.
- The wiki's conventions cannot be told from its pages: fewer than 2 pages to copy from.
- A figure is an SVG, the wiki does not show them, and no route to a PNG works here.

## Next

The person reviews the staged diff, commits and pushes. `data-project-layout` to snapshot the project.
