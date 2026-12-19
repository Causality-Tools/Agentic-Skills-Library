"""Builds a Word document from a checked report draft. Writes one file; changes nothing else.

    python3 build_docx.py --in <draft.md> --out <file.docx> [--template <house .docx or .dotx>]

Front matter used: title (required), subtitle, date (YYYY-MM-DD), author, version, marking (printed at the
top and bottom of every page), page (a4 or letter; a4 unless set). Markdown read: '## ' and '### ' headings,
paragraphs, '- ' and '1. ' lists, pipe tables, a picture ![caption](file.png or .jpg) on a line of its own
(the caption is also its alt text), **bold**, *italic* and [text](https://link). Source tags {S-1} are taken
out. A cell that says exactly Green, Amber or Red (or On track, Met, At risk, Off track, Late) is shaded to match;
the word stays. With --template the template's styles (fonts, colours, headings) are used; its headers, footers
and logos are not.
Running twice gives the same file, byte for byte.

STOP leftover   the draft still holds a template marker, comment, TODO or <placeholder>: nothing is written.
Exit 0 written, 1 stopped by a rule, 2 could not run. The last line gives counts.
"""
import argparse, pathlib, re, struct, sys, zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape

TAG = re.compile(r"\s*\{[A-Z][A-Z0-9]*-[^{}]*\}")
LEFT = re.compile(r"<!--|\bTODO\b|\bTBC\b|\bTBD\b|\[to supply\]|<[a-z][^<>\n]{0,40}>|\{[^{}]*\|[^{}]*\}|\(optional\)", re.I)
INLINE = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\((https?://[^)\s]+)\)")
RAG = {"green": ("C6EFCE", "006100"), "amber": ("FFEB9C", "9C5700"), "red": ("FFC7CE", "9C0006")}
RAG.update({"on track": RAG["green"], "met": RAG["green"], "at risk": RAG["amber"], "off track": RAG["red"], "late": RAG["red"]})
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
NS_DOC = (W + ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
          ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
STYLES = {"Title": "title", "Subtitle": "subtitle", "Heading1": "heading 1", "Heading2": "heading 2",
          "Caption": "caption", "ListParagraph": "list paragraph"}
OWN_STYLES = """<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="240"/></w:pPr><w:rPr><w:color w:val="595959"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="200"/></w:pPr><w:rPr><w:i/><w:color w:val="595959"/><w:sz w:val="18"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="60"/><w:ind w:left="360"/><w:contextualSpacing/></w:pPr></w:style>"""
EXTRA_STYLES = """<w:style w:type="paragraph" w:customStyle="1" w:styleId="TableText"><w:name w:val="Table Text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="19"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="Figure"><w:name w:val="Figure"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/></w:pPr></w:style>"""


def front_matter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---": return {}, text
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None: return {}, text
    fm = {}
    for l in lines[1:end]:
        k, _, v = l.partition(":")
        if k.strip(): fm[k.strip()] = re.sub(r"\s+#.*$", "", v).strip().strip('"')
    return fm, "\n".join(lines[end + 1:])


class Doc:
    def __init__(self, width):
        self.width, self.body, self.links, self.images, self.lists, self.figures = width, [], [], [], 0, 0

    def runs(self, text, bold=False, colour=None):
        out, pos = [], 0
        def run(t, b=False, i=False):
            if not t: return ""
            props = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + (f'<w:color w:val="{colour}"/>' if colour else "")
            return f'<w:r>{"<w:rPr>" + props + "</w:rPr>" if props else ""}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
        for m in INLINE.finditer(text):
            out.append(run(text[pos:m.start()], bold))
            if m.group(1) is not None: out.append(run(m.group(1), True))
            elif m.group(2) is not None: out.append(run(m.group(2), bold, True))
            else:
                self.links.append(m.group(4)); rid = f"rIdL{len(self.links)}"
                out.append(f'<w:hyperlink r:id="{rid}"><w:r><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr>'
                           f'<w:t xml:space="preserve">{escape(m.group(3))}</w:t></w:r></w:hyperlink>')
            pos = m.end()
        out.append(run(text[pos:], bold))
        return "".join(out)

    def para(self, text, style=None, extra=""):
        ppr = (f'<w:pStyle w:val="{style}"/>' if style else "") + extra
        self.body.append(f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{self.runs(text)}</w:p>')

    def items(self, items, numbered):
        num = 1
        if numbered: self.lists += 1; num = 1 + self.lists
        for indent, t in items:
            self.para(t, "ListParagraph", f'<w:numPr><w:ilvl w:val="{min(indent // 2, 1)}"/><w:numId w:val="{num}"/></w:numPr>')

    def table(self, rows):
        cols = max(len(r) for r in rows)
        rows = [r + [""] * (cols - len(r)) for r in rows]
        tw = lambda n: n * 135 + 240   # twips for n characters of 10 pt Arial, capitals included, plus cell margins
        mins = [tw(max(max((len(w) for w in r[j].split()), default=1) for r in rows)) for j in range(cols)]   # never break a word
        extra = [max(tw(min(max(len(r[j]) for r in rows), 40)) - m, 0) for j, m in enumerate(mins)]
        spare = self.width - sum(mins)
        widths = ([int(self.width * m / sum(mins)) for m in mins] if spare <= 0 else
                  [m + int(spare * (e / sum(extra) if sum(extra) else m / sum(mins))) for m, e in zip(mins, extra)])
        border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        x = [f'<w:tbl><w:tblPr><w:tblW w:w="{self.width}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders><w:tblLayout w:type="fixed"/>'
             '<w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/>'
             '<w:right w:w="80" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0420" w:firstRow="1" w:lastRow="0" w:firstColumn="0" '
             'w:lastColumn="0" w:noHBand="1" w:noVBand="1"/></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"]
        for i, r in enumerate(rows):
            x.append("<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if i == 0 else "") + "</w:trPr>")
            for j, c in enumerate(r):
                fill, colour = ("F2F2F2", None) if i == 0 else RAG.get(c.strip().lower(), (None, None))
                shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
                x.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[j]}" w:type="dxa"/>{shade}</w:tcPr><w:p><w:pPr><w:pStyle w:val="TableText"/>'
                         f'</w:pPr>{self.runs(c, bold=(i == 0), colour=colour)}</w:p></w:tc>')
            x.append("</w:tr>")
        self.body.append("".join(x) + "</w:tbl>")
        self.body.append('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')

    def picture(self, path, alt):
        data = path.read_bytes()
        if data[:8] == b"\x89PNG\r\n\x1a\n": w, h = struct.unpack(">II", data[16:24]); ext = "png"
        elif data[:2] == b"\xff\xd8":
            i, w, h, ext = 2, 0, 0, "jpeg"
            while i < len(data) - 9:
                seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
                if data[i + 1] in (0xC0, 0xC1, 0xC2): h, w = struct.unpack(">HH", data[i + 5:i + 9]); break
                i += 2 + seg_len
        else: raise ValueError(f"{path} is neither PNG nor JPEG")
        self.images.append((data, ext)); n = len(self.images); self.figures += 1
        cx = min(w * 9525, self.width * 635); cy = int(cx * h / w) if w else 0
        if cy > 8 * 914400: cx, cy = int(cx * 8 * 914400 / cy), 8 * 914400
        self.body.append(
            f'<w:p><w:pPr><w:pStyle w:val="Figure"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="Picture {n}" descr="{escape(alt, {chr(34): "&quot;"})}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic>'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr>'
            f'<pic:cNvPr id="{n}" name="image{n}.{ext}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rIdI{n}"/>'
            f'<a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
            '</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline>'
            '</w:drawing></w:r></w:p>')
        self.para(f"Figure {self.figures}: {alt}", "Caption")


def read_body(doc, body, base):
    lines, i = body.split("\n"), 0
    while i < len(lines):
        l = TAG.sub("", lines[i]).rstrip()
        if not l.strip(): i += 1; continue
        if l.startswith("### "): doc.para(l[4:].strip(), "Heading2"); i += 1
        elif l.startswith("## ") or l.startswith("# "): doc.para(l.lstrip("#").strip(), "Heading1"); i += 1
        elif l.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                r = TAG.sub("", lines[i]).strip()
                if not re.fullmatch(r"\|?[\s:|-]+\|?", r): rows.append([c.strip() for c in r.strip("|").split("|")])
                i += 1
            if rows: doc.table(rows)
        elif re.match(r"\s*([-*]|\d+\.)\s+", l):
            numbered, items = bool(re.match(r"\s*\d+\.", l)), []
            while i < len(lines) and re.match(r"\s*([-*]|\d+\.)\s+", lines[i]):
                t = TAG.sub("", lines[i]).rstrip()
                items.append((len(t) - len(t.lstrip()), re.sub(r"^\s*([-*]|\d+\.)\s+", "", t))); i += 1
            doc.items(items, numbered)
        elif (m := re.fullmatch(r"\s*!\[([^\]]*)\]\(([^)\s]+)\)\s*", l)):
            doc.picture((base / m.group(2)).resolve(), m.group(1).strip()); i += 1
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,6} |\s*\||\s*([-*]|\d+\.)\s+|\s*!\[)", lines[i]):
                para.append(TAG.sub("", lines[i]).strip()); i += 1
            doc.para(" ".join(para))


def styles_xml(template):
    if not template:
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:styles ' + W + '><w:docDefaults><w:rPrDefault><w:rPr>'
                '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/><w:color w:val="1F1F1F"/><w:sz w:val="22"/>'
                '<w:szCs w:val="22"/><w:lang w:val="en-GB"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" '
                'w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>' + OWN_STYLES + EXTRA_STYLES + "</w:styles>"), {}, None
    with zipfile.ZipFile(template) as z:
        xml = z.read("word/styles.xml").decode("utf-8")
        theme = z.read("word/theme/theme1.xml") if "word/theme/theme1.xml" in z.namelist() else None
    ids = {}
    for ours, name in STYLES.items():
        m = re.search(r'<w:style\b[^>]*w:styleId="([^"]+)"[^>]*>\s*<w:name w:val="' + re.escape(name) + '"', xml, re.I)
        ids[ours] = m.group(1) if m else None
    missing = "".join(s for s in re.findall(r"<w:style\b.*?</w:style>", OWN_STYLES, re.S)
                      if ids.get(re.search(r'w:styleId="([^"]+)"', s).group(1)) is None and 'w:default="1"' not in s)
    xml = xml.replace("</w:styles>", missing + EXTRA_STYLES + "</w:styles>")
    return xml, {k: v for k, v in ids.items() if v and v != k}, theme


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="draft", required=True); ap.add_argument("--out", required=True); ap.add_argument("--template")
    a = ap.parse_args()
    src = pathlib.Path(a.draft)
    try:
        fm, body = front_matter(src.read_text(encoding="utf-8"))
    except OSError as e:
        print(f"could not run: {e}"); sys.exit(2)
    left = LEFT.search(TAG.sub("", body)) or next((LEFT.search(v) for v in fm.values() if LEFT.search(v)), None)
    if left: print(f"STOP leftover: '{left.group(0)}' is still in the draft; nothing written"); sys.exit(1)
    if not fm.get("title"): print("could not run: the front matter has no title"); sys.exit(2)
    letter = fm.get("page", "a4").lower() == "letter"
    pw, ph = (12240, 15840) if letter else (11906, 16838)
    doc = Doc(pw - 2 * 1134)
    try:
        styles, rename, theme = styles_xml(a.template)
        doc.para(fm["title"], "Title")
        if fm.get("subtitle"): doc.para(fm["subtitle"], "Subtitle", '<w:spacing w:after="0"/>')
        date = fm.get("date", "")
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", date)
        months = "January February March April May June July August September October November December".split()
        when = f"{int(m.group(3))} {months[int(m.group(2)) - 1]} {m.group(1)}" if m else date
        meta = " · ".join(x for x in (when, fm.get("author", ""), f"Version {fm['version']}" if fm.get("version") else "") if x)
        if meta: doc.para(meta, "Subtitle")
        read_body(doc, body, src.parent)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        print(f"could not run: {e}"); sys.exit(2)
    xml = "".join(doc.body)
    for ours, theirs in rename.items(): xml = xml.replace(f'w:val="{ours}"', f'w:val="{theirs}"')
    mark = escape(fm.get("marking", ""))
    centre = lambda t: f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>{t}</w:t></w:r></w:p>' if t else ""
    small = '<w:rPr><w:color w:val="595959"/><w:sz w:val="16"/></w:rPr>'
    field = lambda f: (f'<w:r>{small}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{small}<w:instrText xml:space="preserve"> {f} </w:instrText></w:r>'
                       f'<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r>{small}<w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')
    footer = (f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{doc.width}"/></w:tabs></w:pPr><w:r>{small}<w:t xml:space="preserve">'
              f'{escape(fm["title"])}</w:t></w:r><w:r>{small}<w:tab/><w:t xml:space="preserve">Page </w:t></w:r>{field("PAGE")}'
              f'<w:r>{small}<w:t xml:space="preserve"> of </w:t></w:r>{field("NUMPAGES")}</w:p>') + centre(mark)
    sect = (f'<w:sectPr><w:headerReference w:type="default" r:id="rIdH"/><w:footerReference w:type="default" r:id="rIdF"/>'
            f'<w:pgSz w:w="{pw}" w:h="{ph}"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" '
            'w:footer="567" w:gutter="0"/></w:sectPr>')
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    rels = [("rIdS", "styles", "styles.xml"), ("rIdN", "numbering", "numbering.xml"), ("rIdT", "settings", "settings.xml"),
            ("rIdH", "header", "header1.xml"), ("rIdF", "footer", "footer1.xml")]
    rels += [(f"rIdI{n}", "image", f"media/image{n}.{ext}") for n, (_, ext) in enumerate(doc.images, 1)]
    if theme: rels.append(("rIdTh", "theme", "theme/theme1.xml"))
    link_rels = "".join(f'<Relationship Id="rIdL{n}" Type="{REL}hyperlink" Target="{escape(u)}" TargetMode="External"/>' for n, u in enumerate(doc.links, 1))
    bullet = ('<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>' + "".join(
        f'<w:lvl w:ilvl="{k}"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="{"•" if k == 0 else "–"}"/><w:lvlJc w:val="left"/>'
        f'<w:pPr><w:ind w:left="{360 + 360 * k}" w:hanging="360"/></w:pPr></w:lvl>' for k in range(2)) + "</w:abstractNum>")
    decimal = ('<w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="hybridMultilevel"/>' + "".join(
        f'<w:lvl w:ilvl="{k}"><w:start w:val="1"/><w:numFmt w:val="{"decimal" if k == 0 else "lowerLetter"}"/><w:lvlText w:val="%{k + 1}."/>'
        f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{360 + 360 * k}" w:hanging="360"/></w:pPr></w:lvl>' for k in range(2)) + "</w:abstractNum>")
    nums = '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>' + "".join(
        f'<w:num w:numId="{1 + k}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
        for k in range(1, doc.lists + 1))
    ct = ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
          'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>' + "".join(
              f'<Override PartName="/word/{p}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{t}+xml"/>'
              for p, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("settings", "settings"),
                           ("header1", "header"), ("footer1", "footer")))
          + ('<Override PartName="/word/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' if theme else "")
          + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
    created = f"{date}T00:00:00Z" if m else "2000-01-01T00:00:00Z"
    parts = [
        ("[Content_Types].xml", head + ct),
        ("_rels/.rels", head + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" '
         f'Type="{REL}officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/'
         '2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'),
        ("docProps/core.xml", head + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
         'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
         f'<dc:title>{escape(fm["title"])}</dc:title><dc:creator>{escape(fm.get("author", ""))}</dc:creator>'
         f'<dcterms:created xsi:type="dcterms:W3CDTF">{created}</dcterms:created></cp:coreProperties>'),
        ("word/document.xml", head + f"<w:document {NS_DOC}><w:body>{xml}{sect}</w:body></w:document>"),
        ("word/styles.xml", styles if styles.startswith("<?xml") else head + styles),
        ("word/numbering.xml", head + f"<w:numbering {W}>{bullet}{decimal}{nums}</w:numbering>"),
        ("word/settings.xml", head + f'<w:settings {W}><w:defaultTabStop w:val="720"/><w:compat><w:compatSetting w:name="compatibilityMode" '
         'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>'),
        ("word/header1.xml", head + f"<w:hdr {W}>{centre(mark) or '<w:p/>'}</w:hdr>"),
        ("word/footer1.xml", head + f"<w:ftr {W}>{footer}</w:ftr>"),
        ("word/_rels/document.xml.rels", head + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         + "".join(f'<Relationship Id="{i}" Type="{REL}{t}" Target="{p}"/>' for i, t, p in rels) + link_rels + "</Relationships>")]
    parts += [(f"word/media/image{n}.{ext}", data) for n, (data, ext) in enumerate(doc.images, 1)]
    if theme: parts.append(("word/theme/theme1.xml", theme))
    stamp = (int(date[:4]), int(date[5:7]), int(date[8:10]), 0, 0, 0) if m else (2000, 1, 1, 0, 0, 0)
    out = pathlib.Path(a.out)
    try:
        for name, data in parts:
            if name.endswith((".xml", ".rels")): ElementTree.fromstring(data.encode("utf-8") if isinstance(data, str) else data)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in parts:
                z.writestr(zipfile.ZipInfo(name, stamp), data, zipfile.ZIP_DEFLATED)
    except (ElementTree.ParseError, OSError) as e:
        print(f"could not run: {e}"); sys.exit(2)
    tables = xml.count("<w:tbl>")
    print(f"wrote {out}: {xml.count('<w:p>') + xml.count('<w:p ')} paragraphs, {tables} tables, {len(doc.images)} pictures")


if __name__ == "__main__":
    main()
