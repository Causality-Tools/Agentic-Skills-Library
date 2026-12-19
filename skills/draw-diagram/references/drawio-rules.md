# draw.io rules, styles and export

Read before writing the first cell. The rules exist because a hand-written file that keeps them opens the
same way in the desktop app, in an editor extension and in the web editor, and shows a readable change in
version control. Files that fail to open nearly always hold a compressed page or depend on a shape library.

## The file

1. **Plain XML.** `<mxfile host="app.diagrams.net" type="device">`, one `<diagram name="..." id="...">` per
   page, and a literal `<mxGraphModel>` inside it. Never the encoded text the app can write on save.
2. **Standard shapes only.** A rounded rectangle and a `text` cell draw nearly everything. Also safe, because
   they are built in: `ellipse`, `rhombus`, `shape=cylinder3`, `shape=parallelogram`, `shape=hexagon`,
   `shape=note`. Never a shape library (`shape=mxgraph.<library>.<name>`), a stencil or an embedded image:
   they vanish in viewers that do not carry the library.
3. **Flat.** Every cell has `parent="1"` and absolute coordinates. No containers, no groups, no child
   geometry. A zone is an outline with `fillColor=none` and a bold label at its top left, drawn before the
   boxes that sit inside it.
4. **Order in the file is order on the page**: title, zones, boxes, loose text, connectors, legend.
5. **Ids** are unique on a page and say what the cell is: `z_` zone, `n_` box, `t_` loose text, `e_<from>_<to>`
   connector, `legend...` for every legend cell. In a file of several pages, add a page prefix.
6. **Background** `background="#FFFFFF"` on the model, so the picture reads on a dark page.
7. **Several pages**: the page tabs are at the bottom left of the editor and people miss them. Say so, and
   offer a file of its own for a page that will be shared alone. Then say which file is kept as the source.

## Labels

- `html=1;whiteSpace=wrap` on every box. In the XML attribute, markup is escaped: `&lt;b&gt;Name&lt;/b&gt;&lt;br&gt;detail`.
  A literal `<` in the text is `&amp;lt;`, an ampersand `&amp;amp;`.
- A box holds a bold name and one or two short lines. `·`, `→` and `≤` are fine and save words.
- Size the box for the text: about half the font size per character across, 1.2 times the font size per
  line down, 4 px clear each side. A 170 px box at 12 px takes about 27 characters a line.
- A connector label is at most 30 characters, better 1 to 3 words. It sits on the middle of the longest run
  and is the commonest defect: if it lands on a box or a bend, shorten it, drop it, or move its meaning
  into a box. `labelBackgroundColor=#FFFFFF` keeps the line from striking it through. Where a label must sit
  in an exact place, use a small `text` cell in the corridor beside the line instead.

## Connectors

- `edgeStyle=orthogonalEdgeStyle;rounded=1` and always side hints: `exitX;exitY;entryX;entryY`
  (0 to 1 across and down the box: right middle is `1` and `0.5`).
- Two boxes whose centres line up and that face each other need nothing more.
- A long connector gets waypoints, in a corridor: `<Array as="points"><mxPoint x=".." y=".." /></Array>` inside
  its `mxGeometry`. Waypoints only for these; hints alone route the short ones.
- **Bundle.** Ten calls from one group to another are one connector with one label, not ten lines. A
  connector may end on a zone: "everything in here".
- Arrowhead at the end acted on. No arrowhead means a plain association: say which in the legend.
- A free line (an axis, a lifeline) has no `source` or `target`; it carries
  `<mxPoint ... as="sourcePoint" />` and `<mxPoint ... as="targetPoint" />` in its geometry.
- Expect about one collision for every 15 connectors on the first export. The look finds them.

## Dashed and the legend

`dashed=1` on a box or connector means planned, not built. Use it for nothing else. As soon as anything is
dashed the page has a legend: an outline cell with id `legend`, and inside it one solid and one dashed sample
(`legend_solid`, `legend_dashed`) and a line on what an arrow means. A legend also explains each colour and
each shape used, and shows nothing the picture does not use.

