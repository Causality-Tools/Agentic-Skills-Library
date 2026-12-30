How fast stories are built, checked at every full check. The owner sets the goal. The table is added to by `build-velocity`'s
script, and nobody changes a row's figures afterwards.

Goal: ? minutes · Limit: ? minutes · Every: 5 stories

- **Every** is the fewest stories that make a row. Where the full check runs only at a milestone, set it to the smallest milestone.
- **Goal** is for the middle story: half are quicker. **Limit** is for any one story. Minutes are those between stories' commits, and
  a milestone's own checks are given apart, in the last column, when the script is told when they ran.
- **Side by side** in the last column: several groups were building at once. Middle and average are then the minutes that went by for
  each story joined, and longest is the longest time with no story finished. Do not compare one with a row for one Claude.
- **Found late** is how many faults in the product the full check found that the small checks had missed. Tests that
  were wrong or out of date are not counted: say how many in the last column. Pace does not count as good without it.
- **Slipped** is how many more hours are left than the last check led us to expect. Added stories count too.
- **On goal** (the middle story within the goal, and no more than one in five over the limit), **Improving** (not there, but at least a tenth quicker), **Slipping**, or **Check too small** (two faults or more
  found late). After either of the last two, the last column says why and what changed.

<!-- velocity -->

| Checked | Up to | Stories | Middle | Average | Longest | Test per line | Found late | Left | Hours left | Slipped | Stands | Why, and what we changed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

<!-- /velocity -->
