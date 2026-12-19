# The usual failures

Read this at step 9. Go through every row; each check takes about 5 minutes. Record `checked`, `found` or
`not applicable` in the review, with the evidence.

## Counting

| Failure | How it shows | Quick check |
|---|---|---|
| **Double counting** | A total larger than the source; a join that multiplies rows; one item in two groups | Count rows before and after every join. Count distinct keys against rows. Add the groups up and compare with the total |
| **Wrong or shifting denominator** | A rate over everyone when only some could have the outcome; a base that changes between periods | Write out who is in the base. Is every item in the numerator also in the base? Is the base defined the same way in every period and group? |
| **Missing read as zero or as no** | A blank counted as "no", an empty period missing from a series, a default value (0, 9999, the first day of a year) read as real | Count blanks and the most common values in each column used. Recompute with blanks left out and compare |
| **Average of averages** | A mean of group rates given as the overall rate; a mean of ratios where the ratio of totals was meant | Recompute from the totals. The two differ whenever the groups differ in size |
| **Units, dates and boundaries** | Hours read as days, local time against universal time, an end date counted in one place and not in another, amounts in two currencies | Read 5 raw rows against their computed values. Check the first and last day of the period by hand |

## Who is in the data

| Failure | How it shows | Quick check |
|---|---|---|
| **Survivor selection** | Only finished items, only customers who stayed, only records with every field filled, only sites that report | Ask what had to happen for a row to be in the table. Count what was left out and whether it differs. A duration from finished items alone is too short |
| **Incomplete recent periods** | The latest days or weeks dip; a part month set against whole months | Find when the data was extracted. Compare each recent period with how complete earlier periods were at the same age. `reporting-lag` measures it |
| **Changed definition or measurement** | A step in a series on the day a form, a code list, a system or a rule changed | Ask what changed and when. Plot the count of rows and the share of blanks by period: a step in either is a warning |
| **Changed mix between groups** | An overall rate moves although no group's rate did, or moves the other way from every group | Compute the rate within each main group. If the groups agree with each other and not with the total, the mix changed |
| **Stale or hand-typed numbers** | Text and table differ; a report older than its data; a number with no table behind it | Compare file dates and checksums with `logs/inputs.json`. Search the outputs for each number in the text |

## Reading too much into it

| Failure | How it shows | Quick check |
|---|---|---|
| **Small numbers** | A percentage of fewer than 20; "doubled" from 2 to 4; the best and worst in a ranking are the smallest groups | Put the count beside every percentage. Sort the ranking by group size: if size predicts position, it is noise |
| **Extreme groups drifting back** | Groups picked for being worst improve; groups picked for being best decline, with or without any action | Were they chosen because of an extreme value? Compare with groups that were as extreme and not acted on |
| **Chosen after looking** | The one subgroup, period, cut-off or measure that shows the effect, among many that could have been reported | Ask how many were tried. Look for the choice written down before the result. Check the neighbouring cut-offs and periods |
| **Cause claimed from a comparison** | "Since X, Y fell" with no comparison group; two things that rise together | What else changed at the same time? Is there a group without the change? `estimate-effect` has the ladder |
| **Tested on the data it was fitted to** | A model or forecast scored on rows it learned from, or given information from after the forecast date | For each prediction, could every input have been known at the time? Is the score from rows held back? |
| **Beyond the data** | A forecast past the horizon it was tested on; a result from one group applied to another | Compare the range of the data with the range of the claim |
| **Interval misread or missing** | No interval; an interval that resampled rows where sites or customers repeat; two overlapping intervals read as "no difference" | Check the unit. For a comparison, look for an interval on the difference itself |
| **One value drives it** | A mean, total or trend that rests on one customer, site or day | Remove the largest contributor and recompute |
| **Chart misleads** | An axis cut off to magnify a change, two scales on one chart, a running total hiding a slowdown, bars of unequal periods | Read 3 values off the chart and compare with the table. Check that both axes are labelled and start where a reader expects |

## Signs that call for a closer look

- A result that is exactly what was hoped for.
- A result much larger or cleaner than similar work has found.
- An effect that appears only after exclusions, and no count of what was excluded.
- A round number where an estimate was expected.
- A number that did not change when the data was refreshed.
- A step that "had to be done by hand".

None of these proves a fault. Each is a reason to trace that number first.
