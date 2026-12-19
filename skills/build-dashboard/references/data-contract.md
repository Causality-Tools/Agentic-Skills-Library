# The dashboard contract

One file, `data.json`, carries everything the page shows. `scripts/build.py` puts it, `style.css` and
`app.js` into `template.html`. `assets/data.json` is a small worked example on invented orders.

## Why cells, not estimates

A filter must give the same answer the analyst would get from the records. So the file holds **additive
cells**: for each combination of the dimensions, the counts a measure is made of. The page adds up the
cells a filter selects and applies the formula again. It never adds up rates, medians or interval ends.

| Measure kind | A cell holds | The page computes |
|---|---|---|
| `share` | `k` (numerator) and `n` (denominator) | k ÷ n with a Wilson interval |
| `count` | `n` | the sum, with no interval and a stated reason (`why_no_interval`) |
| a mean (add it yourself) | `n`, the sum and the sum of squares | mean ± t × standard error |
| a median, a model estimate | cannot be rebuilt from cells | show it for fixed groups only, and say it does not follow the filters |

## The blocks

```json
{
 "meta": {"title": "...", "subtitle": "...", "data_to": "2026-06-30", "synthetic": true, "interval_level": 95,
          "uses": ["what the figures could help decide"], "method": ["..."], "limits": ["..."],
          "sources": ["..."], "coverage": "what a test against known answers found, or null"},
 "dims": {"month": {"label": "Month", "values": ["2026-01", "2026-02"], "incomplete": ["2026-02"]},
          "site": {"label": "Depot", "values": ["Depot A", "Depot B"]},
          "channel": {"label": "Channel", "values": ["Online", "Phone"]}},
 "view": {"time": "month", "series": "channel", "rows": "site", "filters": ["site", "channel"], "min_cell": 10},
 "measures": [{"id": "late_share", "label": "Share of delivered orders that were late", "kind": "share", "k": "late", "n": "delivered"},
              {"id": "orders", "label": "Orders placed", "kind": "count", "n": "orders", "why_no_interval": "A full count, not an estimate."}],
 "cells": {"columns": ["month", "site", "channel", "orders", "delivered", "late"],
           "rows": [[0, 0, 0, 262, 262, 16]]},
 "expect": [{"measure": "late_share", "where": {}, "e": 0.127, "lo": 0.119, "hi": 0.136, "n": 5549},
            {"measure": "late_share", "where": {"channel": "Phone"}, "e": 0.156, "lo": 0.133, "hi": 0.182, "n": 840}],
 "confidence": {"high": {"min_n": 400, "max_half_width": 0.03}, "medium": {"min_n": 100, "max_half_width": 0.06}},
 "quality": [{"check": "Orders not yet delivered", "count": 143, "of": 5692, "note": "All in the latest month."}],
 "publication": {"title": "...", "statement": "...", "note": "...", "columns": ["Depot", "Online", "Phone"],
                 "rows": [["Depot A", "8%", "12%"], ["Depot C", "17%", null]], "rules": ["..."]}
}
```

- In a cell row, a dimension is the position of its value in `dims.<name>.values`; the rest are counts.
- `view` names which dimension is the time axis, which draws one line each (four values at most, or
  the page draws one line for the selection), which makes the rows of the breakdown, and which get a
  filter. `min_cell` is the smallest count a figure may rest on and still be drawn.
- `expect` is the page's test. The generator works these figures out **from the records**, not from the
  cells (a row of `summary.csv` from `summarise-data` serves as it stands: estimate, lower, upper, denominator). `build.py` refuses to build if the cells do not reproduce them, and the page shows a warning
  banner if its own script does not. Give every measure for the whole dataset (`"where": {}`) and two
  or three filtered selections, rounded to 6 decimals.
- `confidence` is the rule a person confirmed in `config/quantify-uncertainty.json`, copied: a share
  rates High or Medium when it rests on at least `min_n` records and half its interval is within
  `max_half_width`; otherwise Low. Add `"width_scale": "relative"` when that rule measures the width
  as a share of the figure. The page applies these two tests afresh to every selection; a rule that
  also tests completeness or coverage cannot be recomputed here, so say that under the rule.
- `publication` holds the released table exactly as `disclosure-check` cleared it
  (`outputs/disclosure-check/<table>.published.csv`): strings as they will be read, `null` where that file shows a
  withheld figure (`[c]`), and the rules from `<table>.disclosure.json`. `--public` builds a file with only
  `meta` and `publication` in it, with no filters, so two views cannot be subtracted to recover a
  hidden figure.

## One formula, in two places

The generator and `app.js` must compute the interval identically. Use this in the generator:

```python
import math
Z = 1.959964                                   # 95%; 1.644854 for 90%, 2.575829 for 99%

def wilson(k, n):
    if not n:
        return 0.0, 0.0, 0.0
    p, d = k / n, 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)

cells = (df.groupby(["month", "site", "channel"])
           .agg(orders=("order_id", "size"), delivered=("is_delivered", "sum"), late=("is_late", "sum"))
           .reset_index())                     # then replace each dimension value by its position
```

If you change the formula, change `wilson` in `app.js` and in `build.py` to match, and say which method
the page uses in `meta.method`.

## What each section is for

| Section | It must tell the reader |
|---|---|
| At a glance | One sentence written from the figures, the headline cards with intervals, what the figures show, what they could help decide |
| Over time | The measure by period, each line with its interval band, incomplete periods shaded, the numbers in a table |
| Breakdown | Each group's figure as a bar with an interval whisker, its count and its confidence rating |
| Is the data good enough? | The checks made before any figure: counts and denominators, and what each means for reading the page |
| How far to trust each figure | The rule in words, the rating of every group, and whether the intervals were tested against known answers |
| Method, limits and sources | How the figures are made, what they cannot show, where the data came from |
| Publication view | The released table, the rules applied, and nothing a filter could undo |

## Changing the starter

- **Colours** are named by job at the top of `style.css`, once for light and once for dark. Series
  colours follow the value's position in its dimension, so a filter never repaints a line.
- **Controls** are plain `select` and `button` elements, so the keyboard and screen readers work. A new
  control must be one too. The breakdown's row names are buttons that set the filter.
- **Charts** are SVG text built in `app.js`: `ribbon()` draws lines with bands, `dotbar()` one bar with
  its whisker. A point below `min_cell` breaks the line and is listed as "too few to show".
- **A new section** needs a heading, a caption, the scope it covers, and a table of its numbers.
- **A map** needs outlines embedded as SVG paths made by the generator (from `spatial-summary`), never
  a tile server. Simplify the outlines; keep the file under 5 MB.
- Do not add a library. If a chart needs one, it belongs in a different tool.

## Options of the build

`build.py --in <folder> --out <folder> [--config <file>] [--check] [--public]`. Config keys, all optional:
`personal` (column names), `allow_links` (false: links out of the page are refused), `max_cells` (20,000),
`name` (`dashboard`, the file's name), `accept`.
