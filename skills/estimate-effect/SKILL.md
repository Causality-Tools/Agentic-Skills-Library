---
name: estimate-effect
description: Judges whether a change (a release, a policy, a price, a new process) made a difference to a count or total over time - before and after, against the unit's own trend, and against a comparison group - with the size of the effect and its interval, the checks each design needs, and a plain statement of what it cannot show. The measure, comparison and window are fixed and confirmed before the after-period is looked at. Use when asked did it work, what was the impact, or whether a rise or fall followed a change. Not for describing a trend (use time-series) or projecting one (use forecast).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A estimate-intervention-impact; Team B intervention-effectiveness"
---

# Estimate effect

Answers: **Did the change make a difference, how big, and what else could explain it?**

## When to use

A dated change to one unit (a site, a team, a product, a customer group) and a question about what it did to a
count or a total. Works on any table of dated records.

Not for: describing a trend (`time-series`); projecting (`forecast`); comparing groups at one point in time
(`summarise-data`); a randomised trial, which needs only a comparison of the arms.

## Needs

- Dated records covering at least 8 periods before the change and 8 after. Use the date the event happened, not
  the date it was recorded.
- The change date, from the person or a document. Never read it off the data.
- A comparison: units the change did not reach, exposed to the same outside influences. Without one, only the two
  weaker designs run.
- Python with pandas, numpy and scipy.
- A person confirms the plan in `config/estimate-effect.json` (copy `assets/estimate-effect.example.json`) before
  the after-period is looked at: the measure, the changed unit, the comparison, the window, the period length, the
  direction expected, the smallest effect that would matter, and what else changed near the date.

## Steps

1. **Ask what else changed.** In one message: the exact date and how it is known; whether the change arrived at
   once or was phased in; any other change within two periods of it (a second release, a campaign, a holiday, a
   new way of recording or counting); and why this unit was chosen. If it was chosen because its figures had just
   been unusually bad or good, expect it to drift back unaided (regression to the mean).
2. **Draft the plan** from the answers. End the window before the recent periods that are still filling in
   (`reporting-lag`). Choose a period long enough for 5 or more events each. If periods are likely to carry
   over into the next (a backlog, a season), set `serial_correlation_lags` now: the reference says how many.
   Leave `"confirmed": false`.
3. **Look first, at the before-period only.** Run `scripts/effect.py` with `--check`. It never reads the
   after-period. It shows whether the changed unit and the comparison moved together before the change, three
   ways: a pretend change halfway through, the last 4 periods against the earlier ones, and drift in their ratio.
   A failure means the comparison is not one. Change the plan now, while the answer is still unseen.
4. **A person confirms the plan** and sets `"confirmed": true` with their name in `confirmed_by`. After that it does
   not change. Anything tried later is reported as exploratory, beside the planned result.
5. **Estimate.** Run `effect.py` without `--check`. It writes three designs, weakest first:

   | Design | Its counterfactual | Cannot rule out |
   |---|---|---|
   | `before_after` | Nothing would have changed | Trend, season, any outside event, regression to the mean |
   | `interrupted_series` | The unit's own trend would have continued | An outside event at the same date; a bend in the trend |
   | `diff_in_diff` | The unit would have moved by the same proportion as the comparison | Something that hit only this unit at that date; the change leaking into the comparison |

   Quote the strongest design the data support, and show the others beside it. When they disagree, the reason is
   the finding: [references/designs.md](references/designs.md) says how to read it.
6. **Try to break it.** Rerun with a different comparison, a window one period shorter, and a unit or measure
   the change cannot have reached, keeping the changed unit out of its comparison. An "effect" there is bias,
   not effect. These reruns are checks of the planned result, not new results.
7. **Report** the ratio and its interval as a percentage change and as a number of events, the smallest effect
   that matters beside it, the design and its assumption in one sentence, the checks, what else changed, and what
   the design cannot show. Add one dated line to `logs/decisions.md`.

## Outputs

All in `outputs/estimate-effect/`.

- `effect.csv`: one row per design. `design, ratio, lower, upper, pct_change, pct_lower, pct_upper,
  expected_without_change, difference, difference_lower, difference_upper, changed_before, changed_after,
  periods_before, periods_after, interval, comparison_before, comparison_after`. A ratio of 0.70 means 30% fewer
  than the design's counterfactual.
- `periods.csv`: `period, starts, after, changed, comparison, ratio`. Period 0 starts on the change date.
- `checks.csv`: `check, value, lower, upper, verdict, note`.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.

## Rules

- Never "significant" alone. Give the size and the interval, and say whether the interval includes the smallest
  effect that matters.
- An interval that includes no change means "not shown", never "no effect".
- The plan is fixed before the after-period is seen. Never choose the window, the comparison or a lag because it
  gives the bigger effect.
- Never infer the change date from the data.
- With two changes within two periods of each other, report their joint effect. Do not split it.
- No design here proves cause. Say "consistent with", name the assumption, and list what was not ruled out.
- The intervals assume one period does not carry over into the next. On 4,000 invented datasets where it did
  (correlation 0.5; 27 periods before, 20 after), the 95% interval of `diff_in_diff` held the planted effect 85.8%
  of the time. `"serial_correlation_lags": 3` in the plan widens it: 89.5% (88.5 to 90.4), and 95.6% where
  periods were independent. That is closer, not cured. Prefer longer periods; with either, say the interval is too narrow.
- Claude never sets `"confirmed": true`.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/estimate-effect.json`, before the after-period is read where it can be. Never add it yourself.

- `too-few-periods`: fewer than 8 periods on either side of the change.
- `under-5-a-period`: the changed unit averages under 5 events a period, or over 20% of its periods are empty.
- `before-check-failed`: a before-period check in `checks.csv` reads FAIL.
- `serial-correlation`: one period's figure is correlated over 0.3 with the next and the plan sets no lags.
- `designs-disagree`: `diff_in_diff` and `interrupted_series` point in opposite directions.
- Another change happened within two periods of this one.
- Recording, definitions or coverage changed inside the window.

## Next

`quantify-uncertainty` for sensitivity to the plan's choices; `method-check` to test the design on invented data
with a planted effect; `result-review` before the result informs a decision; `data-report` to present it.
