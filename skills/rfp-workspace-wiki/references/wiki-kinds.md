# The two kinds of wiki

Both are Git repositories of Markdown files, worked in a local clone or a folder the person names. Use the kind the
host uses, and never mix the two. When building a wiki, write its kind on Home under "Keeping this wiki"; a wiki
that exists keeps its Home as it is. Nothing here needs Git to read or write a page; committing is the project's
rule to give.

## Both kinds

- One page per file. The file name is the page title with a hyphen for each space: `Compliance-Matrix.md`.
- Links between pages and to images are relative. A link to another site is written in full.
- Images are files committed to the wiki. Text inside code spans and code blocks is shown as written.

## GitHub wiki

| Point | Rule |
|---|---|
| Layout | One flat list of pages. A page name must be unique in the whole wiki |
| Landing page | `Home.md` |
| Index | `_Sidebar.md` at the top: links grouped under short bold labels; `assets/pages/_Sidebar.md` is the template |
| Link to a page | By name, without the extension: `[Timeline](Timeline)` |
| Link to a section | `[Evaluation](Requirements#how-proposals-are-evaluated)`: lower case, punctuation dropped, a hyphen per space |
| Images | `images/<Page-Name>/<name>.png` |
| First page | The wiki's repository exists only once a first page is made on the host. The person does that, then clones it |

## Azure DevOps wiki

| Point | Rule |
|---|---|
| Layout | A tree. A page with sub-pages has a folder of the same name beside it. For one bid, the pages usually sit at the top level, or under one parent page named for the bid |
| Landing page | The first entry of the top-level `.order` |
| Index | Every folder has a `.order` file: page names without `.md`, one per line, in display order. Use the sidebar template's order |
| File name | A hyphen stands for a space. A hyphen that is part of the title is written `%2D` |
| Link to a page | From the wiki's top, starting with `/`: `[Timeline](/Timeline)`, or relative to the page |
| Table of contents | A line holding only `[[_TOC_]]` |
| Images | `.attachments/`, each file prefixed with its page name |
| Parent pages | Every folder needs the page of the same name beside it, with one or two sentences and links to its sub-pages |

## Grouping the index

Group by what a reader wants: what the buyer asked (received documents, requirements, clarifications, timeline),
our response (compliance matrix, answers, pricing notes, submission checklist), the team (decisions, team, and
lessons once there is a result). Home sits above the groups.
