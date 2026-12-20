# The website pages

What the five pages about the site (`Site-Pages`, `Search-Basics`, `Site-Build-and-Publishing`, `Site-Backlog`,
`Legal-and-Accessibility`) own, and where in a workspace their facts are found. Read at the survey and
again before writing these pages. Every fact here is read from a file in the workspace and checked against it;
what no file shows is a gap, never a guess from how sites are usually built.

## Where to look

| Subject | Look in |
|---|---|
| The map | `.claude/ai-project.md`, if AI Transformation wrote it: the website repository, the wiki, the backlog |
| Site pages | The content folder (`content/`, `src/pages/`, `pages/`, `_posts/`, `docs/`) or HTML files; never build output (`public/`, `dist/`, `_site/`, `build/`, `out/`) or templates (`layouts/`, `_includes/`, `partials/`, `components/`) |
| A page's address | Its path and the generator's rules, or `slug`, `permalink` or `url` in its front matter |
| Title and description | Front matter `title`, `description` or `summary`; in HTML `<title>` and `<meta name="description">`; the template that adds the site's name |
| Generator and version | `package.json`, `config.toml` or `hugo.toml`, `_config.yml`, `astro.config.*`, `next.config.*`, `.eleventy.js`, `docusaurus.config.*`, `gatsby-config.*`; the lock file for the exact version |
| Commands | `package.json` scripts, a `Makefile`, the README. Write a command only once it is found there |
| Build and deploy | `.github/workflows/*.yml`, `azure-pipelines.yml`, `netlify.toml`, `vercel.json`, `staticwebapp.config.json`, `firebase.json`, a `Dockerfile` |
| A CMS | `admin/config.yml`, `sanity.config.*`, a `tina/` folder, a CMS client package in `package.json` |
| Indexing | `robots.txt`, a sitemap file or plugin, `noindex` in front matter or a template |
| The backlog | The tracker the map names; else a backlog file (`*.csv`, `BACKLOG.md`, `TODO.md`) or the repository's issues |
| Brand and voice | A brand, voice or style note in the workspace |
| Legal and accessibility | Pages named privacy, cookies, terms, legal, imprint or accessibility; a consent script and its settings; a note where the team states a standard it holds itself to |
| Proof | Release notes, product documentation, measurement notes, permission records, research |

Say which branch and commit of the website repository was read. If it is not a Git clone, say so, list its
files directly, and write "read from the copy in the workspace on <date>" in place of a commit. What the live site
shows may differ: the wiki describes the repository unless the person says otherwise.

## Site-Pages: the inventory

Copied from `assets/Site-Pages.md`. One row per page the site publishes, found by listing the content folder,
never from memory or a sitemap alone.

| Column | Holds |
|---|---|
| `page` | The address a visitor sees, `/pricing` |
| `file` | The path from the repository's top, `content/pricing.md`: the key the check matches on |
| `owner` | The role that answers for the page's words. `Gap` if nobody is named |
| `purpose` | What a visitor learns or does there, in one line |
| `audience` | One of the audiences on `Audiences`, or `all`; with no such page, the reader the page itself names, or `Gap` |
| `topic` | The one subject a visitor would search for to land there. Two pages never share one |
| `claims` | The ids of every claim the page makes, `C-001, C-004`, or `none` |
| `state` | `live`, `draft`, `redirect` or `retiring`, as the repository shows it |

Fill `claims` as `claims-register.md` says under "Claims the live site already makes". A page with no claims
says `none`. The check fails a page whose superlative, figure or quotation is in none of its row's claims: the
word, each number in the sentence, or the quoted words must appear in one of them. A redirect or a page held only in a CMS has `file` blank and says why in `purpose`.

When a site file is added, renamed or removed (`git -C <site> log --name-status` since the wiki last changed; without Git, compare the listing with the rows), its
row follows: added, renamed or taken out. A page taken off the site loses its row; its claims stay in the
register only if another page uses them, and are otherwise noted as unused.

## Search-Basics

Owns how the team means pages to be found, and only what can be checked in the workspace:

- One topic per page: the `topic` column of `Site-Pages` is the list; this page says the rule.
- Each page has its own title and description; where they are set (front matter or template) and how the
  template builds the title.
