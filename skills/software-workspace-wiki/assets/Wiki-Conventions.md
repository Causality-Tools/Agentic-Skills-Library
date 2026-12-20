How this wiki is kept. Anyone who changes a page, a person or an assistant, follows this page. Where it is
silent, copy what the nearest page does.

## What this wiki is for

<One sentence: what a reader comes here to find out.> It is read by <who>, and <can / cannot> be read outside
the team.

## Pages

- **One subject, one page.** A fact is stated on the page that owns it. Other pages link to that page.
- **Current state, not history.** A page says what is true now. What it used to say is in the commit record.
- **A page opens with** <one or two plain sentences saying what the page holds / a top heading with the page
  title, then one sentence>. <GitHub: a long page opens with a short list of links to its sections / Azure
  DevOps: a long page has `[[_TOC_]]` under its opening>.
- **Size.** A page stays under <30> KB. A page near the limit is trimmed to current state. It is split only
  when a list must go on growing.
- **Spelling and voice.** <British / American> spelling, plain words, short sentences, present tense.
- **Every page is in the index**: <`_Sidebar.md`, under the group it belongs to / its folder's `.order` file>.
- **File names.** The page title with a hyphen for each space<; on Azure DevOps a hyphen in the title is
  written `%2D`>.

## Links

- To a page: <`[words](Page-Name)` / `[words](/Folder/Page-Name)`>. Never the full web address of this wiki.
- To a section: <`[words](Page-Name#section-name)`>, lower case, a hyphen for each space.
- To code: the path in the repository, as code: `<repo>/<path>`. To another site: the full address.
- To the backlog: <the tracker's address for the project, if a source gives it; otherwise its project and team
  by name. Never a single person's view>.

## Decisions

- Decisions live on <the Decisions page / one file each in a decisions folder>, <newest last / newest first>,
  numbered <D-001, D-002 ...>. <Architecture decisions are ADR files in `<repo>/docs/adr/`; the Decisions page
  lists each with its number, title, status and path, and copies none.>
- An entry has: context, the decision in a sentence, the reason, what was considered and turned down, what it
  amends or replaces, how firmly it is held and what would reopen it, the date and who decided.
- An old entry is never rewritten to mean something new. A change of mind is a new entry that says what it
  replaces. The old one gains only a line pointing to it.

## Diagrams and images

- Images are files in <GitHub: `images/<Page-Name>/<what>.png` / Azure DevOps:
  `.attachments/<Page-Name>-<what>.png`>. Never a picture loaded from another site.
- A diagram is kept as an editable source file beside the picture exported from it: <`flow.mmd` and
  `flow.png`>. Diagram kinds in use: <none yet / ...>.
- Every image has alt text that says what it shows.

## What the code decides

- A command, port, version, path or pipeline stage on a page is copied from the code or the pipeline file, never
  from memory or a README alone. Where they differ, the code wins and the page is changed.
- A component page lists only what the code does today. Planned work stays in the backlog.
- Runbooks are <one page each under Runbooks / files in `<repo>/docs/runbooks/`, listed on the Runbooks page /
  not written yet>.

## Gaps

What nobody could source is marked, not guessed, on a line of its own, written as a quotation:
`> **Gap:** what is missing - who or what could supply it`.

A gap is removed by writing the fact with its source, never by deleting the line.

## Privacy

<This wiki is public: no person's name, client, host address, home path, email or key on any page. / This wiki
is private to the team: no keys or passwords on any page.>

## Changing the wiki

- A new page, a rename or a new structure is proposed and agreed before it is written.
- <Who commits, and who pushes. For example: changes are committed locally with a one-line message; the
  maintainer pushes.>
- Checks before a commit: <links, anchors, index and sizes with the wiki health check; the project's privacy
  check>.
