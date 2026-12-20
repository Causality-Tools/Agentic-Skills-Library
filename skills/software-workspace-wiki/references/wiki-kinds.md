# The two kinds of wiki

Read when building, and in Keep true whenever a page is added, renamed or linked. Both kinds are Git
repositories of Markdown files, worked in a local clone. Pick the kind the project's host uses and write its
rules onto the conventions page. Never mix the two.

## Both kinds

- One page per file. The file name is the page title with a hyphen for each space, each word in the case the
  wiki's other file names use (`How-We-Work.md`, so `Pipelines-And-Environments.md`).
- Links between pages and to images are relative. A link to another site is written in full.
- Images are files committed to the wiki. PNG is the safe format.
- Text inside code spans and code blocks is shown as written, so link syntax may be quoted there safely.

## GitHub wiki

| Point | Rule |
|---|---|
| Layout | One flat list of pages. A file may sit in a folder, but its name must be unique in the whole wiki and its address ignores the folder |
| Landing page | `Home.md` |
| Index | `_Sidebar.md` at the top level: a Markdown list of links, grouped under short bold labels. `_Footer.md` is optional |
| File name | `How-We-Work.md` is shown as "How We Work". Avoid `/ \ : * ? " < > |` and `#` |
| Link to a page | By name, without the extension: `[How we work](How-We-Work)` |
| Link to a section | `[Checks](How-We-Work#checks)`: lower case, punctuation dropped, a hyphen for each space. A repeated heading gains `-1`, `-2` |
| Images | A folder at the top level with one sub-folder per page: `![alt](images/How-We-Work/flow.png)` |
| Table of contents | None built in. A long page opens with a short list of links to its sections |
| First page | The wiki's repository exists only once a first page has been made on the host. The person does that, then clones it |
| Branch | Usually `master` |

## Azure DevOps wiki

| Point | Rule |
|---|---|
| Layout | A tree. A page `Product.md` with sub-pages has a folder `Product/` beside it that holds them |
| Landing page | The first entry of the top-level `.order` |
| Index | Every folder has a `.order` file: page names without `.md`, one per line, in display order. A page not listed is shown after the listed ones |
| File name | A hyphen stands for a space. A hyphen that is part of the title is written `%2D`: `Sign%2Din.md` is "Sign-in". Other characters a title may not hold as typed are encoded the same way |
| Link to a page | From the wiki's top, starting with `/`: `[Sign-in](/Product/Sign%2Din)`. Or relative to the page |
| Link to a section | `[Checks](/How-We-Work#checks)` |
| Images | `.attachments/` at the top level, where the web editor puts uploads: `![alt](/.attachments/Product-flow.png)`. Prefix each file with its page name |
| Table of contents | A line holding only `[[_TOC_]]` |
| Parent pages | Every folder needs the page of the same name beside it. Give it one or two sentences and links to its sub-pages |

When a group of pages has a parent (Architecture, with one page per component under it), the parent page owns
the overview and the sub-pages own the detail. How to group the index is in `first-pages.md`.
