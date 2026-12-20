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

## Changing a wiki that exists

1. **Learn its habits** from three or four of its pages: how a page opens, how links are written, the size a page
   may reach (30 KB if nothing says). Where they differ from this page, the wiki's own habits win.
2. **Look before touching.** `git -C <wiki> status -sb`. If the clone is behind its branch or holds changes that
   are not yours, say so; never pull, switch branch or stash without a yes. If the folder is not a Git clone,
   say so and go on: read the files as they are, and say in the reply that no history or commit was checked.
3. **Find the owning page.** The index lists pages by area; then search the pages for the subject's words and
   list the files that match. Two pages owning one subject, or none, is a question for the person.
4. **Read long pages in slices**: list the headings with their line numbers, then read only the section needed.
5. **Change the owning page** to say what is true now, in its own voice. No "previously" and no change log:
   history is in Git. A fact is said once; other pages link to it.
6. **Keep the index whole.** A page added, renamed or removed changes `_Sidebar.md` or the `.order` in the same
   change, and every link to it.
7. **Check what you touched**: every relative link and section anchor resolves, each image is where the page
   expects it, and no page passes its size limit.

## Privacy before a commit

Search every changed page for people's names and contact details, host addresses, home paths, keys and the
customers on the withheld list, and run the project's own privacy check if it has one. In a wiki that people
outside the team can read, write roles, not names.
