# <Subject, scope and period - never a file name>

**Data to:** <YYYY-MM-DD> · **Issued:** <YYYY-MM-DD> · **Status:** Draft, not yet checked by a person · **Previous report:** <YYYY-MM-DD, or none>

<If any figure rests on invented data, say so here in bold, and again under every table and figure.>

## Headline

- **<The message in one bold sentence.>** <The figure behind it, with its denominator and interval> [T1].
- **<Second message.>** <Figure> [T2].
- **<What is not yet known, or how far to trust the above.>**

## What changed since last time

<Keep this section only when there is a previous report. Compare like with like: the same measure, the same
length of period, both complete. Every figure comes from the comparison table.>

Changes since the report with data to <previous date> [T3]:

| Measure | Then | Now | Change |
|---|---|---|---|
| <measure> | <value> | <value> | <value> |

<One sentence on what changed, one on what did not, and one on any change that is only records arriving late.>

## Findings

### <A heading that states the finding, not the topic>

<What the data shows: counts beside rates, each with its denominator and interval> [T2].

![<One sentence for a reader who cannot see the figure>](figures/<name>.svg)

*Figure 1. <What it shows, its period and source> [T2]. <Shaded periods are incomplete.>*

<What it may mean, kept apart from what it shows: "may", "suggests", "is consistent with".>

## Data quality

<What was received, what was left out and why, how complete the key columns are, how many duplicates were
removed, which periods are incomplete> [T4].

Not computed: <every measure that was asked for and could not be made, with the column or table that was missing>.

## Methods

- **Records counted:** <which records, which date, which period, the unit>.
- **Measures:** <each measure as numerator ÷ denominator, in words>.
- **Intervals:** <the method and level, or the reason a figure has none>.
- **Tools:** <the script that built this report, and the scripts that built its tables>.

## Limits

- <What this data cannot show.>
- <What was assumed, and what would change the headline if the assumption were wrong.>
- <What could not be checked.>

## A person must check before this is used

- [ ] The headline figures, against any total already known.
- [ ] Each statement about a trend or a difference, against its interval.
- [ ] That nothing identifies a person, especially in small groups.
- [ ] <Anything specific to this report.>

## Derived figures

<Delete this section if every figure is in a table, which is better. Otherwise list each figure worked out in
the text.>

| Figure | Rule | From |
|---|---|---|
| <as shown in the text> | <how it was worked out> | [T1] |

## Sources

Built by `<script>` from these tables. File paths start from this report's folder.

| ID | File | Rows | SHA-256 | What it holds |
|---|---|---|---|---|
| T1 | tables/<name>.csv | <rows> | <first 16 characters> | <one line> |
