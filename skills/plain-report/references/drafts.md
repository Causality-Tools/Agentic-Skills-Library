# Drafts, sources and the running log

Read when a tag, a source or the log is unclear. Every report skill in this category writes to this contract.

## A draft

A Markdown file copied from its skill's template, beside the folder's `sources.csv`. Front matter:

| Key | Holds |
|---|---|
| `kind` | The template's kind (`weekly-update`, `meeting-follow-up`, `ba-report`...); the check compares them |
| `title` | The document's title, plain words ("Weekly update, 15 to 19 December") |
| `date` | `YYYY-MM-DD`: the day the report speaks for |
| `audience` | `client` or `internal`. A client draft may cite only sources whose audience is `client` |
| `author` | The project manager or analyst who will send it |
| `marking` | The client's document marking, printed at the top and bottom of every page; left out if none |
| `version`, `subtitle`, `page` | Optional; `page` is `a4` (the default) or `letter` |

The template's own front matter also gives the budgets the style check applies (`prose_words`,
`sentence_words`, `cell_words`, `rows`, `items`). They are the template's: a draft never changes them.

In the body: `## ` headings from the template, in its order; `### ` for a sub-heading; paragraphs; `- ` and
`1. ` lists; pipe tables with the template's columns; a picture as `![caption](picture.png)` on its own line.
A template column written `Status {Green|Amber|Red}` takes only those words; the draft's header says `Status`.

## Tags

Every paragraph, list item and table row ends with a tag naming its sources: `{F-2}`, `{F-2, ACT-7}`. A line
from a meeting cites the transcript's lines: `{M-3:41}` or `{M-3:41-44}` (the `n` column of
`transcript.csv`). A line saying only "None" needs no tag. Tags stay in the draft and come out of the Word
copy.

## sources.csv and facts.csv

`id,kind,where,dated,audience,says`, one row per source.

| Column | Holds |
|---|---|
| `id` | `S-1` a document or message; `M-1` a meeting; `F-1` a fact a script counted |
| `kind` | `document`, `email`, `meeting`, `backlog`, `code`, `fact`, `person` |
| `where` | The path from the project folder, with `#` and a row, line or heading |
| `dated` | `YYYY-MM-DD` |
| `audience` | `client` or `internal`. An internal meeting, a team chat or a private note is `internal` |
| `says` | What the source says, in short, with its numbers: the check compares each number in the line with these |

A script that counts things writes `facts.csv` in the same columns, so its numbers are cited, never retyped.

## The running log

`project/log/`, in the project folder, never in a public repository. Rows are closed, never deleted.

| File | Columns |
|---|---|
| `actions.csv` | `id,action,owner,due,status,raised_on,source,visibility,closed_on,notes`; ids `ACT-1`; status `open`, `done`, `dropped` |
| `decisions.csv` | `id,decision,decided_by,decided_on,source,visibility,notes`; ids `DEC-1` |
| `asks.csv` | `id,ask,asked_by,asked_on,owner,status,answer,closed_on,source,visibility`; ids `ASK-1`; status `not started`, `in progress`, `done`, `declined` |

`source` cites where the row came from (`M-3:41`). `visibility` is `client` or `internal`. A report row whose
`Ref` is a log id must show the log's owner, due date and status; the fact check compares them.

## people.csv

`project/people.csv`: `name,organisation,side,role`, one person a row, `side` `client`, `ours` or `other`.
An optional `pronouns` column (`she/her`, `he/him`, `they/them`) holds what each person has said they use;
without it a report uses names, never he or she.
Names are spelled as the person spells them. A transcript's spelling of a name is never trusted: speech to
text mishears names, so every name in a report is checked against this file.

## Folders

```
project/people.csv          everyone the reports name
project/log/                actions.csv, decisions.csv, asks.csv
project/received/           transcripts, exports and documents as received, with received.csv; never changed
project/meetings/<date-name>/   transcript.csv, the follow-up draft, sources.csv, the .docx
project/updates/<date>/     the weekly update: draft, sources.csv, facts.csv, the .docx
project/timeboxes/<name>/   a timebox's plan, exports and review
analysis/context/           objectives and the business context
analysis/stakeholders/      stakeholders, contacts, responsibilities, the engagement plan
analysis/requirements/      the requirements list, its baselines and changes
analysis/models/<name>/     processes now and to be, their gaps
analysis/business-case/     options, costs, benefits, the appraisal
analysis/workshops/<date-name>/   a workshop's plan and record
analysis/reports/<date>/    the business analysis report
```
