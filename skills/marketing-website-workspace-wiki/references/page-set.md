# The page set

Start from these pages and drop what the site does not need. One subject has one owning page; other pages link
to it and do not repeat it. File names are for a GitHub wiki; in an Azure DevOps wiki the capability and story
pages sit in folders under `Capabilities` and `Customer-Stories`. Keep the names `Claims-and-Proof`, `Messages`,
`Positioning`, `Customer-Stories` and `Content-Plan`: other skills read those pages by name.

| Page | Owns | Built from |
|---|---|---|
| `Home` | Where everything is, by section, and who approves claims | The agreed structure; written last |
| `What-It-Is` | The product the site sells, in one paragraph | The survey; the position, once agreed |
| `Audiences` | Who the site is for, and each audience's problems | The interview; research or notes the person supplies |
| `Positioning` | The one-sentence position, the alternatives, what is different | `positioning-messaging`, or what the person has agreed |
| `Messages` | Three or four numbered messages (`M1`...) with proof points, per audience | `positioning-messaging`, or what the person has agreed |
| `Claims-and-Proof` | Every claim, its proof, source and approver; the gaps | The survey and the approver |
| `Site-Pages` | Every page the site publishes: owner, purpose, audience, topic, claims | The website repository (see `website-pages.md`) |
| `Capability-<Name>` | One thing the product lets a customer do | Code, documentation, release notes |
| `Questions-and-Objections` | What buyers ask and doubt, with honest answers | The interview; the survey's limits |
| `How-We-Compare` | The product beside the alternatives, sourced and dated | Public sources, with the date read |
| `Voice-and-Wording` | How the site sounds; words to use and to avoid | A brand or voice note; the interview; the site's own pages |
| `Customer-Stories` | The list of stories, and who may be named for what | `case-study` and its permission records |
| `Story-<Name>` | One customer's story | `case-study` |
| `Search-Basics` | How pages are meant to be found: one topic each, titles, descriptions | The site's templates and pages (see `website-pages.md`) |
| `Site-Build-and-Publishing` | How a change reaches the live site | Build config, pipeline files, CMS config (see `website-pages.md`) |
| `Site-Backlog` | Where the backlog of content and changes lives, and what in it waits on a claim | The tracker or backlog file (see `website-pages.md`) |
| `Legal-and-Accessibility` | The legal pages, notices and accessibility statement the site has | What the workspace states (see `website-pages.md`) |
| `Content-Plan` | Only where `content-calendar` keeps one: what is published when | `content-calendar` |

Write them in this order: `Claims-and-Proof` and `Site-Pages` first, since every other page leans on them; then
`What-It-Is`, `Audiences`, the capability pages, `Questions-and-Objections`, `How-We-Compare`,
`Voice-and-Wording`, `Customer-Stories`, then `Search-Basics`, `Site-Build-and-Publishing`, `Site-Backlog` and
`Legal-and-Accessibility`; `Home` and the index last. `Positioning` and `Messages` come from
`positioning-messaging`; without it, record only what the person has already agreed and say on the page that the
rest is not yet agreed.

In Keep mode, the pages of this set the wiki lacks are proposed on screen, each with its sources and gaps, only
where the workspace has a source for it; none is written until the person agrees. With no one to answer, the
proposal goes in the reply.

## What each marketing page holds

**What-It-Is.** One paragraph of four or five sentences: what it is (the category a buyer would recognise), who
it is for, the job it does, what is different about how it does it, and one proof. Then one line each on what
it is not and what it needs to run. Every factual sentence carries a claim id.

**Audiences.** One section per audience, at most four. For each: who they are (role and setting, never a named
person), the job they are trying to do, what makes it hard today, what they use instead, what they would search
for or ask, and who else has a say in buying. Say where each statement came from: research, the person's
experience, or an assumption still to be tested. An assumption is labelled as one.

**Capability pages.** One per capability, named for what the customer gets done. In this order: the job in the
customer's words; what the product does, step by step as a user sees it; what it needs and its limits; the
edition or version it is in; the proof (claim ids); a link to the documentation. State the limits plainly: a
buyer who finds a limit later trusts nothing else on the page. A planned capability has no page until it ships.

**Questions-and-Objections.** One heading per question, in the buyer's words. Answer in two or three sentences,
beginning with the direct answer, including "no" and "not yet". Group by subject: fit, price, security and
data, set-up, support, the future. Where the honest answer is a weakness, say what a customer does about it.

**How-We-Compare.** Begin with the alternatives buyers really consider, including doing nothing and doing it by
hand. One table per comparison: the same rows for each side, each cell a fact with its claim id, the public
source and the date it was read under the table. A section "Where the other choice is better" for each. No
opinion words about a competitor, no claim about its future, and no comparison with a version that is not its
current one. Give the page's claims a `review by` date.

**Voice-and-Wording.** How the site speaks (three or four traits, each with a do and a do not), taken from the
team's brand or voice note where there is one, and otherwise from the person, never made up; the product's name
and how it is written; terms to use for each idea, and the internal names customers never see; words to avoid,
each in a code span with what to write instead; the rules for claims in one paragraph, linking to the register.
Always in the list of words to avoid: superlatives and absolutes with no proof.

**Customer-Stories.** A table of stories (story, what it shows, which messages it supports, which uses are
allowed) and a table of permissions (`permission id`, customer or "anonymised", uses allowed, wording asked for,
given on, review by, where the record is kept). Customers who declined are not named anywhere in the wiki.

## The index

`Home` lists every page under five headings (the product, what we say, proof, the site, making changes) and
names the approver of claims. `_Sidebar.md` repeats the list as links, in the same order. In an Azure DevOps wiki
each folder's `.order` lists its pages. A page the index does not list fails the check.

## Size

Keep each page under 30 KB unless the project names another limit. A page that grows past it is trimmed to
what is true now. The register and the inventory are the pages that may be split, by subject or site section,
when they pass about 150 rows; the check reads one register page and one inventory page, so say so first.
