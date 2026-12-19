# The first pages

What each page of a new wiki owns, how it opens, where its content comes from, and what it must not hold.
Propose a page only if it has a source or a named owner. A small true wiki beats a large hollow one.

## The set

| Page | Owns | Written from | Must not hold |
|---|---|---|---|
| Home | What the project is, in one paragraph; its principles; one line per page saying what is there | Every other page, so it is written last | Detail that belongs to another page; news |
| Goals | What the project is for, for whom, what it will not do, how success is judged | A brief, a pitch, a README's opening, the person's answers | Tasks (they are backlog); wishes with no owner |
| How we work | How work is agreed, built, checked, recorded and released; who decides what | A contributing file, the assistant's instruction file, pipeline files, the person | Tool manuals; one person's habits stated as rules |
| Wiki conventions | How this wiki is kept | `assets/Wiki-Conventions.md`, filled in | Anything about the product |
| Decisions | Each decision, in one form, numbered and dated | Decision files, commit messages, notes the person pointed to | Proposals not yet decided; discussion |
| Backlog | What is next, in order, with its state; or where the tracker is and how it is run | The tracker, a backlog file, open issues | A second copy of a tracker that will drift |
| One per product area | What the area is, what it does today, where its code is, how to run and check it, its state | That area's README and code, checked | The README pasted whole; plans stated as features |
| Glossary | The project's own terms, one line each | Terms used on 2 or more pages or defined in a source | Dictionary words; terms used once |
| Index | Every page, grouped by what a reader wants | The agreed structure | Anything that is not a link |

Leave out the glossary under 5 terms: define each term where it is first used.

## How a page opens

A reader decides in two lines whether they are on the right page. Open with one or two plain sentences that say
what the page holds and, where it helps, what it does not hold and where that is. Then the content. Examples of
the shape, not the words:

- Decisions: "The decisions this project has taken, newest last. Each stands until a later one replaces it."
- Backlog: "The one ordered list of work. An item is done when its checks pass and its page is current."
- A product area: "<Area> is <what it is, in a clause>. It <does what> for <whom>. Code: `<repo>/<path>`."

Pick one opening style for the whole wiki, a plain sentence or a title heading then a sentence, and write it
on the conventions page.

## Product area pages

One page per thing a reader would ask about by name: a service, an app, a library, a data flow. Not one page
per repository when two repositories are one product, and not one page per folder.

1. What it is and who uses it, from the README's opening, checked against what the code does.
2. What it does today. A list of working behaviours, each one seen in the code or its tests. A behaviour that is
   planned goes to the backlog, not here.
3. Where it lives: repository, main folders, the entry point.
4. How to run and check it: the commands, copied only after confirming they exist (a script in the manifest, a
   target in the build file). A command that could not be confirmed is a gap.
5. What it depends on and what depends on it, as links to the other area pages.
6. Its state, in a sentence: in use, in trial, being replaced.

## Decisions found in commits and notes

A decision is a choice between options that someone with the right to choose made. In a note, look for "we
agreed", "we will", "decided", "instead of", "not doing". For each one found:

- Write it as one entry, in the order they were taken, in the layout below unless the project already has one.
- Take the date from the source: the date in the note, or the commit date. Take who decided only if the source
  says.
- A part the source does not give is written "Not recorded". One gap line under the entry's status line names
  every missing part and who could supply it.
- "What was considered" holds only options the source names. If it names none, write "None recorded".
- If a later source reverses an earlier decision, write both: the later one says it replaces the earlier.
- A choice the notes are still arguing about is not a decision. List it in the reply as open.
- How firmly it is held: write "firm" or "a preference for now" only if the source's words support it ("for now",
  "until", "we can revisit" mean a preference). Otherwise it is a missing part.

Layout of an entry, where the project has none:

```
## D-<number>: <the decision as a short statement>

**Status:** accepted, <date>. **Decided by:** <role or name>.

**Context.** <the situation at the time, as facts>
**Decision.** <one sentence>
**Reason.** <why this option>
**Considered and turned down.** <each option the source names, with why not>
**Amends or replaces.** <earlier entries, or None>
**How firmly held.** <firm, or a preference for now>
**Reopen when.** <something a person could observe>
```

## The sources register

`wiki-sources.csv`, in the workspace, never in the wiki:

| Column | Holds |
|---|---|
| `page` | The page file |
| `section` | The heading, or `opening` |
| `says` | The claim in a few words |
| `source` | The file and line, or the commit, it came from |
| `checked_against` | What it was checked against (a code path, a manifest), or empty |
| `approved_by`, `approved_on` | Filled only from a person's own words; never by Claude for itself |

A section with no row is a section with no source: make it a gap or remove it.

## The proposal

Show it as a table and wait:

| Page | File | Owns | Sources | Gaps |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |

Under it: the index as it would read, the kind of wiki, the opening style, the size limit, where decisions and
images go, and the questions still open. One round of changes is normal. Write nothing before the yes.
