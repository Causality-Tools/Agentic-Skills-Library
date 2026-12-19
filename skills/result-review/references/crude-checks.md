# Crude checks

Read this at step 3, for the kind of result under review.

A crude check is a simple, independent calculation that a reader can redo by hand. It should agree with the
careful result in kind: same direction, same side of the decision threshold, about the same size. It need not
match. It catches wrong inputs, wrong filters, wrong units and dates, joins that multiply rows, and models that
fit noise. It does not show that the careful method is the best one.

## Rules

- Start from the earliest table available, with different and simpler handling, so that one mistake cannot be
  in both routes. Never call the author's functions.
- Give a range, and say which way the crude route is biased and why.
- Write down what will count as agreement before computing anything.
- Write the argument in words first, then the numbers, in a table small enough to redo by hand.
- Leave out what the analysis treats specially (the latest, incomplete periods), or say what leaving it in does.
- When the two disagree, find the reason before the result is used. Honest reasons: an adjustment the crude
  route lacks, weighting, late records allowed for, a different reference date or group. Each can be tested:
  switch that step off in the analysis, or add it crudely, and see whether the gap closes. If no reason is
  found, suspect the analysis.

## By kind of result

| Result | Crude route | Agreement | The crude route is biased by |
|---|---|---|---|
| A count or total | Recount from the raw table with a one-line filter. Parts add up to the total. The same number in text, table and chart | Exact, or the gap equals the logged removals | Nothing: any gap needs a reason |
| A share or rate | Raw numerator over raw denominator, with a Wilson interval | Reported value inside the raw interval, or the adjustment explains the gap | Duplicates and unresolved items still in the raw table |
| A weighted or adjusted rate | The raw rate within each group | It must lie between the lowest and highest group rate, being a weighted average of them | Nothing for the range argument |
| A mean | Total over count, and the median beside it | Same size. A mean far above the median is a long tail: check the largest 5 values | Outliers |
| A median or typical duration | Median among items started long enough ago that nearly all have finished | Close | The older period may differ from now |
| A share ending in an outcome, with items still open | Lowest: outcomes over all items. Highest: outcomes plus open items over all items. Also outcomes over finished items | Reported value between lowest and highest | Each bound assumes the extreme for open items |
| A trend or growth rate | Count in the last complete period over the count in an earlier complete period of equal length | Same direction, similar size | Weekday pattern, late records |
| A recent count corrected for late records | For earlier periods, the count as it stood at the same age over the final count. Age is the cut-off day minus the day of the event, and the cut-off day is counted: a record logged on the cut-off day itself had arrived (`reporting-lag` counts the same way). State the days counted beside the figure | Correction factor of similar size | Lateness may have changed |
| The effect of a change | The 4 numbers: changed group and comparison group, per day before and after. Ratio after over before in each, then the ratio of the two | Same direction, crude value inside the reported interval | Anything else that changed for one group only |
| A forecast | Two naive lines: flat at the last complete period, and the last period-on-period change continued | Inside the two, or the report names what takes it outside | Both lines ignore season |
| Load or occupancy | Arrivals per day times mean length of stay | Same size | Stays that vary with load |
| A ranking | The interval of each item against its neighbours. The same ranking on another period | The top and bottom keep their places, or the text says the order is uncertain | Small groups land at both ends by chance |
| A coefficient or association from a model | The 2-by-2 table: outcome by factor, crude ratio. Then the same within levels of the most likely other cause | Same direction. A reversal after adjustment needs an explanation | Other causes |
| A figure by area, or a map | Areas add up to the total. The top 3 areas recounted by hand | Exact for counts | Records with no area |
| A cost or budget | Units times price | Same size | Discounts, wastage, timing |
| A cleaned table | Rows in, minus rows removed by each logged rule, equals rows out | Exact | Nothing |
| Removed duplicates | Read 20 removed pairs and 20 near-pairs that were kept | No clear error in 40 | A small sample: say so |
| Filled-in values | The headline with and without the filled rows | Similar, or the difference stated | Nothing |

## A worked example

Invented data. The report says: "After the change on 9 July, orders in the changed group fell by 29% (15% to
42%) compared with what the other groups would predict."

Agreement defined first: a fall, and a crude ratio inside 0.58 to 0.85.

Crude route: count rows in the raw table by group and by before or after, over about 130 days each side.

| | Before (130 days) | After (129 days) | Per day before | Per day after | After over before |
|---|---|---|---|---|---|
| Changed group | 262 | 195 | 2.02 | 1.51 | 0.75 |
| All other groups | 2,362 | 2,547 | 18.17 | 19.74 | 1.09 |

Ratio of the two: 0.75 / 1.09 = 0.69, a fall of 31%. The report's 0.71 (0.58 to 0.85) agrees. The crude route
uses a different window and no allowance for week-to-week variation, so the size is rough, but direction and
size are confirmed. Without the comparison group the fall would read as 25%: the other groups rose 9%, which
the changed group would have shared.

## Writing it down

Good: "Of 3,220 orders delivered in March, 412 arrived late: 12.8% (11.7% to 14.0%). The report's adjusted
figure is 13.1%. Agrees: inside the raw interval."

Not good: "Checked the late rate, looks right." There is no number to redo and no rule for agreement.

## When agreement is not reassuring

- Both routes read the same wrong input. Trace the input (step 4) as well.
- The crude range is so wide that anything would fall inside it. Narrow it, or say that the check is weak.
- The result agrees only because the crude route was adjusted until it did. The route and the rule for
  agreement are fixed first.
