# Reading the history of a version

Read this before checking the version. It says where breaking changes and security fixes hide, how reverts
and merges change what shipped, where the version lives and what to offer when it is wrong, how to class each
row of the register, which ids a line cites, and how to word what is found.

## Reading commits

- **Read the whole message.** The subject line is a summary someone wrote in a hurry. The body and its
  trailing lines carry what matters: `BREAKING CHANGE:` or `BREAKING-CHANGE:`, `Deprecated:`, `Refs:`,
  `Closes #12`, `Fixes PROJ-34`, migration steps, a renamed setting. A breaking change may sit under a subject
  that says `feat` or `fix`.
- **Conventional prefixes, where the project uses them.** `feat` adds, `fix` fixes, `perf`, `refactor`, `test`,
  `build`, `ci`, `chore`, `docs` and `style` are usually internal unless the body says users will notice. A `!`
  before the colon (`feat(api)!:`) marks a breaking change. A project without prefixes is read by meaning.
- **Other signs of a breaking change**: a setting, flag, route, field or command renamed or removed; a default
  changed; a minimum version of a runtime or platform raised; a file format or stored data migrated; an
  interface's argument added without a default.
- **Deprecations**: something still works but logs a warning or is marked to go. Say what to use instead.

## What shipped, and what did not

- **Reverts.** `Revert "<subject>"` with `This reverts commit <hash>`. If both the change and its revert are in
  the range, neither shipped: both rows get `in_notes` `no` with reason `reverted in range`. If the reverted
  change shipped in an earlier version, the revert is itself a change (often `removed` or `changed`).
- **Re-applied changes**: a revert of a revert puts the change back. Read the chain to its end.
- **Squash merges**: one commit holds a whole pull request; the pull request's description lists the parts.
- **Merge commits** add nothing of their own; read the commits they bring in.
- **Cherry-picks and back-ports**: `(cherry picked from commit <hash>)`. If the same change is already in an
  earlier version's notes, do not claim it again.
- **Tickets.** A ticket closed as done, duplicate or won't do, with no commit in the range, is not in this
  version. A ticket marked done whose only commit was reverted did not ship. A commit with no ticket can still
  be a user-facing change.
- **Pull requests merged to another branch** than the one released are not in the version.

## Where the version lives in the code

Check the version asked for against each that exists: a manifest (`package.json`, `pyproject.toml`,
`setup.cfg`, `Cargo.toml`, `*.csproj`, `pom.xml`, `build.gradle`), an extension or app manifest, a `VERSION`
file, a constant in the code, the tag, and the last entry in the notes. Prerelease suffixes (`-rc.1`, `-beta`)
count as different versions. Report every mismatch with the file and line; correcting it is the team's change.

**A version file behind the release** (still the last version) is the usual state before the bump commit. It
does not stop the draft. The entry goes to the project's place only once the version file and the tag agree
with the notes, or a named person records in `decisions.md` that the bump follows, with their words and the day.

**Semantic versioning** (`major.minor.patch`), where the project uses it: a breaking change needs the major
number to rise (or the minor, before 1.0), a new feature the minor, a fix only the patch. When a breaking change
sits in a minor or patch release, offer the person only these choices:

1. Raise the major version (the minor, before 1.0), and title the notes with the new number.
2. Move the breaking change out of this release (hold it back, or keep the old behaviour beside the new and
   deprecate it), so the version stands.
3. What the project's own written versioning policy says, quoted with where it is written.

Keeping the version and shipping the break is not offered. If the person decides it anyway, that is their
decision, recorded in their words, name and day, and the break still leads the notes under its action.

## Classing each row

`audience` is `user`, `operator` (runs or configures the product), `developer` (builds on its interfaces),
`internal` or `none`. `group` is `breaking`, `security`, `added`, `changed`, `deprecated`, `removed`, `fixed`,
`internal` or `none`. `none` is for a row that shipped nothing.

| Row | audience | group | in_notes, reason |
|---|---|---|---|
| A change and its revert, both in the range | `none` | `none` | `no`, `reverted in range` (both rows) |
| A revert of a change that shipped earlier | as the change | `removed` or `changed` | `yes` |
| A ticket closed as won't do or duplicate, or with no change in the range | `none` | `none` | `no`, its resolution |
| A ticket marked done whose only change was reverted | `none` | `none` | `no`, `reverted in range` |
| Work already in an earlier version | `none` | `none` | `no`, `in <version>` |
| Merged to a branch other than the one released | `none` | `none` | `no`, `not on <branch>` |
| Refactor, test, build, CI, a docs typo | `internal` | `internal` | `no`, or `separate` where the form lists it |
| A change that reaches users and operators | the reader who must act; if both must, `user`, and the line names both | its group | `yes` |
| A ticket and the commit or pull request that closes it | the same values on each | the same | the same; one line cites them |

## Which ids a line cites

Follow how the project's earlier entries cite. Where they show none: the ticket id where there is one, else the
pull request number, else the short commit hash. A line resting on several tickets cites each.

## Writing in the user's terms

| Not this (the code's words) | But this (the reader's) |
|---|---|
| Refactor export pipeline to stream rows | Large exports no longer stop part way. |
| Add `--since` flag to `list` | You can list only items changed since a date: `list --since 2027-01-01`. |
| Rename `sync.interval` to `sync.every` | If you set `sync.interval`, rename it to `sync.every`; the old name is now ignored. |

- Lead with what the reader can do or will notice. Name settings, commands and screens exactly as the product
  shows them, checked against the code or the product's own pages.
- No figure that no source measured. "Should be about twice as fast" in a pull request is a hope, not a result.
- No credit to a named person unless the project's form does that and the person agreed.

## Security fixes

- Say the kind of issue in plain words ("names were not escaped in shared link previews"), who is affected
  (which versions, which set-ups), and what to do (upgrade; rotate a key if one could have leaked).
- Leave out reproduction steps, payloads, file paths, the reporter's name or contact, and internal severity notes.
- Cite an advisory or vulnerability id only once it is public. Under an embargo, the security owner decides the
  wording and the day; until then the line is held back, and the reply says so.
- The security owner approves every security line, separately from the notes as a whole.

## Privacy in tickets

Tickets carry customer names, people's names, email addresses, hosts, logs and screenshots. None of that goes
in the notes. Where a customer asked for a change, the note says what changed, not who asked.
