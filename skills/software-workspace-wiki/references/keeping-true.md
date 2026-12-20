# Keeping the wiki true

Read at step 5 in Keep true mode. The wiki exists; the job is to find what it says that is no longer true, what it
should say and does not, and to change the page that owns each subject.

## Learn this wiki's habits first

From three or four existing pages, not from memory: how a page opens (a top heading, or a plain sentence), how
links are written, where decisions are recorded and in what form, how diagrams and images are kept, the size a
page may reach (30 KB if the project names none), and whether it has a conventions page. The rules for its kind
(index, file names, links and anchors) are in `wiki-kinds.md`.

**What wins.** The project's written rules first. Then the skill's Rules (one home for a fact, no copy of a
tracker's items, nothing invented, nothing private). Then this wiki's habits, which win over the skill's defaults
for form: page names, openings, link style, the layout of a decision entry or an ADR list. So a copied tracker
table is trimmed, but an ADR list that gives the folder once instead of a path per record stays as it is.

Also settle, before the first change: who can read the wiki (`survey.md`), and the project's own privacy check,
if it has one. With no conventions page, propose one from `assets/Wiki-Conventions.md`. Fill each `<slot>` from
the habits, the project's rules or the person's answers; a slot none of them fills becomes a gap line.

## Finding the owning page

The index (`_Sidebar.md`, or the `.order` files) lists pages by area. Then search the pages for the term and list
the files that match. A decision is one entry on the decisions page: search for its number or its theme. One
subject has one owning page; other pages link to it. Read a long page in slices: list its headings with their
line numbers, then read only the section needed. A subject no page owns is a row in the change list (a new
section, or a page from the set), not a stop. Two pages that both claim it are a stop.

## One change, or a refresh

- **One change** (a feature landed, a command was renamed, a choice was made): find the owning page, propose the
  change, make it. Then check the pages that link to that subject still agree.
- **A refresh** (bring the wiki up to date): check every page's claims against the sources, below: Home, How we
  work and the plan pages too, not only component pages. With history, start from what changed since the wiki
  last changed: the date of the wiki's last commit, then for each repository
  `git -C <repo> log --since=<that date> --name-only --oneline`, and the backlog items whose state changed since
  then. Pages that name a changed file, command or component come first. Without history, check every page in
  turn, component pages first.

## Claims and what they are checked against

| A page says | Check it against | It is wrong when |
|---|---|---|
| A command (`npm start`, `make test`, `dotnet test`) | The manifest's scripts, the build file's targets | The script or target is not there |
| A port, path, route or setting name | Config files and the code's defaults | They differ |
| A runtime or version | The manifest's engines or target, the pipeline's set-up step, the latest tag | They differ |
| What a component does today | The code that does it; the backlog item's state | No code, or its item is not done: it is planned, and goes to the backlog |
| Nothing about a behaviour that exists | Code that does it (and its backlog item, if it has one, is done) | A shipped behaviour is missing from its component page |
| A data store, service or integration | Config, compose files, decision records | They differ, or a later decision replaced it |
| A pipeline's trigger, stages or environments | The pipeline files | They differ |
| The current iteration, open epics, the last release | The backlog source, tags, the changelog | They are older than the source |
| The decisions list | ADR files, and choices found recorded nowhere | A record is not listed, or a decision is not recorded |
| What the product does, on any page, Home included | The code | The code does not do it: treat it as a planned feature |
| A repository or folder name | The map, or the folders | Renamed, or not cloned |
| The index | Every page file | A page is missing from it, or an entry has no page |
| Links, anchors and images | Target files and headings | A target is not there |
| Anything about a person or client | The privacy rules | See Privacy, below |

**When sources disagree.** The code against a document (a README, a wiki page, a note): the code wins for what
the software does now. Change the page and report the difference; it is not a stop. A command, port, version,
path or setting found only in a README, with no code or config to confirm it, is not written as fact: leave it
off, or write a gap where the page needs it. Two sources of the same standing (a manifest and a changelog, two
documents, two decision records) that disagree on a fact a page must state: ask, with both sources, and gap that
fact. A fact found only in a decision record's context is written with the record named. Who can read the wiki
is settled by `survey.md`, not here.

A claim the code cannot show (a purpose, a team habit, a review rule) that no source confirms or contradicts is
left as it is and listed under "not checked". It is not removed or gapped without the person's yes.

## The change list

One row per section changed, in each group: several fixes to one section are one row, and a privacy fix has
its own row.

| # | Page | Section | It says | True now | Source | Change |
|---|---|---|---|---|---|---|

A section is one heading's text, or a page's opening; a new page is one row per heading it will have. Groups,
in this order: privacy; wrong now; missing; decisions to record; pages to add, rename or move; index, links and
sizes. Rows that touch the same section are written together. For each page of the set in `first-pages.md` the
wiki lacks: propose it if `first-pages.md` would (a source or an owner, and not mostly gaps); otherwise list it
under the table as left out, with why. Under the table: disagreements, open choices, and what was not checked.
Write nothing until the person agrees; they may agree some rows and not others. With no one to answer, follow
`unattended.md`.

**More than 15 rows: batches.** Put the pages in this order: pages with a privacy finding; component pages; plan
pages; the rest; Home last. Cut the order into batches of about 15 rows, at page boundaries. A new page, and its
index line, go in the batch of the first page that links to it. Every link must resolve once a batch is written:
where that needs a bigger batch, the batch grows. The person agrees the batches; each is written and checked
before the next.

## Making each change

- Change the page that owns the subject. Write what is true now, in the page's own voice. A fact is stated once;
  say it on its owning page and link from the rest. History belongs in the commit record, not in the page: no
  "previously", "as of last week" or change log.
- A component page gains a part from the list in `first-pages.md` only where a source gives it. A part no source
  gives is listed in the reply, not added as a gap on every page.
- A planned behaviour stated as a feature is removed from the component page; the backlog already holds it.
- A copy of the tracker's items on a wiki page is trimmed to what `first-pages.md` gives Backlog and delivery,
  once the person agrees; the tracker keeps the items.
- Add a row to `wiki-sources.csv` for each section this run wrote, with its source and what it was checked
  against. A section left unchanged gets no row.
- A gap's "who or what could supply it" names a role from the project's rules, a source, or "the team". It is a
  pointer, not a fact.
- A renamed page is renamed everywhere it is linked, and in the index.
- A page near its limit is trimmed to current state. It is split only when a list must go on growing.
- Use only kinds of diagram and markup the wiki already uses. A diagram that no longer matches the code is listed
  for `architecture-diagram`, never redrawn here.

## Decisions

- A hard or non-obvious choice made in this change becomes a new decision, in the form the decisions page
  already uses, saying what it amends or replaces.
- A decision found recorded nowhere (a README, a commit, a note) is proposed as an entry with only what its
  source says, the rest "Not recorded", following `first-pages.md`. The source file is never edited.
- Where decisions live as ADR files in a repository, this skill does not write there: it lists a missing record
  on the decisions page once the file exists, and names `decision-record` for a decision that has no file yet.
- Never edit an old decision so that it means something new. A change of mind is a new entry that says what it
  replaces; the old one gains only a line pointing to it.

## Privacy

In a wiki anyone outside the team can read, a person's name, an email address, a client, a host address, a home
folder path or a key on a page is a finding. A host address means a real machine's name or address; `localhost`,
`127.0.0.1` and reserved example domains in a code default are not private. A finding on a page is a privacy
row, not a stop: the detail is removed. Report it by page and line, never by repeating it. The change is to
remove the line, or to write a role in its place that a source or the
person names; a role nobody named is a question in the change list, not a fact on the page. The same search runs
over every changed page before any commit.

## The reply

Pages changed and why; gaps with who could fill each; disagreements; decisions found and still open; what was not
checked; and, for one change, anything seen out of date outside it, listed and left unchanged.
