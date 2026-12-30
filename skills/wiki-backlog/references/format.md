# The form of a wiki backlog

Read this before writing or changing a story. The AI Transformation extension reads the same form, so a page that
keeps to it shows on its Backlog page with nothing else to set up but the choice of wiki.

## Epics, features and stories

An epic is something people can do when it is complete. A feature is a part of it they would name. A story is one step they
could try. Under its epic and feature, a story is a heading with its number, one line of facts in italics, the story in
one sentence, then its acceptance criteria.

```markdown
# Epic: Visitors

## Feature: Booking a visit

### T-0103 Book a visit
*M1 · Must · S · Needs: T-0102 · REQ-008*

As a visitor, I would like to pick a time, so that somebody expects me.

Acceptance criteria:
* Given a free time, when I pick it, then it is mine and nobody else can.
* Given no free time, then I am told when to look again.
```

- **An epic or a feature** is a heading that starts with `Epic:` or `Feature:`. A story is in those it is under, until the
  next heading as high as theirs. One with the same name on another page is the same one. Neither has a status or a line
  of facts: how far along it is, is counted from its stories. A small epic needs no features.
- **The sentence** comes first: who, what they would like, and why it matters to them. Anything more to say follows it.
  "I need", "I want" and "I can" are read too.

- **The number** is capital letters (digits may follow), a dash and up to six digits: `T-0103`, `AT-012`. Nothing goes
  round it: no bold, no link, no strike-through. It is never used twice, even after a story is dropped.
- **The line of facts** is the first line under the heading, all inside one pair of `*`, with ` · ` between the facts.
  A fact added after the last `*` is not read.
- **Acceptance criteria** are the list entries. Each is something a test, or a person looking, could pass or fail.
- **A story ends** at the next heading of its own depth or higher.
- **Examples** in a code block, a quotation or a comment are not stories.

## The facts

| Fact | What it says |
|---|---|
| `M1` | Its milestone. Milestones are built in order |
| `Must`, `Should` or `Could` | Its priority |
| `S`, `M` or `L` | Its size, beside other stories |
| `Needs: T-0102, T-0104` | The stories that come first; `–` for none |
| `Waits for: P-03` | There is nothing to build until this person or thing is ready |
| `Then: P-12` | Build it now. A person, or the real thing, tries it afterwards |
| `Doing: Claude` | Who is building it. It says so to others only once it is in the folder they watch |
| `Done: 1a2b3c4` | The commits that built it, with its checks passing: 7 or more characters each, commas between, no backticks |
| `Checked: Developer A` | Who tried it, or accepted it. A story with a `Then` is in test until it has one |

At least one of these must be there for the line to be read. `Waits for` and `Then` take a few plain words or the
number of an entry on the project's own list of what it is waiting for. Any other fact, such as `REQ-008`, `P1` or
`5 points`, is shown as written and changes nothing.

`Waits for` or `Then`? If anything useful can be built and tested without the person or thing, it is `Then`.

## Where a story stands

Nobody types a status, so it cannot disagree with the facts. The first row that fits is the one shown.

| Stands | When |
|---|---|
| To put right | The line cannot be read, a number is used twice, `Needs` holds no number, `Done` names no commit, `Checked` has no `Done`, its epic is not in the table of epics, or it is not done and needs a story that does not exist |
| In test | `Done`, with a `Then` and no `Checked` |
| Done | `Done` |
| In progress | `Doing` |
| Waits for … | `Waits for` |
| Needs … | A story it needs is not built. One in test counts as built |
| Ready | Everything else |

A milestone is *built* when no story in it can still be built. It is *tried* when none is in test or waiting either.

A story nobody has agreed yet would read as Ready, so it carries `Waits for: the owner's yes`.

## The pages

- **`Backlog.md`** comes first. Stories go on it, on pages named `Backlog-<Part>.md` beside it, or in a `Backlog` folder
  (the usual way in an Azure DevOps wiki). Over about 30 stories, one page for each epic, or each part of the product.
- **Milestones** are named in a table whose rows start with the number: `| **M1** | A first visit |`.
- **Epics in a table** are the older way, still read: rows on `Backlog.md` that start with the number, `| **T-E01** | Visits |`.
  The first figures of a story's number are its epic: `T-0103` is in `T-E01`. A story whose number starts with other letters,
  such as `GH-214`, needs none unless they have epics too. An `# Epic:` heading over a story counts before the table.
- **The build order** is between `<!-- order -->` and `<!-- /order -->` on `Backlog.md`. `--write-order` writes it: by
  milestone, then as the rows already stand, with each story after what it needs. It has a heading for each milestone,
  and each story links to its own. To put one story before another, move its row, then run `--write-order`. Nothing
  else between the marks is kept. A table there with other columns belongs to the project's own tool: it is read for
  its order, and written over only with `--take-over`.
- **A dropped story** loses its heading and becomes one line under `## Dropped`: `* T-0105 Pay on the day: dropped
  2026-03-02, the desk takes no money`. Leave out a day nobody recorded. Its number stays taken.
