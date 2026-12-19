# Wiki conventions

Copy what the wiki in front of you already does. Where its pages do not settle a point, use these rules.
The check script works out the kind of wiki from the clone; `"kind"` in the config overrides it.

## Both kinds

- A wiki is a Git repository of Markdown files. Work in the local clone, on its own default branch.
- One page per file. The file name is the page title with a hyphen for each space.
- Relative links only between pages and to images. A link to another site is written in full.
- Images are files committed to the wiki. PNG is the safe format. Use SVG only if the wiki already
  shows one, and keep each image under about 500 KB.
- Code spans and fenced blocks are not scanned for links, so examples of link syntax are safe in them.
- Formula syntax (`$...$`) renders on some wikis and not others. If no existing page uses it, write
  the formula in plain words or Unicode (≥, ×, ρ) instead.
- Re-publishing replaces the page's generated part and keeps what people wrote by hand. If the wiki
  marks generated blocks with comment markers, keep to them; otherwise ask before replacing a page
  that has changed since you last wrote it.

## GitHub wiki

| Point | Rule |
|---|---|
| Layout | Pages are one flat list. A file may sit in a folder, but its name must still be unique in the whole wiki, and its address ignores the folder |
| Landing page | `Home.md` |
| Navigation | `_Sidebar.md` at the top level, a Markdown list of links. `_Footer.md` is optional |
| File name | `Monthly-Report-2026-11.md` is shown as "Monthly Report 2026 11". Avoid `/ \ : * ? " < > |` and `#` |
| Link to a page | By name, without the extension: `[Monthly report](Monthly-Report-2026-11)` or `[[Monthly Report 2026 11]]` |
| Link to a heading | `[Limits](Monthly-Report-2026-11#limits)`: lower case, hyphens for spaces |
| Images | A folder at the top level, one sub-folder per page: `images/Monthly-Report-2026-11/trend.png`, linked as `![alt](images/Monthly-Report-2026-11/trend.png)` |
| Table of contents | None built in. Long pages open with a short list of links to their headings |
| Branch | Usually `master` |

Add the page to `_Sidebar.md` under the section it belongs to, in the list's existing order (newest
first for dated reports is usual). A page that no page and no sidebar links to cannot be found.

## Azure DevOps wiki

| Point | Rule |
|---|---|
| Layout | A tree. A page `Reports.md` with sub-pages has a folder `Reports/` beside it holding them |
| Landing page | The first entry of the top-level `.order` |
| Navigation | Every folder has a `.order` file: page names without `.md`, one per line, in display order. A page not listed is shown after the listed ones, in alphabetical order |
| File name | A hyphen stands for a space: `Monthly-Report.md` is "Monthly Report". A hyphen that is part of the title is written `%2D`: `Report-2026%2D11.md` is "Report 2026-11". Other characters a title may not hold as typed are encoded the same way, for example `%3A` for a colon |
| Link to a page | Path from the wiki's top, starting with `/`, or relative to the page: `[Monthly report](/Reports/Monthly-Report)` |
| Link to a heading | `[Limits](/Reports/Monthly-Report#limits)` |
| Images and files | `.attachments/` at the top level is where the web editor puts uploads: `![alt](/.attachments/trend.png)`. If the wiki keeps images beside pages instead, follow it. Give files unique names, prefixed with the page name |
| Table of contents | A line holding only `[[_TOC_]]` |
| Notes | Blockquote alerts such as `> [!NOTE]` render as boxes |
| Diagrams | `::: mermaid` ... `:::` |

When adding a page: add its name to the `.order` of its folder; if it is the first sub-page, create the
folder and its `.order`, and make sure the parent page exists and links to it. Never leave a name in
`.order` without its page.

## The status line

Open every published report page with one line a reader can trust at a glance:

```
> **Data to:** 2026-11-30 · **Published:** 2026-12-02 · **Status:** Draft, not yet checked by a person · **Source:** outputs/data-report/2026-11-30/report.md
```

## What the leak check looks for

Email addresses (except the domains listed in `allow_domains`), phone numbers, home folder paths,
placeholders and empty values (`TODO`, `{{...}}`, `NaN`), a `_row` or personal column in an attached
table, and every value in the private word list. It reports counts and line numbers, never the text.
It cannot recognise a name it was not given: build the word list from the personal columns of the
source tables, keep it in `private/`, and delete nothing from it to make the check pass.
