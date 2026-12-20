# The two kinds of wiki, and keeping one true

Read before writing the index, the conventions page, or any change. Copy what the wiki in front of you already
does; where its pages do not settle a point, use these rules. Never mix the two kinds.

## Both kinds

- A wiki is a Git repository of Markdown files, worked in its local clone on its own default branch. Never
  create or clone one without being asked: the person creates it on the host and clones it.
- One page per file. The file name is the page title with a hyphen for each space.
- Links between pages and to images are relative. A link to another site is written in full. A file in the
  workspace (an export, a proposal) is linked by an address a reader can open; with none, named as its path in
  code, `proposals/<file>.md`.
- Images are files committed to the wiki, PNG by default, each with alt text. A customer's logo needs that
  customer's permission, like their name on a public page.

## GitHub wiki

| Point | Rule |
|---|---|
| Layout | One flat list of pages. A file may sit in a folder, but its name must be unique in the whole wiki |
| Landing page | `Home.md` |
| Index | `_Sidebar.md` at the top level: a Markdown list of links, grouped under short bold labels |
| File name | `What-We-Sell.md` is shown as "What We Sell". Avoid `/ \ : * ? " < > |` and `#` |
| Link to a page | By name, without the extension: `[Pipeline](Pipeline)` |
| Link to a section | `[Stages](Playbook#stages)`: lower case, punctuation dropped, a hyphen for each space |
| Images | A top-level folder with one sub-folder per page: `images/Pipeline/stages.png` |
| Branch | Usually `master` |

## Azure DevOps wiki

| Point | Rule |
|---|---|
| Layout | A tree. A page `Accounts.md` with sub-pages has a folder `Accounts/` beside it holding them |
| Landing page | The first entry of the top-level `.order` |
| Index | Every folder has a `.order` file: page names without `.md`, one per line, in display order |
| File name | A hyphen stands for a space. A hyphen that is part of the title is written `%2D`: `Sample%2DAccount.md` |
| Link to a page | From the wiki's top, starting with `/`: `[Pipeline](/Pipeline)`, `[An account](/Accounts/Sample%2DAccount)` |
| Images | `.attachments/` at the top level, each file prefixed with its page name |
| Table of contents | A line holding only `[[_TOC_]]` |
| Parent pages | Every folder needs the page of the same name beside it, with a sentence and links to its sub-pages |

Accounts suit a parent page and one sub-page each on Azure DevOps (`Accounts.md`, `Accounts/<Name>.md`), and
`Accounts` plus `Account-<Name>` pages on GitHub.

## The index

Group by what a seller wants, not by who wrote it. Three groups are enough: what we sell (What-We-Sell,
Ideal-Customer-Profile, Competitors, Objections), deals (Pipeline, Accounts and account pages, Proposals) and how
we sell (Playbook, Win-Loss-Lessons, Wiki-Conventions). Home sits above them. Every page is in the index exactly
once: on GitHub as a link in `_Sidebar.md`, on Azure DevOps as a line in its folder's `.order`.

## Keeping it true

1. **Learn this wiki's habits** from three or four of its pages: how a page opens, how links are written, where
   decisions go, the size limit (30 KB if none is named).
2. **Find the owning page.** The index lists pages by area; then search the pages for the term. One subject has
   one owning page. Two pages claiming it, or none: stop and ask.
3. **Read in slices.** List a long page's headings with their line numbers; read only the section needed.
4. **Change the owning page** to say what is true now, in its own voice. A fact is stated once; other pages link
   to it. No "previously", no "as of last week", no change log on a page: history is in the commit record.
5. **A change to how the team sells** (a stage, a criterion, a discount rule) is the definition owner's
   decision. Record it the way the wiki records decisions, saying what it replaces; never edit an old decision so
   that it means something new.
6. **Index and sizes.** Every page in the index. A page near its limit is trimmed to current state; it is split
   only when a list must go on growing (one page per account, for example).
7. **Links.** Every relative link and section anchor resolves; a renamed page is renamed everywhere it is
   linked; an image sits where the page expects it.
8. **Privacy before any commit.** Run the check script and the workspace's own checks. Search the changed pages
   for phone numbers, emails, addresses and keys.
9. **Commit only if the workspace's rules say Claude commits**, in the wiki's own repository, with a short message
   that says what changed and names no person and no figure. Never push.

## Who can read it

Ask before writing anything. A wiki only the sales team can read may hold account names, people by name and role,
prices and pipeline. A wiki partners, customers or the public can read holds none of those: stop and agree with
the person what it is for before going on.
