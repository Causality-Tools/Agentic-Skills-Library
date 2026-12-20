# The page set

What each page of a bid's wiki owns, what it is written from, and the columns the checking script reads. Read it
before proposing a structure or writing a page. Propose a page only when it has a source or a named owner: a small
true wiki beats a large hollow one.

## The pages

| Page | Owns | Written from | Must not hold |
|---|---|---|---|
| Home | What the bid is, its stage, where things are, how the wiki is kept | Every other page, so it is written last | A date, a price, a requirement |
| Received-Documents | The index of the buyer's documents, with fingerprints | The received folder; received-on dates from `received.csv`, a covering message or the portal's notice | The documents' content; anything of ours |
| Requirements | The register: every requirement and question, the buyer's words, clause, mandatory or not; how proposals are evaluated | The buyer's documents and the clarification answers that change them | Our answers; paraphrase |
| Compliance-Matrix | For each requirement: where it is answered, comply or not, state, owner | The register, the drafts, the backlog's owners | Answer text; a "comply" no answer shows |
| Answers | Each draft: what it covers, its evidence, reused or new | The drafts, the evidence they cite, the library or earlier bid they came from | The answer text itself |
| Pricing-Notes | Figures a named person approved, with source: prices, costs, and cost inputs such as a supplier's quote | The pricing notes and the recorded approvals | Workings, drafts, a figure awaiting a decision |
| Clarifications | Questions asked, the buyer's answers, what each changed | The questions as sent, the buyer's published answers | Questions not yet sent; guesses at an answer |
| Decisions | Bid or no-bid, partners, approach, the team's own deadlines, approvals; who decided, their words, when | Notes, messages, minutes a person points to | Proposals; discussion; anything not decided |
| Timeline | Every date the bid must meet, as written, with its ISO time | The clauses and clarification answers that set them; decisions for the team's own | A date no source gives |
| Team | Names and roles, and who is responsible for what | The person's answer, the backlog's owners | Phone numbers, emails, addresses, anything personal |
| Submission-Checklist | What must be true before upload, from the buyer's rules and rule-outs | The instructions to bidders, the evaluation rules | The deadline (it links to Timeline) |
| Lessons | The result, the buyer's scores and feedback as given, keep and change | The buyer's letter, the debrief notes, `win-loss-review`'s output | A score worked out or guessed; another bidder beyond what the buyer published |

Lessons is proposed only once a result has come, and joins the index under the team's group when it is written.
Templates for every page are in `assets/pages/`, with the index in `assets/pages/_Sidebar.md`. On Azure DevOps
the same pages go in one folder or the top level, listed in `.order`.

## One home when the bid skills are in use

When the workspace keeps the library's bid files (`bids/<bid>/`, written by `rfp-intake`, `rfp-answer`,
`pricing-notes`, `rfp-review`, `win-loss-review`), those files own the facts and the wiki shows them. The page opens
"Shown from `<file>`; change that file, not this page." and is rewritten from the file whenever it changes.

| Bid file | Page that shows it |
|---|---|
| `received.csv` | Received-Documents |
| `matrix.csv`: `id`, `text`, `ref`, `mandatory` | Requirements (run the script with `--matrix`) |
| `matrix.csv`: `answer_file`, `status`, `owner`, `notes` | Compliance-Matrix |
| `matrix.csv` `evidence`, `answers/`, `supplied/index.csv` | Answers |
| `intake.md` dates; submission rules and rule-outs | Timeline; Submission-Checklist |
| `decisions.md` | Decisions, and Pricing-Notes for each price approval |
| `review/review-<n>.md` checklist | Submission-Checklist |
| `win-loss.md`, `win-loss-scores.csv` | Lessons |

Without those files, the page is the home of its subject.

## Columns and values

The script finds each table by its header. Keep these headers exactly; add a column only at the end.

