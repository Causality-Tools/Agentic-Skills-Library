What is built, in what order, and where each story stands. The stories are the headings below, or on the pages named
`Backlog-…`.

## Milestones

| Milestone | What people can do when it is complete |
|---|---|
| **M1** | <the first thing somebody can use> |

## How a story is written

```markdown
### T-0101 A short title
*M1 · Must · S · Needs: –*

As a <who>, I need <what>, so that <why>.

* Given <this>, when <that>, then <what a test can see>.
```

- **Needs** names the stories that come first. **Waits for** means there is nothing to build until that person or thing is
  ready. **Then** means build it now, and that person or thing tries it afterwards.
- **Doing** goes in when a story is started, and says who has it. **Done** replaces it, with the commits, once the checks
  pass. **Checked** says who tried the real thing, for a story with a **Then**.
- **Nobody types a status.** It is worked out from that line: *Ready*, *Needs*, *Waits for*, *In progress*, *In test* (built,
  and its **Then** not tried yet) or *Done*.
- **A number is never used twice.** A dropped story becomes one line under [Dropped](#dropped), with the day and the reason.

## The build order

Written by the check, from the lines under each title. To change the order, move a row and run the check again.

<!-- order -->
<!-- /order -->

## Stories

## Dropped

None.
