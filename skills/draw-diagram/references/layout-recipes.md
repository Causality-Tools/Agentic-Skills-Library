# Layout recipes

draw.io places nothing for you: every coordinate is yours. Read the recipe for the kind being drawn, write
the grid as a small table of id, x, y, width and height, and only then write cells.

## For every kind

- Work on a 10 px grid. Leave 40 px clear round the page. The title is one line at the top left; the legend
  sits at the bottom left, clear of everything. Neither is wider than the drawing.
- Usual box sizes: 170 x 70 or 180 x 70 for a bold name and one line, 210 x 60 for a longer single line.
  Boxes in one column share a width; boxes in one row share a height.
- A **corridor** is the empty band between two columns or rows: 80 px, or the width of the label it carries
  plus 40 px if that is more (a label is about 5 px a character at 10 px). Nothing but connectors and their
  labels goes in a corridor.
- Line up the centres of two boxes that are joined, so the connector is one straight run. A connector with
  a bend puts its label on the bend.
- A zone is 20 px wider than its boxes on each side and 40 px taller at the top, for its own label.
- Keep one corridor free above or below the zones for the long connectors, and give each long connector
  two waypoints in it.
- One page holds up to 15 boxes and 20 connectors. More than that is two pictures.

## 1. Boxes and arrows (an architecture, a system, a set of parts)

- Columns by role, left to right: who uses it, where they come in, the parts that do the work, where data
  is kept, systems owned by others. At most five columns and four rows.
- One zone for each boundary that matters: what is ours and what is not, or one per place it runs.
- An arrow goes from the one that starts the exchange to the one that answers. Its label is a verb and
  what moves ("reads orders"). A protocol goes in the label only when the readers need it.
- A data store is `shape=cylinder3;boundedLbl=1;size=10;` and 10 px taller than its neighbours.
- One colour per role, explained in the legend. Planned parts are dashed.

## 2. A flow or process

- One direction: top to bottom, or left to right for six steps or fewer.
- The path taken when all goes well is one straight column (or row). Exceptions step out to a side column
  and come back along a corridor.
- Shapes: `ellipse` for the start and each end, a rounded box for a step, `rhombus` for a decision. A
  decision is at least 180 x 90 and asks a question of at most four words; each way out is labelled
  ("yes", "no") and leaves from a different corner.
- A loop back leaves from the top or bottom of the side box and returns with one waypoint in the corridor,
  entering the earlier step from the side.
- One start. Every path reaches an end. Who does each step: a zone per actor, as rows or columns.

## 3. A sequence

- The participants are boxes in one row across the top, 140 x 50, centres 220 px apart, in the order they
  first speak. At most six.
- A lifeline is a free vertical line from under each box to the bottom: thin, grey, solid, `endArrow=none`.
  Not dashed: dashed means planned.
- A message is a free horizontal connector from one lifeline's x to another's, one message per row, rows
  40 px apart, time running down. Its label is numbered and sits above the line
  (`verticalAlign=bottom`): "1 · asks for the order". At most 15 messages.
- A reply has an open arrowhead (`endArrow=open;endFill=0`). Say so in the legend.
- A condition or a wait goes in a `shape=note` cell at the right, level with the message it explains.
  Do not draw a message from a participant to itself: say it in a note.

## 4. A data model

Drawn from a written description of the tables: each table's name, what one row is, its key, and each link
with its two ends and how many rows each end may have. The `data-model` skill writes one (`model.md` and
`config/data-model.json`). Draw what that description declares and nothing more.

- A table is two cells, the same width (220), one on top of the other and touching: a filled header with
  the bold table name and, under it, what one row is; and a body with `align=left;verticalAlign=top;spacingLeft=8;`
  listing one column a line.
- The body lists the key first (`PK`), then columns that refer to another table (`FK`), then columns that
  must be unique (`UQ`), then at most five others, then "… n more columns". Its height is 15 px a line plus 10.
- Tables that others refer to (reference tables, dimensions) go to the right or round the outside; the
  tables that refer to them (events, facts) go to the left or the centre.
- A link is one connector from the body of the table that refers to the body of the table referred to,
  leaving and arriving level with the columns it joins (set `exitY` and `entryY` to that line's height).
  Its label names the columns: "site_id → site_id". Ends: `startArrow=ERzeroToMany` or `ERoneToMany` at the
  many end, `endArrow=ERmandOne` at the one end, or `ERzeroToOne` when the reference may be blank, with
  `startFill=0;endFill=0;startSize=10;endSize=10`. These markers are built in.
- A table with no declared link stands alone. Never draw a line because two names look alike. If the
  description says why there is no link, put it in a `shape=note` cell beside the table.
- The legend explains the two ends and the marks `PK`, `FK`, `UQ`.

## 5. A timeline

- Time runs left to right on one line. Each dated point is a marker: an `ellipse` 16 x 16, all at the same
  height, 200 px apart unless true spacing matters. If spacing is not to scale, the title says so.
- The line itself is a connector from each marker to the next (`endArrow=none`, right side to left side),
  so nothing lies on top of anything.
- Each point has a box, alternately above and below the line, 160 x 70, centred on its marker and joined
  to it by a short straight connector with no arrowhead. The bold first line of the box is the date or
  period; the second says what happens.
- What has happened is solid. What is planned is dashed, with the legend. At most ten points in a row;
  a longer story is two rows or two pictures.