| Page | Header |
|---|---|
| Received-Documents | `File`, `What it is`, `Received on`, `Bytes`, `SHA-256`, `Read in full` |
| Requirements | `ID`, `Requirement`, `Source`, `Mandatory`, `Changed by` |
| Compliance-Matrix | `ID`, `Answered in`, `Compliance`, `Status`, `Owner`, `Notes` |
| Answers | `Answer`, `Covers`, `Evidence`, `Reused from` |
| Timeline | `What`, `As written`, `ISO date and time`, `Source`, `Changed by` |
| Clarifications | `ID`, `About`, `Question`, `Asked on`, `Answer`, `Answered on`, `Source`, `Changes` |
| Pricing-Notes | `Item`, `Figure`, `Source`, `Status`, `Approved by`, `Approved on` |
| Team | `Name`, `Role`, `Responsible for` |
| Submission-Checklist | `Item`, `Source`, `State`, `Who` |

- **Ids.** A requirement keeps the buyer's number where it is safe as a file name; otherwise `R-01`, `R-02`. A new
  row takes the next unused id and sits where its clause falls: ids are never reused or renumbered.
  Clarifications `CQ-01`, decisions `D-01`.
- **Source.** `<file in the received folder>#<clause, page, sheet or cell>`. When a later document changed the
  row, both places, the first issue first: `<file>#4.2; <answers file>#Q5`.
- **Mandatory.** `pass-fail` where the buyer says failing it ends the bid ("will be rejected", "pass/fail");
  `yes` for must, shall, is required to, at least, no later than; `no` for should, may, desirable, preferred. A
  scored question with a minimum score ("a score of 1 or less will be rejected") is `yes`, not `pass-fail`: it is
  judged on quality, and its threshold goes under "How proposals are evaluated". A "must" clause in a group the
  buyer makes pass/fail (a heading "pass/fail requirements", or "a proposal that fails any of them will be
  rejected") is `pass-fail`. When a document mixes these
  words loosely, keep the buyer's word in the row and ask.
- **Answered in.** The answer's path in the workspace, in a code span, or a link to a wiki page; `-` while there
  is none. Every place named here is also a row on Answers.
- **Compliance.** `comply` (every part met), `partly` (say which part is not), `do-not`, or blank until a draft
  shows it. Never `comply` on a promise nobody has made.
- **Owner.** A name or role from Team; blank while the person is asked, with `owner asked` in Notes.
- **Order.** Compliance-Matrix rows follow the register's order, which follows the buyer's documents.
- **Status.** `open`, `drafted`, `gap` (waits for a person), `approved` (a named approval is recorded), `withdrawn`
  (the buyer removed it; the row stays).
- **Reused from.** `new`, an answer-library id, or the earlier bid's answer file. A reused answer is always marked.
- **Changes.** The requirement ids whose words in force a clarification changed, `Timeline` when it moved a date,
  or `none`. Detail that changes no words (where, how, which version) is `none`, and the compliance row's Notes
  names the clarification for the answer's owner.
- **Changed by.** Only a buyer's document. A correction of the wiki's own error leaves `-`.
- **Pricing status.** `approved` with a name and a date, or `awaiting` with the figure left blank.

## What goes where in the requirements

One row for each thing the buyer will read, score or check. Rules about how and when to submit (route, file types,
naming, language, how long the offer stays open) go on Submission-Checklist, each with its source; dates go on
Timeline. The evaluation split, scale, thresholds and rule-outs go under "How proposals are evaluated". Every clause
that says must, shall or the like is cited by one of these: the script lists the clauses that are not.

## How a page opens

One or two plain sentences: what the page holds, and where what it does not hold lives. Each template has its
opening. Pick one style for the whole wiki, the wiki's own if it has one.

## The proposal

Show it as a table and wait for a yes:

| Page | File | Owns | Sources | Gaps |
|---|---|---|---|---|

Under it: the index as it would read, the kind of wiki, who can read it, the buyer's time zone, which bid files
own which facts, and the questions still open. More than 15 pages in the proposal is a stop: agree a smaller set.

`wiki-sources.csv`, the register of what each section rests on, is described in `references/dates-and-sources.md`.
