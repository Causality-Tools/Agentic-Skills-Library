# What is known about how much a walk finds

Read this when somebody asks why several walkers, why everything is tried twice, or why a person must still try it.

- **Agents miss a good half of faults when they try a product.** A 2026 paper on agents that test phone and web screens names two
  causes. They go round a fault to finish the task, and never mention it. And they take a fault in the product for their own slip.
  Its own improved agent still found just under half of the faults (recall 47.90%), against 26.95% for the plain one.
  Steps 4 and 7 come from this. <https://arxiv.org/html/2601.04500v1>
- **They also report faults that are not there.** Another paper on agents that test screens names wrongly identified faults as a
  shortcoming. Step 7 again. <https://arxiv.org/abs/2412.08581>
- **One pair of eyes is not enough.** In heuristic evaluation, where people judge a screen against a short list of principles, one
  person finds about 35% of the problems and five find about 75%, so three to five are advised. The figures are second-hand, and
  about people. <https://en.wikipedia.org/wiki/Heuristic_evaluation>

**One project** counted the faults it had logged, about 780 of them. Four kinds kept coming back, whoever had built the screen:

1. The wrong person: one person's details shown with, or saved to, another's.
2. Silence read as good news: a service gave nothing, and the screen looked as if all was well.
3. Works only in English, at the normal size, with everything switched on.
4. A sentence on the screen that the product did not keep.

Steps 5 and 6 look for these. The limits in this skill, such as 30 minutes for a walk, are a judgement and not a measurement.
Change them once you have your own.
