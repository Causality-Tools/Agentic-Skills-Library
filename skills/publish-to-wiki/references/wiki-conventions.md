# Wiki conventions

Copy what the wiki in front of you already does. Where its pages do not settle a point, use these rules.
The check script works out the kind of wiki from the clone; `"kind"` in the config overrides it.

## Both kinds

- A wiki is a Git repository of Markdown files. Work in the local clone, on its own default branch.
- One page per file. The file name is the page title with a hyphen for each space.
- Relative links only between pages and to images. A link to another site is written in full.
- Images are files committed to the wiki. PNG, JPEG and GIF are safe. Use SVG only if the wiki already
  shows one (see "A figure the wiki cannot show"), and keep each image under about 500 KB.
- The page has one title and one status line. A report brought in has its own of each: take them out.
  Both kinds of wiki show the file name as the page title, so a first `# Title` line shows the title
  twice unless the neighbouring pages have one too.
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
| Link to a heading | `[Limits](Monthly-Report-2026-11#limits)`: lower case, punctuation dropped, a hyphen for each space; a heading that repeats gets `-1`, `-2` |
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
| Link to a heading | `[Limits](/Reports/Monthly-Report#limits)`: lower case, a hyphen for each space |
| Images and files | `.attachments/` at the top level is one folder shared by every page, and where the web editor puts uploads: `![alt](/.attachments/Monthly-Report-trend.png)`. A page has no folder of its own there, so give files unique names, prefixed with the page name. If the wiki keeps images beside pages instead, follow it |
| Table of contents | A line holding only `[[_TOC_]]` |
| Notes | Blockquote alerts such as `> [!NOTE]` render as boxes |
| Diagrams | `::: mermaid` ... `:::` |

Adding a page changes two navigation files: its name goes in the `.order` of its folder, and the parent
page gains a link to it. If it is the first sub-page, create the folder and its `.order`, and make sure
the parent page exists. Never leave a name in `.order` without its page. Stage both files.

## Links to headings

The check resolves every `page#heading` and `#heading` link against the headings of the page it leads
to, and an `id` or `name` written as HTML in that page. A dead one is a FAIL.

- GitHub: the heading in lower case, punctuation dropped, each space a hyphen, `-1` and `-2` for repeats.
- Azure DevOps: the published rule and its own example disagree on punctuation (the rule turns each
  punctuation mark into a hyphen, the example drops some), so the check compares letters and digits
  only. It catches a link to a heading that is not there. It does not prove the exact spelling of an
  anchor whose heading holds punctuation: open such a link once in the wiki itself. This part was tested
  on invented pages only, not against a live Azure DevOps wiki.

## A figure the wiki cannot show

Every wiki shows PNG, JPEG and GIF. Where no existing page shows an SVG, make a PNG, by the first of these
that works, installing nothing:

1. Draw it again as a PNG with the script that drew it, if that script can write one.
2. macOS: `sips -s format png figure.svg --out figure.png` (part of the system).
3. A browser already on the machine (Chrome, Edge, Chromium), without a window:
   `<browser> --headless --screenshot=figure.png --window-size=<width>,<height> --force-device-scale-factor=2 file://<full path>/figure.svg`
   with the width and height the SVG states.

Then open the PNG and look: the whole figure, text readable, nothing cut off or blank. Keep the alt text.
Routes 2 and 3 were tried on macOS with one invented chart. Where none works, stop and ask: never link
the SVG from another site, and never publish a figure nobody has looked at.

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

## Options of the check

`check_wiki.py --in <clone> [--pages ...] [--config <file>] [--out <folder>] [--check]`: `--check` is accepted
and changes nothing, since the script only reads. Config keys, all optional: `kind` (`github` or `azure`),
`personal`, `wordlist`, `allow_domains` (email domains that are not a leak), `accept`.
