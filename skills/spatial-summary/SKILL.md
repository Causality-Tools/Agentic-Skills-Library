---
name: spatial-summary
description: Summarises records by area or grid cell - assigns points to boundary areas and to a regular grid, counts cells that add up to their area, gives rates per population and per square km with intervals, flags small numbers, and writes a map-ready table and GeoJSON. Use when asked for counts or rates by region, district or site, a table ready for mapping, where records concentrate, or a grid or hexagon summary. Not for checking or repairing coordinates and place names (use clean-locations) or deciding what is safe to publish (use disclosure-check).
metadata:
  category: Analyse
  version: "0.2"
  origin: "Adapted from the Open Agent Skills Hackathon (WHO Collaboratory) - Team A spatial-counts; area and hexagon aggregation from a demonstration dashboard"
---

# Spatial summary

Answers: **How many records fall in each area or cell, and at what rate?**

## When to use

Records carry a location (coordinates, or the name of an area) and the question is "where": counts and rates by
area, a finer grid inside the areas, or a table and boundary file a map can be drawn from.

Not for: fixing swapped or impossible coordinates or misspelt place names (`clean-locations`); suppression before
publishing (`disclosure-check`); drawing the map (`build-dashboard`, `data-report`). It does not test whether a
cluster is more than chance.

## Needs

- Records with latitude and longitude in decimal degrees, or a column holding the area's key.
- A boundary file in GeoJSON, in longitude and latitude, with one property that names each area uniquely.
- For rates: population or exposure, one row per area, with the same key and for the same period.
- The bundled script needs only the Python standard library, hexagons included. A geo library is optional (see
  the reference).
- A person to confirm which location is meant (where it happened, or where it was recorded), the area level, the
  grid size and the population source.

## Steps

1. **Look.** List the location columns and what each means. For the boundary file give the number of areas, the
   key property and whether it is unique. Coordinates outside -180 to 180 are projected metres, not degrees: stop.
2. **Check.** Run
   `python scripts/spatial_summary.py --in <table> --areas <file.geojson> --area-key <property> --lat <col> --lon <col> --out outputs/spatial-summary --check`
   (or `--area-col <col>` when the table already names the area). It prints rows assigned and not assigned, by reason.
3. **Deal with rows not assigned.** They are never moved to the nearest area. Send them to `clean-locations`; until
   fixed they stay in the total as `(not assigned)`.
4. **Choose the units.** Areas when each has a population and a name people use. Add `--grid-m <metres>` to see the
   pattern inside areas: pick a size at which most occupied cells reach the minimum count, and state it. Squares
   are the default: use them when cells must line up with other gridded data, nest into larger squares, or be
   explained in one sentence. Add `--grid-shape hex` for hexagons, `--grid-m` across the flat sides, when the eye
   will compare neighbours: all six are the same distance away and no cell touches another at a corner only.
   Neither gives a rate: cells have no population.
5. **Run** without `--check`. Add `--population <csv> --pop-key <col> --pop-col <col> --per <n>` for rates, and
   `--assigned data/work/spatial-summary/assigned.csv` to keep the row-level result. To repeat a run, keep the settings in
   `config/spatial-summary.json` (same names, with underscores) and pass `--config`.
6. **Fix the class breaks once.** The first run writes `breaks.json`. Every later map of the same measure (another
   period, another filter) passes `--breaks <that file>`, so one colour means one range everywhere.
7. **Read the result.** Area counts plus `(not assigned)` equal the row count. Cell parts add up to their area.
   Areas with no records show 0; areas with no population show no rate.
8. **Hand on** the tables with the projection, grid size, breaks and the count not assigned stated. Run
   `disclosure-check` before anything is published.

Read [references/geometry.md](references/geometry.md) before choosing a grid size or projection centre, explaining
the method, the hexagon arithmetic, using a geo library, or changing the class breaks.

## Outputs

In `outputs/spatial-summary/`:

- `areas.csv`: `area`, `count`, `value_sum`, `population`, `rate`, `lower`, `upper`, `per`, `area_km2`, `per_km2`,
  `small`, `class`; a last row `(not assigned)`.
- `areas.geojson`: the boundaries with the key property and the same columns, ready to draw.
- `cells.csv` (with a grid): one row per part of a cell inside one area. `cell`, `area`, `count`, `value_sum`,
  `cell_count`, `cell_parts`, `small`. A point outside every area keeps its cell, under `(not assigned)`.
- `cells.geojson`: one square or hexagon per cell with `cell`, `count`, `per_km2`, `small`, `class`.
- `breaks.json`: the measure and its scale, the breaks and the legend labels, for areas and for cells. Reuse
  on a different measure or scale is refused.
- `method.json`: projection and centre, grid size and shape, join key, rows by status, minimum count.
- `commands.json`: for each file here, the command that wrote it, and the stop rules accepted.
- `data/work/spatial-summary/assigned.csv` (only with `--assigned`): `_row`, `area`, `cell`, `status`. Row level: never published.

## Rules

- Test points against boundaries in longitude and latitude. Measure distance, area and the grid in projected
  metres, never in degrees, and name the projection.
- A point belongs to the area that contains it. No nearest-area guesses, no matching of similar names.
- A map of areas of unequal size shows a rate or a density, never a raw count. Equal cells may show counts.
- Cells add up to their area because a cell cut by a boundary is counted in parts. Never give a whole cell to the
  area holding its centre: that moves points into the wrong area.
- A count from 1 to 4 (below `--min-count`) is flagged `small`, gets no class, and is hatched on a map, not coloured.
- The script's projection treats the earth as a sphere, so distances and areas can be out by up to about 0.5%
  (1% near the poles). Say so beside any area or density.
- Keep the projection centre, grid size and shape fixed across runs (`--centre`, `--grid-m`, `--grid-shape`): cell
  names depend on them.
- A rate uses the population at risk in that area. Events that happen where people work or visit, set against
  where people live, mislead: say which population was used.

## Flag and go on

Nothing in this skill stops the work. Where it says ask, wait or stop: note the question, take the choice that is easiest to
undo, and go on. Hold back only a step that cannot be undone, such as deleting, sending or publishing, and do the rest.

A rule with a name is checked by the script. One that fires ends the run: exit 1, the first line
`STOP <name>: ...`, nothing written. To go on regardless, a person adds the name to `"accept"` in
`config/spatial-summary.json`, passed with `--config`. Never add it yourself.

- `not-assigned`: more than 2% of rows are not assigned. `overlapping-areas`: a row lies inside more than one area.
- `population-missing`: a population is missing for an area that has records.
- `cells-too-small`: more than half of the occupied cells are below the minimum count. Use a larger grid.
- `span-too-wide`: the areas span more than 1,000 km, or come within 10 degrees of a pole. Use a geo library and a
  named projection.
- An area expected to have records has none: check the join key before reporting a zero.

## Next

`disclosure-check` before publishing; `build-dashboard` or `data-report` to draw the map; `clean-locations` for
rows not assigned; `time-series` for the same counts over time.
