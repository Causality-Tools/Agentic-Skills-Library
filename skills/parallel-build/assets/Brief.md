# How we build together

For every builder, reader and joiner. The project's rules are in `<CLAUDE.md or the page>`, and win over this page.

## Where

- Your copy is the folder named in your task. Change nothing outside it. The tag `base` marks where your group began.
- Scratch files go in `<copy>/tmp`. Keep it small.
- Read this page, then your story, then only the pages that your story names.

## Rules that matter most

- `<What must never happen here: three to six lines, in the owner's words>`
- Stop only programs you started. Remove only files you made. If a command is refused, leave it out and say so.
- Never push. Start no agents of your own.

## Testing

`<Link to the testing page>` says what runs when. In short:

- **Builder:** it compiles, and your own story's tests, by name. See each test fail first. Nothing wider.
- **Reader:** only the tests that prove or mend a fault. Then finish the group once: bring in the newest joined work, and run
  `<the Group done command>`. It tests what the group changed. If it goes over its limit, say so in your report.
- **Joiner:** `<compile and smoke test>`, the joined stories' own tests, and what two groups both changed.
- Never run a whole package or everything "to be sure". That happens once, in final testing.
- While `<file>` exists, tests that go by a real clock are running. Read and write, and start nothing heavy.

## Commits

One for each story, titled `<how>`. One for what the reader mended. Save each at once, so that it isn't only in your copy:
`git -C <the project's own clone> fetch -q <your copy> HEAD:refs/heads/group-<name>`. It changes no other branch. Change the wiki pages that the story makes wrong.

## Your report

Under 30 lines, for somebody who has not seen the work:

1. Commits, and each acceptance criterion with the test that shows it.
2. What is not done, or was never run.
3. Faults found: how bad, what a person would have met, the mend.
4. Files outside your own part that you changed.
5. Questions for the owner, with what you did meanwhile.

## What we have learned

`<Traps, one line each. Take a line out when it stops being true.>`
