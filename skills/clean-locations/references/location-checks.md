# Location checks: config, flags and the limits of the geometry

Read this when drafting `config/clean-locations.json`, when a flag needs explaining, or when deciding whether the
standard-library geometry is enough for the job.

## Config keys

One file covers every table and both scripts. Each script works on the table named by `--in` (the file name
without `.csv`), or on every table of a folder: `match_names.py` reads its `names`, `check_points.py` its `points`,
and a table with neither is copied through unchanged.

| Key | Meaning |
|---|---|
| `confirmed` | `true` only when a person has agreed the mapping and the options |
| `tables.<table>.names[]` | one entry per name column: `column`, `reference`, `mapping` |
| `reference` | `{"file": ..., "column": ...}` for a table of official names, or `{"file": ..., "property": ...}` for a boundary file |
| `mapping` | `{"value exactly as written": "official name"}`. Every target must be in the reference |
| `tables.<table>.points` | `lat`, `lon`, optional `area` (the column naming each row's area), optional `boundaries` (`file`, `property`) |
| `edge_tolerance_m` | a point this close to its claimed area, in metres, is `near_edge`, not `outside_area`. Default 0 |
| `repair_swapped` | `true` lets the script write the swapped pair into `__clean` when the swap is proved |
| `personal` | columns that are about a person or will later be removed or made coarser by `protect-personal-data`. Columns marked personal in `config/dictionary.json` (beside this config) are added. Their values are written `[changed]` in the logs and both check files. To draft a mapping for such a column, read its distinct values in the table itself |

## Names

A value is accepted if it is exactly a reference name, replaced if it is a key of the mapping, and otherwise
`unmatched`: blank in `__clean`, listed as an issue. Blank and placeholder values (`N/A`, `unknown`, `-`) are
`missing`.

The suggestions file is how the mapping gets drafted:

| `why` | What it means | How far to trust it |
|---|---|---|
| same after removing case, spacing, accents and punctuation | `NORTH  DEPOT` for `North Depot` | safe to propose; still confirmed by a person |
| closest reference name (similarity 0.95, next 0.38) | one name is at least 0.85 similar and 0.10 clear of the next | a likely typo; the person checks each one |
| two reference names are about as close | `Newton` against `Newtown` and `Newton Hill` | do not propose; ask |
| no reference name is close | a place missing from the list, or not a place | do not propose; ask whether the list is complete |

Why not apply close matches automatically: two real places often differ by one letter, and a wrong merge moves
records silently to another place. A mapping line a person read is cheap; a wrong merge is found months later.

Two official places with the same name (a `Kingston` in two regions) cannot be told apart by name. Use a second
column: build the reference as `region | name`, and the data value the same way, before matching.

## Point flags

The first test that applies gives the flag. If the table already has `<area>__clean` from `match_names.py`, that
is the claimed area.

| Flag | Test | `__clean` | What to do |
|---|---|---|---|
| `missing` | both blank | blank | nothing |
| `unreadable` | one blank, or not a number (a decimal comma is read) | blank | check the source; degrees-minutes-seconds text needs converting first |
| `zero` | latitude 0 and longitude 0 | blank | a failed lookup wrote it |
| `swapped` | the swapped point is inside the row's claimed area and the point as written is not | blank, or the swapped pair if `repair_swapped` | confirm, then allow the repair |
| `out_of_range` | latitude beyond 90 or longitude beyond 180 | blank | check the source. The text says if swapping would bring it in range, but that alone proves nothing |
| `unknown_area` | the claimed area is not in the boundary file | kept | standardise the area name, re-run |
| `near_edge` | outside its area by no more than `edge_tolerance_m` | kept | usually nothing: boundaries are simplified and positions drift |
| `outside_area` | inside range, outside its claimed area | kept | the point or the label is wrong. The text gives the distance, the area it does fall in, and whether reversing a sign would fix it |
| `outside_all` | no area column, and inside none of the areas | kept | outside the territory, or wrong coordinates |

Why a swap needs the area as evidence: a latitude of 154 with a longitude of 2 "can only" be read the other way
round, yet the more common cause is one mistyped digit. Only landing inside the place the row itself names
supports the swap. Without a boundary file and an area column the script never calls a point swapped.

Not tested by the script, worth a look when the counts allow: many rows at exactly the same point (a default or
the centre of an area standing in for an address), coordinates with one or two decimals (rounded to kilometres),
and numbers in the hundreds of thousands in the coordinate columns (a national grid, not degrees).

## What the standard-library geometry does

- **Point in polygon** by ray casting: count how many edges a line from the point crosses. Holes are respected
  (a point in a hole is outside), and so are areas made of several parts.
- **Distance to an area** on a flat local grid: one degree of latitude as 110,574 m and one of longitude as
  111,320 m times the cosine of the latitude. Good to a few percent for distances under about 100 km.

Its limits:

- Edges are straight lines in longitude and latitude. That is how boundary files are drawn, so containment agrees
  with other tools, but a point within a few metres of an edge can fall either side. Set `edge_tolerance_m` to
  the accuracy of the boundary file (often 20 to 100 m) and of the positions.
- A polygon that crosses the 180th meridian or contains a pole is not handled.
- Every point is tested against every area. That is fine for tens of thousands of points and hundreds of areas,
  slow beyond.
- The boundary file must already be in longitude and latitude. The script stops if the file declares another
  system or has vertices out of range.
- It checks that rings are closed and features are polygons with a name. It does not find self-crossing rings,
  overlaps or gaps between areas. An overlap shows up as a point that is inside two areas: the row passes if its
  claimed area is one of them.

## What a geo library adds

If `shapely`, `pyproj` or `geopandas` is installed, or the person agrees to install one, use it when any of these
is true. Say which package and what for before installing.

| Need | What the library gives |
|---|---|
| Boundaries in a national grid or another system | reprojection to longitude and latitude (`pyproj`) |
| Shapefile, GeoPackage or other formats | readers (`geopandas`) |
| Hundreds of thousands of points or thousands of areas | a spatial index, so each point meets only nearby areas |
| True distances, or buffers in metres | projected geometry and geodesic distance |
| Broken boundaries: self-crossing rings, slivers, overlaps | validity tests and repair (`shapely`) |
| Areas across the 180th meridian | correct handling |

Write the code to the same output contract: the same columns, flags and log rows. Check the library against
`check_points.py` on a sample of 100 rows; they should agree except within the edge tolerance.

## Boundary files as reference data

Record in `logs/decisions.md` which boundary file was used, its publisher, its date and its licence. Boundaries
change: a point that was inside an area last year can be outside it after a redraw, so use the boundaries in force
for the period of the data. The script never edits the file. If an area is missing or misnamed, report it.