- What the site tells search engines: `robots.txt`, the sitemap, pages marked `noindex`, as the files show.
- The words the audiences use, from `Audiences`, against the words the pages use.

No ranking, traffic or keyword figure without the report it came from, and no promise of a ranking. The check
lists pages with no title or description, shared titles or descriptions, and shared topics: those go in the
reply and, if the person wants them fixed, on the backlog, not as a list on this page.

## Site-Build-and-Publishing

Owns how a change reaches the live site, in this order:

1. The repository, its default branch, and who may merge to it if the repository says.
2. The generator and its version.
3. The commands to install, run on one's own computer and build, each confirmed in the scripts or Makefile.
4. The pipeline: its file, what starts it (a branch, a pull request, a schedule, by hand), its steps, where it
   publishes as its config names it, and any approval gate.
5. Previews of a change before it goes live, if the config sets them up.
6. The CMS, if any: which content lives there, who can publish, and that the wiki cannot see that content.
7. How to undo a release, only if a file or the person says.

A secret the pipeline needs may be named; its value never. No internal host address, key or private address
in a wiki anyone outside the team can read. Each fact goes in `wiki-sources.csv`, at the workspace's top, in Build
and Keep mode alike: `source` is the file it came from, `checked_against` the commit read (or "copy read
<date>"), and `approved_by` and `approved_on` stay blank until a person confirms it. A fact about running the site
needs no approval to be written.

## Site-Backlog

Owns where the site's backlog of content and changes lives, how an item becomes live (who writes, who approves
its claims, who publishes), and which open items wait on a claim. It is not a copy of the tracker: link to it,
say how it is run, and list only items that rely on a claim (with the id) or are blocked by a gap. An item that
would add a claim to the site is blocked until its register row is approved. Changes this skill found the site
needs (a claim with no proof, a page with no description) are proposed here for the person to add; never add
or change an item in a tracker without their yes. Where `content-calendar` keeps the publishing plan, link to
its `Content-Plan` page.

## Legal-and-Accessibility

Owns the notes that apply to the site, from what the workspace states:

- The legal pages the site has (privacy, cookies, terms, imprint), with their files and owners.
- Consent: what the code shows the site does before and after a visitor agrees.
- Wording the team requires beside claims (prices, results, comparisons), from the note where it says so.
- The accessibility statement, and any standard the team says it aims at, with the source.

A standard is met only with an assessment as proof, entered in the register as a claim with its date and scope.
Never state that a law applies, or that the site complies, from general knowledge: write a gap for the role
that owns legal sign-off. This page records; it is not legal advice.

## How the check reads these pages

`Site-Build-and-Publishing`, `Site-Backlog` and `Search-Basics` hold facts about running the site, not claims to
buyers: their sources go in `wiki-sources.csv` and the check reads their ids, index entries, placeholders and
names, not their wording (`operations_pages` in the config names them). `Site-Pages` and
`Legal-and-Accessibility` are read like every marketing page: what the site tells the public needs a claim.

## The check's settings

`config/marketing-website-workspace-wiki.json`, at the workspace's top and never in the wiki. Every key is
optional: with no setting needed, run the check without `--config`. Write the file, in either mode, when the first
setting is needed (usually `withheld`), and run the check from the workspace folder: the paths in it are read
from there. A `--config` that names a missing file stops the check.

| Key | Holds | How to choose it |
|---|---|---|
| `withheld` | A file under `private/`, one name per line: customers who may not be named | Every customer the sources name with no recorded permission to be named, whether they declined or have not answered, plus any the person names. The check fails a wiki page or file name that names one, and gives WAIT for a site page |
| `site_pages` | Globs from the repository's top, `["content/**/*.md"]` | Only when the check lists files that are not pages (a brand note in `docs/`) or misses pages |
| `extra_words` | More words to treat as superlatives, `["seamless"]` | The words the brand or voice note bans |
| `allow_phrases` | Harmless phrases the check would catch, `["best practice"]` | Agreed with the approver, one by one |
| `operations_pages` | Pages whose wording is not read as claims | Leave the default unless the wiki names these pages differently |
| `kind`, `register`, `inventory` | `github` or `azure`; the register's and the inventory's page names | Only when the wiki differs from the defaults |
