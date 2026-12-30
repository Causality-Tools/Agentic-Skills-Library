How fast stories are built, checked at every full check. The owner sets the goal. The table is added to by `build-velocity`'s
script, and nobody changes a row's figures afterwards.

Goal: ? minutes · Limit: ? minutes · Every: 5 stories

- **Every** is the fewest stories that make a row. Where the full check runs only at a milestone, set it to the smallest milestone.
- **Goal** is for the middle story: half are quicker. **Limit** is for any one story. Minutes are those between stories' commits, so a
  milestone's own checks count in the story after it.
- **Found late** is how many faults the full check found that the small checks had missed. Pace does not count as good without it.
- **Slipped** is how many more hours are left than the last check led us to expect. Added stories count too.
- **On goal** (the middle story within the goal, and no more than one in five over the limit), **Improving** (not there, but at least a tenth quicker), **Slipping**, or **Check too small** (two faults or more
  found late). After either of the last two, the last column says why and what changed.

<!-- velocity -->

| Checked | Up to | Stories | Middle | Average | Longest | Test per line | Found late | Left | Hours left | Slipped | Stands | Why, and what we changed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

<!-- /velocity -->
