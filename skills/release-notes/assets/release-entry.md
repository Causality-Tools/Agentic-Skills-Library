<!--
The form for one version's entry, used only where the project keeps no form of its own. Where it has one,
the project's form wins: use it as it is, and say in the proposal which parts below it has no place for. Copy from the heading down, fill it, delete this comment, every
line of guidance in angle brackets, and every group that is empty. Each line cites the ids it rests on.
-->

## <version> - <release date, YYYY-MM-DD, as the person gave it>

<One or two sentences: who this release is for and the single thing most readers need to know. Facts only.>

### Action needed

<Breaking changes and anything a reader must do on upgrade, first and alone. Each: who is affected, what stops
working, and the exact step to take.>

- <Who>: <what stops working>. <Do this: the exact step, setting or command.> (<ids>)

### Security

- Fixed <kind of issue, in plain words> affecting <who or which set-up>. <What to do: upgrade, rotate, check.> (<ids>)

### Added

- <What the reader can now do, in their words.> (<ids>)

### Changed

- <What now behaves differently, and how the reader will notice.> (<ids>)

### Deprecated

- <What still works but will go, and what to use instead. When it goes, only if a source states it.> (<ids>)

### Removed

- <What is gone, and what to use instead.> (<ids>)

### Fixed

- <What used to go wrong, from the reader's side, and now does not.> (<ids>)

### Internal

<Only if the project's form lists internal work. Otherwise leave this group out.>

- <Refactor, test, build or tooling change, one line.> (<ids>)
