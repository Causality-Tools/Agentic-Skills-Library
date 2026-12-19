# Disclosure rules: why, which numbers, and what the script proves

Read this at step 2, when choosing the numbers, when tables overlap, and for anything that is not a plain table
of counts.

## What goes wrong

A count of 1 in "site by grade" tells everyone at that site who it is, and then every other figure in that row
is about that person. Three ways a published aggregate gives someone away:

1. **Small counts**: 1 or 2 people in a cell. A person can find themselves, or the one colleague it must be.
2. **Whole groups**: everyone in a row falls in one column. Knowing someone is in the row tells you their column,
   however large the row. Look for rows where one cell equals the row total, and for rates of 0% or 100%.
3. **Working back**: the hidden figure is recovered from what was published around it.

## Choosing the numbers

| Setting | Common choices | Notes |
|---|---|---|
| `min_count` | 5 or 10 | set by the organisation's policy or the agreement the data came under. Higher for sensitive subjects and small populations |
| `round_base` | 1 (none), 5, 10 | rounding blurs every figure a little, so it also weakens subtraction between tables. Rounded cells will not add up to rounded totals: say so under the table |
| `suppress_zeros` | false | a zero is usually safe ("nobody"), but it can disclose: "no one at this site passed". Set true when a zero says something about everyone in a group |
| `min_range` | same as `min_count` | how wide the range a reader can work out for a withheld figure must be |

The threshold applies to the **number of people behind a figure**, not to the figure. An average pay of 41,200
over 2 people is a small cell. For a table of sums, averages or rates, run the script on the table of counts
behind it and withhold the same cells in the table of values.

## Withholding more so nothing can be worked back

A single withheld cell in a row with a published total is the total minus the others. So more cells are withheld.
Each small figure needs a closed loop of withheld cells through it: another in its row, another in its column,
and one that joins those two (totals count as one more row and one more column). The script finds, for each
small figure, the cheapest such loop, preferring cells that are already withheld and then small ones, and avoids
zeros, which give no cover.

It then tests the result instead of trusting the pattern. Loops can fail: a withheld neighbour may itself be so
small that the range stays narrow.

## The proof

For every withheld figure the script computes the lowest and the highest value it could have, given everything a
reader sees and knows:

- each row and each column adds up to its total;
- a published figure is within rounding of the true one;
- the rules are public, so a published figure that is not zero is at least `min_count`.

That is a linear programme per figure, and its answer is exact for a two-way table. The check passes only if
every sensitive figure (one withheld as `small` or `difference`) has a range at least `min_range` wide. With the
default, a reader cannot tell a withheld 1 from a withheld 5 or more. A figure withheld only to protect another
(`secondary`) needs no range of its own.

The range for each withheld figure is in `<table>.disclosure.csv`. If the proof fails the script writes nothing
and exits 1.

## Differencing: subtracting one table from another

The script proves one table. Most real leaks come from two.

| Pattern | Example | What to do |
|---|---|---|
| Successive releases | cumulative counts each month: this month minus last month is a table of new records, often tiny | pass the earlier counts as `--previous`; or publish period counts, not cumulative ones |
| Nested groups | "all staff" and "staff with over 1 year of service": the difference is the new starters | publish one, or check the difference table as a table in its own right |
| Two breakdowns of the same total | by site and grade, and by site and age band: a cell withheld in one may be pinned down by the other | keep the withheld pattern consistent, and check the pair by hand for small sites |
| Areas that nearly nest | two sets of boundaries whose difference is a sliver with a few people in it | publish on one set of boundaries |
| Filters on an interactive page | "all" minus "all except one team" | publish one fixed view, or apply the threshold to every view a filter can make and to the differences between them |
| A total published elsewhere | an annual report gives the site totals you withheld | treat every public figure as known to the reader |

With `--previous`, any figure that changed by 1 to `min_count` less 1 since the earlier table is withheld as
`difference`, then protected like a small one. The earlier file is the earlier table of true counts, in the same
layout. It is deliberately cautious: it withholds even where the earlier figure was itself withheld.

Holding back the most recent period helps twice: late records are still arriving, so today's figure and next
month's revision of it differ by a small number of real people.

## Counts over time

A period is not a group of people. The threshold protects a small group that a reader can name: a site, a team,
an age band. So the rule, the same for the stop rules of `data-report` and `publish-to-wiki`:

- **A series is judged by the group behind it**, counted over all the periods shown. The series of everyone, or
  of a group with `min_count` or more records in all, is not stopped because one day holds 2. That day says only
  that few things happened then.
- **A period becomes a category, and the series a table to check here**, when a date can lead to a person: the
  records are about people and the event is rare and known about (a death, an accident, a dismissal); or the
  group is small enough that its members know each other's days; or another published table gives the same
  periods by a characteristic, so that one can be subtracted from the other.
- **When in doubt, lengthen the period** until each holds `min_count` or more, or show a moving total.

This is a judgement about what a date reveals, not something the script works out: a table of period by group
handed to it is checked cell by cell like any other.

## Beyond tables of counts

- **Rates and percentages.** Withhold when the numerator or the denominator is withheld. Compute the published
  rate from published (rounded) figures, or a reader can work back to the true count from an exact rate.
- **Sums and averages of amounts.** Besides the count, look at dominance: if the largest contributor makes up
  most of a sum, the sum reveals that contributor's value. A common rule withholds a sum when the largest
  contributor exceeds 70 to 90% of it, or when the rest add up to less than 10 to 15% of the largest. The script
  does not test this. Compute, per cell, the largest value's share, and withhold on the agreed rule.
- **Minimum, maximum, percentiles.** A maximum is one person's value. Publish them only for large groups.
- **Charts and maps.** A bar, a point and a shaded area are figures. Withheld areas get a hatch and a legend entry,
  not a pale colour that reads as "low". Tooltips, labels and downloadable data follow the same rules.
- **Estimates with intervals.** The count behind an estimate is what the threshold applies to.
- **Text.** "Only one request came from the smallest site" is a published cell.

## What the script does not cover

- Tables with three or more dimensions, or subtotals inside rows or columns. Split into two-way tables that share
  no withheld margin, or use a specialist tool for linked and hierarchical tables.
- The fewest possible extra withheld cells. Its choice is good, not optimal.
- Random or controlled rounding. It rounds to the nearest multiple, halves up.
- One-way tables need `publish_row_totals: false`: a "total" column would repeat each count.

## Config keys

| Key | Meaning |
|---|---|
| `confirmed` | `true` only when a person has agreed the rules |
| `min_count`, `round_base`, `min_range`, `suppress_zeros` | as above. `round_base` may not exceed twice `min_count` |
| `publish_row_totals`, `publish_col_totals` | false leaves that margin out. With no margins, small figures still go but nothing more is needed |
| `marker` | what a withheld figure shows as. Default `[c]` |
| `total_label`, `row_label` | name of the total row and column; name of the label column (default: the first) |
| `tables.<name>` | any of the above for one table, by its file name without `.csv` |

## The record

Publish with the table: the minimum count, the rounding base, what the marker means, that figures may not add up
because of rounding, and that further figures were withheld to protect small ones. Do not publish which withheld
figures were small and which were protective. Keep `<table>.disclosure.json` and the counts with the project.
