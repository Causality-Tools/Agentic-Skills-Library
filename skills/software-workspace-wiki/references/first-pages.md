# The pages of a software workspace's wiki

Read at steps 3 and 4 when building, and in Keep true when a page from this set is missing or a decision is
found unrecorded. What each page owns, how it opens, where its content comes from, and what it must not hold.
Propose a page only if it has a source, or an owner who has agreed to write it, and would not be mostly gaps.
A small true wiki beats a large hollow one.

## The set

| Page | Owns | Written from | Must not hold |
|---|---|---|---|
| Home | What the product is, in one paragraph; its principles; one line per page saying what is there | Every other page, so it is written last | Detail that belongs to another page; news |
| Goals | What the product is for, for whom, what it will not do, how success is judged | A brief, a README's opening, the person's answers | Tasks (they are backlog); wishes with no owner |
| How we work | How work is agreed, built, reviewed, tested and released; iteration length; branches; what "done" means; who decides | `CONTRIBUTING`, the assistant's instruction file, pull request templates, the person | Tool manuals; one person's habits stated as rules |
| Wiki conventions | How this wiki is kept | `assets/Wiki-Conventions.md`, filled in | Anything about the product |
| Architecture | The main parts, how they talk, where data is kept, what each part runs as (a process, static files, a database); a link to each component page | READMEs, manifests, config, compose and infrastructure files, decision records | Which environment runs what (Pipelines and environments owns it); a new diagram (use `architecture-diagram`); plans stated as parts |
| One per component | What it is, what it does today, where its code is, how to run and test it, what it depends on, its state | That component's README and code, checked | The README pasted whole; planned work stated as a feature |
| Pipelines and environments | Each pipeline: file, trigger, stages, what it deploys to which environment; each environment and how it is reached (a pipeline, or by hand) | The pipeline files | Secrets, host addresses of private machines |
| Decisions | Each decision, in one form, numbered and dated; or the list of decision records kept in a repository | Decision records, commit messages, READMEs, notes the person pointed to | Proposals not yet decided; discussion |
| Backlog and delivery | Where the backlog is and how it is run; the current iteration, its dates and goal; the open epics; the last release | The tracker or its export, tags, the changelog | A second copy of a tracker's items; assignees' names |
| Runbooks | One line per operational task, linking to its runbook | Runbook files found; each new one is written with `runbook` | Untried steps presented as a procedure |
| Glossary | The project's own terms, one line each | Terms used on 2 or more pages or defined in a source | Dictionary words; terms used once |
| Index | Every page, grouped by what a reader wants | The agreed structure | Anything that is not a link |

Leave out the glossary under 5 terms: define each term where it is first used. Give Pipelines and environments
a page of its own when there are 2 or more pipelines or 2 or more environments (one released by hand counts);
otherwise it is a section of How we work. Leave out Runbooks when none exists.

The names in the set are subjects, not file names. In Keep true, a page that already owns a subject keeps its
name: an existing `Backlog.md` is the Backlog and delivery page.

**Overview pages** (Home, Architecture, How we work) may name a fact in a few words and link to the section that
owns it. They do not restate its detail: commands, versions, settings and lists live on the owning page.

## How a page opens

A reader decides in two lines whether they are on the right page. Open with one or two plain sentences that say
what the page holds and, where it helps, what it does not hold and where that is. Examples of the shape, not the
words:

- Decisions: "The decisions this project has taken, newest last. Each stands until a later one replaces it."
- Backlog and delivery: "The backlog is kept in <tracker>. This page says how it is run and what is in flight."
- A component: "<Component> is <what it is, in a clause>. It <does what> for <whom>. Code: `<repo>/<path>`."

Pick one opening style for the whole wiki, a plain sentence or a title heading then a sentence, and write it on
the conventions page.

## Component pages

One page per thing a reader would ask about by name: a service, an app, a library, a worker, a data flow. Not one
page per repository when two repositories are one component, and not one page per folder.

