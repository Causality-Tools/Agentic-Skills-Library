# Geometry, grids and class breaks

Read this before choosing a grid size, shape or projection centre, explaining the method, using a geo library,
or changing the class breaks.

## Two coordinate spaces, each for its own job

- **Longitude and latitude, for "which area?".** A GeoJSON boundary is a set of straight lines between points in
  longitude and latitude, so that is where a point is tested against it. Projecting only the corners of a long
  edge and joining them in metres moves the edge: by about 115 m in the middle of a 65 km east-west edge at 54
  degrees north.
- **Projected metres, for distance, area and the grid.** A degree of longitude is 111 km at the equator and 65 km
  at 54 degrees north, so nothing can be measured in degrees.

## The projection the script uses

Lambert azimuthal equal-area, on a sphere of radius 6,371,007.2 m, centred on the middle of the boundary file's
extent (rounded to 0.01 degrees) or on `--centre lat,lon`.

- **Equal-area** means every grid cell covers the same ground, so counts per cell are densities and can be compared.
- **Accuracy.** The projection stretches shapes by under 0.1% within 500 km of the centre and 0.3% at 1,000 km. The
  sphere differs from the true Earth by up to about 0.5% in distance and area (1% near the poles). Tested: region
  areas matched the closed-form answer on the sphere to 0.0001%, and distances to 0.005% over 280 km.
- **Pin the centre.** Cell names are column and row numbers counted from the centre. A different centre is a
  different grid. Put `centre` and `grid_m` in `config/spatial-summary.json` after the first run.
- Beyond 1,000 km, near a pole, or when results must match an official grid, use a geo library and state the named
  coordinate system instead.

## Point in area

Ray casting with the even-odd rule over all rings, so holes count out and multi-part areas work. A bounding-box
test runs first. Areas are tried in key order.

- A point exactly on an edge shared by two areas lands in exactly one of them (for edges that run north-south or
  east-west, the area to the east or north). The same point always gets the same answer.
- A point inside two areas means the boundary file overlaps itself. The first area in key order is taken and the
  row is marked; any such row is a stop condition.
- A point in no area is `outside every area`. Common causes: swapped latitude and longitude, a sign error, a
  coastline drawn too tight, a real location outside the study area. None is fixed by guessing.

## Cells that add up

Each row gets an area (from the boundary test) and a cell (from its projected position). The summary unit is the
pair, so:

- the parts of an area add up to the area's count exactly;
- the parts of a cell add up to the cell's count (`cell_count`);
- no point is counted in an area it is not in.

`cells.geojson` draws whole squares with the cell total. To draw the parts, clip each square to the boundaries
with a geometry library. The shortcut of giving a whole cell to the area that holds its centre also adds up, but
it moves every point in the far part of a border cell into the wrong area; do not use it for figures by area.

Density per square km is given for whole cells only. A part's ground area is not known without clipping.

## Grid size

- Start at 1 km for a town, 5 to 10 km for a region. State the size with every map.
- Too small: most cells hold 1 to 4 records, which is noise and a disclosure risk. Too large: the pattern is lost.
  Aim for most occupied cells at or above the minimum count.
- A pattern that appears at one grid size and vanishes at another, or with the grid shifted by half a cell, is an
  effect of the grid. Try one other size before calling anything a hot spot. The same applies to areas: different
  boundaries give different pictures from the same points.

## Squares or hexagons

`--grid-shape hex` makes the cells hexagons, points up, `--grid-m` metres across the flat sides, which is also the
distance between the centres of neighbours. A hexagon covers 0.866 x `grid_m` squared, so a 5 km hexagon is
21.65 square km against the square's 25; `method.json` gives the figure used for density.

It is plain arithmetic on the projected metres, with no library. A point's position is written in the grid's two
axes (one along the rows, one 60 degrees from it), a third coordinate is added so that the three sum to zero, all
three are rounded, and the one that rounding moved furthest is put right from the other two. That gives the
nearest hexagon centre. A cell is named `h<column>_<row>`. Cells are counted in (area, cell) parts exactly as
squares are, so they add up to their areas.

| Use | When |
|---|---|
| Squares | Cells must line up with other gridded data or a published grid, nest into larger squares, or be explained in a sentence |
| Hexagons | The map is read for where counts concentrate: every neighbour is one cell-width away and shares an edge, so a cluster is not stretched along the grid's rows and columns |
| Areas, not cells | A rate per population is wanted: a cell has no population |

Tested on 5,000 invented points over four areas at 20 km: 173 hexagons, their counts adding up to every area and to
the 2,172 points outside them. These hexagons are equal in ground area because the projection is. They are not
the cells of a worldwide hexagon index, and their names mean nothing outside this projection centre and size.

## Other options of the script

`--value <column>` sums a numeric column beside the count. `--min-count` (5) is the count below which a figure is
flagged small. `--classes` (5) is the number of colour classes. `--level` (0.95) is the level of the rate intervals.

Each may be set in `--config` instead, under the same name with underscores (`area_col`, `area_key`, `pop_col`, `pop_key`, `grid_m`, `grid_shape`, `min_count`); a flag on the command line wins.

## What a geo library adds

| Library | Adds |
|---|---|
| `pyproj` | Named coordinate systems and the true Earth shape: national grids, input in projected metres, exact distances |
| `shapely` | Clipping cells to boundaries, areas of parts, buffers, distance from a point to an area, repair of invalid shapes |
| `geopandas` | Shapefiles and GeoPackages, and fast joins of many points to many areas |
| `h3` or another hexagon library | Hexagon cells with stable worldwide names |

Ask before installing any of them. With a hexagon library, take each point's cell from its latitude and longitude at a stated resolution,
keep the (area, cell) parts exactly as above, and note that such cells are not all the same ground area (nearly
equal within a region, tens of percent apart across the globe), so compare distant cells by density per square km.

## Rates

- **Per population:** count / population x `per`, with the exact Poisson interval on the count. The population
  must be the people or units that could have produced the records, for the same period.
- **Per square km:** count / area. Useful when no population exists; it mostly shows where people are.
- A total rate is the summed counts over the summed populations, never the mean of the areas' rates.
- An area with few people gives an unstable rate: a single record can make it the highest on the map. Read the
  interval, not the colour.

## Class breaks

- **Chosen once.** Breaks are computed on the first run over every unit at or above the minimum count, saved in
  `breaks.json` with their legend labels, and reused for every later view of the same measure. Recomputing them for
  each filter or period makes the same colour mean different things.
- **Quantile breaks** (classes holding equal numbers of units) are the default because counts and rates are
  usually skewed. Each break is cut down to three significant figures, and classes are assigned with those cut
  numbers, so the legend states exactly what was used. A value equal to a break joins the upper class.
- Five classes at most; never more classes than distinct values. Use one sequential colour ramp, light to dark.
- Equal-width breaks suit a measure with a natural scale (percent complete). A measure with a meaningful middle
  (change since last year) needs breaks placed around that middle and a two-sided ramp.
- Units below the minimum count get no class. Zero is a real value and takes the lowest class.
- State the rule under the map: "five classes of equal size; hatched areas have fewer than 5 records".
