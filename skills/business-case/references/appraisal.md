# Options, costs, benefits and the appraisal

Read before drafting an option, a cost line, a benefit or the recommendation.

## Options

- **Do nothing** is always an option: carrying on as now, with its own costs (licences, staff time, a system
  whose support ends) and its own risks. Every other option is judged against it.
- **Do minimum** is usually an option: the least that meets the need.
- Two or three further options at most, each different in kind, not in size. An option that nobody would choose
  is not an option; leave it out and say why in the reply.
- Each option has a source: who proposed it, or where it was found.

## Costs

`costs.csv`, one line per cost: `one-off` in the year it falls, `yearly` every year from its first year to the end.

- Whole life: build, buy, licences, people's time, training, running, support, the last year of what is replaced.
- Every amount comes from a source a person can open: a quote, a rate card, a timesheet, a finance figure. An
  amount nobody can source is a gap in the reply, never an estimate typed in.
- People's time is costed at the rate the organisation's finance team gives, with its source.
- No contingency hidden inside a line. If the sponsor wants one, it is its own line with its basis.

## Benefits

`benefits.csv`, one line per benefit per option.

| Part | Holds |
|---|---|
| benefit | what gets better, for whom |
| kind | `cash` (money saved or earned, counted in the appraisal) or `non-cash` (real, measured, not counted in money) |
| measure, baseline, target, by | as for an objective: what is counted, today's value with its source, the value wanted, the date judged |
| owner | the named person on the business side who will be asked whether it came |
| amount_per_year, from_year | for cash only: the money a year, and the first year it arrives |

- A cash benefit is money that leaves or enters a budget. Staff time saved is cash only when the finance team
  agrees it will be spent elsewhere or not spent; otherwise it is non-cash, measured in hours.
- Count a benefit once. Two benefits that come from the same saving are one.
- A disbenefit (something that gets worse) is a cost line or a risk, never left out.
- Benefits usually start later than costs. `from_year` says when.

## The appraisal

- The years and the discount rate are chosen by a named person (the sponsor or the finance team) and recorded in
  `case.json` with their name, date and words. The script stops without them.
- Year 1 is not discounted; each later year is divided by (1 + rate) to the power of years since year 1.
- **Net present value against doing nothing** is the figure that ranks the options. **Payback** is the first year
  the option's cumulative cash, less doing nothing's, reaches zero.
- Non-cash benefits are listed beside the numbers, never turned into money to win the argument.
- To test how sure the case is, copy the folder, change one thing (benefits a quarter lower, the build a quarter
  dearer, benefits a year later), run the script on the copy and report both. Never edit the agreed figures to
  show a result.

## The recommendation

One option, and the reason in one sentence: what it returns against doing nothing and when it pays back. Then
what it costs and what must happen first. If the numbers favour one option and the non-cash benefits or risks
favour another, say so plainly and let the sponsor choose. The decision is the sponsor's; it goes in the
project's decisions with their name, the date and their words.

## The benefits review

At each date a benefit is due, and at least twice a year after the decision: record measurements in
`actuals.csv` (`benefit,on,value,source`), run the script with `--review --option <the chosen option>`, and
write the review from its facts. The script suggests `Met`, `Not met` (past its date, short of the target) or
`Too early`; between those the owner judges `On track` or `At risk`. A benefit past its date with no
measurement is a gap to close, never a guess.