1. What it is and who uses it, from the README's opening, checked against what the code does.
2. What it does today: working behaviours, each done by the code (a test that checks it confirms it; see
   `survey.md`). A behaviour whose backlog item is not done, or that has no code, goes to the backlog, not here.
3. Where it lives: repository, main folders, the entry point.
4. How to run and test it: the commands, copied only after confirming they exist (a script in the manifest, a
   target in the build file). A command that could not be confirmed is a gap.
5. Runtime and versions, from the manifest and the pipeline, not from the README alone.
6. What it depends on and what depends on it, as links to the other component pages.
7. Its state, in a sentence: in use, in trial, being replaced.

## Backlog and delivery

The backlog stays in its tracker. The page holds what changes slowly: where the tracker is, the states items
take (their order only if a source gives it), the current iteration with its dates and goal, the open epics or
features (in flight or not started) each with its state, and the last release with its date. Iteration length
and what done means are owned by How we work: link there. Items are counted, not listed. Counts from an export
say the export's date ("counts are from the backlog export of <date>"): that names a source, it is not history.
Where the project keeps its backlog as a wiki page and has no tracker, that page is the backlog: keep its states
true from the source the project names.

## Decisions found in records, commits and notes

A decision is a choice between options that someone with the right to choose made. Where the project's rules say
which decisions are ADR files and which are wiki entries, follow them. Otherwise, ADR files in a repository are
the home of the decisions about that repository. The wiki's decisions page lists each record (number, title,
status, and where the file is: a path each, or the folder once above the list) and copies none. Decisions with
no file are written as entries on the decisions page. For each one found:

- Write it as one entry, in the order they were taken, in the layout below unless the project already has one.
- Take the date from the source: the date in the note, or the commit date. A choice the source records as made
  is "accepted". Take who decided only if the source says.
- A part the source does not give is written "Not recorded". One gap line under the entry's status line names
  every missing part and who could supply it.
- "Considered and turned down" holds only options the source names. The option the decision dropped or replaced
  counts, with the source's reason. An option the source does not mention is never added. If it names none,
  write "None recorded".
- If a later source reverses an earlier decision, write both: the later one says what it replaces.
- A choice still argued about is not a decision. List it in the reply as open.
- How firmly it is held: "firm" or "a preference for now" only if the source's words support it ("for now",
  "until", "we can revisit" mean a preference). Otherwise it is a missing part.

Layout of an entry, where the project has none:

```
## D-<number>: <the decision as a short statement>

**Status:** accepted, <date>. **Decided by:** <role or name>.

**Context.** <the situation at the time, as facts>
**Decision.** <one sentence>
**Reason.** <why this option>
**Considered and turned down.** <each option the source names, with why not>
**Amends or replaces.** <earlier entries, or None>
**How firmly held.** <firm, or a preference for now>
**Reopen when.** <something a person could observe>
```

## The sources register

`wiki-sources.csv`, in the workspace folder, never in the wiki. One row per section written; an index has no
headings, so one row per group changed. Columns: `page`; `section` (the heading, or `opening`); `says` (the claim
in a few words); `source` (file and line, commit, or export and item id); `checked_against` (a code path, a
manifest, a pipeline file, or empty); `approved_by` and `approved_on`, filled only from a person's own words,
never by Claude for itself.

A section this run wrote with no row is a section with no source: make it a gap or leave it out. Sections this
run did not touch get no row.

## The proposal

Show it as a table and wait:

| Page | File | Owns | Sources | Gaps |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |

Pages already in the clone are kept: the proposal gives each the subject it owns, or lists it for the person
to decide. Under the table: the index as it would read, the kind of wiki, the opening style, the size limit,
where decisions, images and runbooks go, and the questions still open. A page that would pass the size limit
when first written is a question in the proposal, not a page. One round of changes is normal. Write nothing
before the yes.

## Grouping the index

Group by what a reader wants, not by who wrote it. Three or four groups are enough, for example: the plan (goals,
backlog and delivery, decisions), the product (architecture, one page per component), running it (pipelines and
environments, runbooks), and how the project is run (how we work, wiki conventions, glossary). Home sits above
the groups.
