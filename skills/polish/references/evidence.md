# Why polishing has a bar, a limit and a second reader

Read this when somebody asks why a small mend is read again, or why not everything is mended.

- **Mends bring faults.** About 7% of repairs add a new one, and over 20% in badly structured code: Capers Jones, 2007, as quoted
  in a 2011 article. The same article quotes a study of large operating systems, in which 15 to 25% of mends were wrong once in
  use. Nearly half of those had serious effects, and over a quarter were made by people new to that code. An agent with a fresh mind
  is always new to the code. The figures are second-hand and about people.
  <https://swreflections.blogspot.com/2011/11/incorrect-bug-fixes.html>
- **Agree what must be mended before seeing the list.** Large software teams call this a "bug bar". Near the end it rises: fewer
  faults are worth the risk of a mend. <https://learn.microsoft.com/en-us/archive/blogs/virtual_pc_guy/does-it-meet-the-bar> and
  <https://technet.microsoft.com/en-us/library/bb497042.aspx>

- **Mending everything does not end.** Measured on one large build made by agents, at the end of December 2026: in 12 hours of mending with no bar,
  168 faults were closed and 203 new ones were found, so more were open at the end than at the start. About 9 in 10 of the new ones were
  only rough or small. Over half were found by whoever was mending something else.

What follows from it: 40 small mends at 7% bring about three new faults. If the 40 were things that nobody would have met, the
product is worse for it.

**A judgement, not a measurement:** the limits of an hour and a day, a third of the time for walking, and 1 wrong mend in 10. Write the
real minutes and counts on each `Polish.md`, and change the limits after three.