## Styles to copy

| Cell | Style |
|---|---|
| Box | `rounded=1;absoluteArcSize=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#666666;fontFamily=Helvetica;fontSize=12;fontColor=#333333;` |
| Zone | `rounded=1;absoluteArcSize=1;arcSize=12;fillColor=none;strokeColor=#C9C9C9;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;html=1;fontFamily=Helvetica;fontSize=12;fontColor=#333333;` |
| Loose text | `text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontFamily=Helvetica;fontSize=11;fontColor=#666666;` |
| Connector | `edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontFamily=Helvetica;fontSize=10;fontColor=#666666;strokeColor=#666666;endArrow=block;endFill=1;labelBackgroundColor=#FFFFFF;exitX=1;exitY=0.5;entryX=0;entryY=0.5;` |

Colours, as fill and stroke. Pick at most four for one picture and give each one meaning:

| Fill | Stroke | A usual meaning |
|---|---|---|
| `#DAE8FC` | `#6C8EBF` | people and entry points |
| `#D5E8D4` | `#82B366` | the parts that do the work |
| `#FFF2CC` | `#D6B656` | data and state |
| `#FFE6CC` | `#D79B00` | messaging and edges of the system |
| `#E1D5E7` | `#9673A6` | sign-in and access |
| `#F8CECC` | `#B85450` | outside the system, owned by others |
| `#F5F5F5` | `#666666` | tooling and operations |

## Export

The desktop app has a command line. Find the app first; do not assume it.

| System | Usual place |
|---|---|
| macOS | `/Applications/draw.io.app/Contents/MacOS/draw.io` |
| Windows | `C:\Program Files\draw.io\draw.io.exe`, or under `%LOCALAPPDATA%\Programs\draw.io\` |
| Linux | `drawio` on the path |

```sh
<draw.io> -x -f png -p 1 -b 20 -s 1.5 -o <name>.png <name>.drawio     # the picture to look at and publish
<draw.io> -x -f svg -p 1 -b 20 -o <name>.svg <name>.drawio            # only when SVG is asked for
<draw.io> -x -f xml -u -o <new>.drawio <old>.drawio                   # a compressed file as plain XML
```

- `-p` is the page, counted from 1 in current versions and from 0 in old ones: on "Invalid page index" use
  the other. One page per run. `--help` lists the options of the version installed.
- `-b` is a border in px, `-s` the scale: 1.5 gives a sharp picture at page width.
- The app prints noise about its own runtime on the error stream. Judge by whether the file was written.
- Give the run a time limit (`--timeout 60`) and do not start it again unasked if it hangs.

## The look

Read the exported PNG, every time, and check:

1. No box or label on top of another, nothing cut off at the edge, and no empty band at a side: a title
   or legend cell wider than the drawing pads the picture.
2. Every label is whole inside its box; no word broken across lines.
3. No connector through a box or under a label; no two connectors on top of each other.
4. Each arrowhead is at the right end, and each connector touches both its boxes.
5. Dashed things are the planned ones, and the legend says so and explains each colour.
6. The main path reads left to right or top to bottom without the eye going back.
7. The picture says what the list said: count the boxes and the connectors against it.

Fix by replacing the one attribute that is wrong (a coordinate, a hint, a label); the flat structure makes
each cell a line that can be found by its id. Then export and look again.

## Repairing or editing a file someone else made

- Run the checker first. It says whether pages are compressed and which cells use a shape library.
- A compressed file: write a plain copy with the `-f xml -u` export above, as a new file, and check that.
- Shape-library cells: propose replacing each with a labelled rounded box, and ask before doing it.
- Nested cells: moving them to the page means recomputing their coordinates. Propose it; do not do it silently.
- Files named `.$<name>.drawio.dtmp` or `.bkp` are the app's own working copies. Leave them; keep them out of Git.
- Record beside the diagram, where the project keeps such notes, the export command and what the picture
  was drawn from. A picture that looks authoritative is treated as authoritative.
