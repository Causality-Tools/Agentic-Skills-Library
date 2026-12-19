# Wiki conventions

Copy what the wiki in front of you already does. Where its pages do not settle a point, use these rules. The
check script works out the kind of wiki from the clone; `"kind"` in the config overrides it.

## Both kinds

- A wiki is a Git repository of Markdown files. Work in the local clone, on its own default branch. Do not
  create or clone one without being asked.
- One page per file. The file name is the page title with a hyphen for each space.
- Relative links only between pages and to images. A link to another site is written in full.
- Images are files committed to the wiki. A customer's logo is an image that needs that customer's permission,
  like their name.
- Words inside code spans and fenced blocks are not read by the check, so a page may show a word to avoid as
  `code` and a claim id in an example without tripping it.
- A claim id is written `[C-012]` as plain text, inside the sentence it supports.

## GitHub wiki

| Point | Rule |
|---|---|
| Layout | Pages are one flat list. A file may sit in a folder, but its name must be unique in the whole wiki |
| Landing page | `Home.md` |
| Index | `_Sidebar.md` at the top level, a Markdown list of links, grouped under short headings |
| File name | `Capability-Import-A-File.md` is shown as "Capability Import A File". Avoid `/ \ : * ? " < > |` and `#` |
| Link to a page | By name, without the extension: `[Messages](Messages)` |
| Link to a heading | `[Gaps](Claims-and-Proof#gaps)`: lower case, hyphens for spaces |
| Images | A folder at the top level, one sub-folder per page: `images/Story-Name/chart.png` |
| Branch | Usually `master` |

## Azure DevOps wiki

| Point | Rule |
|---|---|
| Layout | A tree. A page `Capabilities.md` with sub-pages has a folder `Capabilities/` beside it holding them |
| Landing page | The first entry of the top-level `.order` |
| Index | Every folder has a `.order` file: page names without `.md`, one per line, in display order |
| File name | A hyphen stands for a space. A hyphen that is part of the title is written `%2D` |
| Link to a page | Path from the wiki's top, starting with `/`: `[Messages](/Messages)` |
| Images and files | `.attachments/` at the top level, or beside the page if the wiki already does that |
| Table of contents | A line holding only `[[_TOC_]]` |

When adding a page: add its name to the `.order` of its folder; if it is the first sub-page, create the folder
and its `.order`, and make sure the parent page exists and links to it. Keep `Claims-and-Proof` at the top level.

## Who can read it

Ask before writing. A wiki only the team can read may hold approvers' names and the permissions table. A wiki
that customers, partners or the public can read holds roles in place of names, no permissions table beyond the
uses allowed, and nothing about price, pipeline or customers who have not agreed to be named. Permission
records themselves are kept outside the wiki, where the team keeps customer agreements.
