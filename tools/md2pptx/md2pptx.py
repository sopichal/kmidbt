#!/usr/bin/env python3
"""
md2pptx - convert a Markdown slide deck into a KMI-styled PowerPoint (4:3).

Pipeline:
  1. Build a pandoc reference template from kmi-base.pptx (the KMI theme):
     rename/clone its layouts to the names pandoc requires and bake the
     per-deck header (top-left grey text) and footer into the layouts.
  2. Run pandoc with --reference-doc.
  3. Post-process the result (code font, shrink overflowing text).

Header/footer come from the YAML front matter keys `header` and `footer`
or from --header / --footer (CLI wins).

Usage:
  .venv/bin/python tools/md2pptx/md2pptx.py SLIDES.md [-o out.pptx]
                   [--header TEXT] [--footer TEXT] [--keep-reference]
"""
import argparse
import copy
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

from lxml import etree
from pptx import Presentation
from pptx.opc.constants import CONTENT_TYPE as CT
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.parts.slide import SlideLayoutPart
from pptx.util import Pt

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "kmi-base.pptx")

# Names of layouts in kmi-base.pptx
SRC_TITLE = "TITLE"
SRC_CONTENT = "Title & Bullets Alt"
SRC_BLANK = "Blank Alt"

GREY = "838787"
CODE_FONT = "Consolas"
CODE_SIZE_PT = 20
BODY_FONT = "Avenir Book"            # as in the reference deck
BODY_SIZES_PT = [28, 24, 22, 20, 20]  # list levels 1..5
BODY_SIZE_PT = BODY_SIZES_PT[0]      # nominal body size used for the overflow estimate
SECTION_TITLE_PT = 44
LIST_INDENT = 457200    # hanging indent of bullets and numbers (0.5")
BULLET_SIZE_PCT = 120000  # "•" relative to text size
LIST_END_SPACING_PCT = 150000  # space before text that follows a list (1.5 lines)
PANDOC_FROM = "markdown+lists_without_preceding_blankline+hard_line_breaks"
MIN_SCALE = 0.55       # never shrink text below this fraction
FIT_MARGIN = 0.92      # keep some slack: renderers differ in line height

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS = {"a": A, "p": P}


# --------------------------------------------------------------------------
# front matter
# --------------------------------------------------------------------------
def read_front_matter(md_path):
    with open(md_path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r"^(\w[\w-]*)\s*:\s*(.*)$", line)
            if kv:
                meta[kv.group(1)] = kv.group(2).strip().strip("'\"")
    return meta


# --------------------------------------------------------------------------
# reference template
# --------------------------------------------------------------------------
def layout_by_name(prs, name):
    for layout in prs.slide_layouts:
        if layout.name == name:
            return layout
    raise SystemExit(f"layout '{name}' not found in {BASE}")


def clone_layout(prs, src, new_name):
    master_part = prs.slide_master.part
    pkg = master_part.package
    for rel in src.part.rels.values():
        if rel.reltype != RT.SLIDE_MASTER:
            raise SystemExit(f"layout '{src.name}' has extra relationships; clone not supported")
    partname = pkg.next_partname("/ppt/slideLayouts/slideLayout%d.xml")
    blob = etree.tostring(src._element)
    part = SlideLayoutPart.load(partname, CT.PML_SLIDE_LAYOUT, pkg, blob)
    part.relate_to(master_part, RT.SLIDE_MASTER)
    rId = master_part.relate_to(part, RT.SLIDE_LAYOUT)

    # ids of sldMasterId / sldLayoutId share one number space
    used = [int(e.get("id")) for e in prs.part._element.iter(qn("p:sldMasterId"))]
    id_lst = prs.slide_master._element.get_or_add_sldLayoutIdLst()
    used += [int(e.get("id")) for e in id_lst.iter(qn("p:sldLayoutId"))]
    new_id = etree.SubElement(id_lst, qn("p:sldLayoutId"))
    new_id.set("id", str(max(used) + 1))
    new_id.set(qn("r:id"), rId)

    el = part._element
    el.find("p:cSld", NS).set("name", new_name)
    el.set("matchingName", new_name)
    return el


def find_ph(layout_el, ph_type=None, idx=None):
    for sp in layout_el.iter(qn("p:sp")):
        ph = sp.find("p:nvSpPr/p:nvPr/p:ph", NS)
        if ph is None:
            continue
        if ph_type is not None and ph.get("type", "obj") != ph_type:
            continue
        if idx is not None and ph.get("idx", "0") != str(idx):
            continue
        return sp
    raise SystemExit(f"placeholder type={ph_type} idx={idx} not found")


def set_ph(sp, ph_type, idx, sz=None):
    ph = sp.find("p:nvSpPr/p:nvPr/p:ph", NS)
    for k in ("type", "idx", "sz", "hasCustomPrompt"):
        ph.attrib.pop(k, None)
    if ph_type and ph_type != "obj":
        ph.set("type", ph_type)
    if idx:
        ph.set("idx", str(idx))
    if sz:
        ph.set("sz", sz)


def set_geom(sp, x, y, cx, cy):
    xfrm = sp.find("p:spPr/a:xfrm", NS)
    xfrm.find("a:off", NS).attrib.update({"x": str(x), "y": str(y)})
    xfrm.find("a:ext", NS).attrib.update({"cx": str(cx), "cy": str(cy)})


def geom(sp):
    xfrm = sp.find("p:spPr/a:xfrm", NS)
    off, ext = xfrm.find("a:off", NS), xfrm.find("a:ext", NS)
    return int(off.get("x")), int(off.get("y")), int(ext.get("cx")), int(ext.get("cy"))


def to_static_text(sp, text, color=GREY, size_pt=24, keep_style=False):
    """Turn a placeholder into a plain text box that shows `text` on every slide.

    keep_style=True keeps the shape's own lstStyle (colour/size/font) instead of
    forcing grey Arial.
    """
    nvpr = sp.find("p:nvSpPr/p:nvPr", NS)
    nvpr.remove(nvpr.find("p:ph", NS))
    locks = sp.find("p:nvSpPr/p:cNvSpPr/a:spLocks", NS)
    if locks is not None:
        locks.getparent().remove(locks)
    tx = sp.find("p:txBody", NS)
    for p_el in tx.findall("a:p", NS):
        tx.remove(p_el)
    p_el = etree.SubElement(tx, qn("a:p"))
    ppr = etree.SubElement(p_el, qn("a:pPr"), marL="0", indent="0")
    etree.SubElement(ppr, qn("a:buNone"))
    r = etree.SubElement(p_el, qn("a:r"))
    rpr = etree.SubElement(r, qn("a:rPr"), lang="en-US", dirty="0")
    if not keep_style:
        rpr.set("sz", str(size_pt * 100))
        fill = etree.SubElement(rpr, qn("a:solidFill"))
        etree.SubElement(fill, qn("a:srgbClr"), val=color)
        for tag in ("a:latin", "a:cs"):
            etree.SubElement(rpr, qn(tag), typeface="Arial")
    etree.SubElement(r, qn("a:t")).text = text


# order of children inside a:lvlNpPr (DrawingML schema)
PPR_ORDER = ["lnSpc", "spcBef", "spcAft", "buClrTx", "buClr", "buSzTx", "buSzPct", "buSzPts",
             "buFontTx", "buFont", "buNone", "buAutoNum", "buChar", "buBlip", "tabLst", "defRPr", "extLst"]


def _set_child(ppr, tag, el):
    old = ppr.find(f"a:{tag}", NS)
    if old is not None:
        ppr.remove(old)
    pos = PPR_ORDER.index(tag)
    for i, child in enumerate(ppr):
        name = etree.QName(child).localname
        if name in PPR_ORDER and PPR_ORDER.index(name) > pos:
            ppr.insert(i, el)
            return
    ppr.append(el)


def bullet_colour():
    clr = etree.Element(qn("a:buClr"))
    etree.SubElement(clr, qn("a:schemeClr"), val="bg1")   # same scheme colour as body text
    return clr


def style_content(sp):
    """Body text like the reference deck: Avenir Book 28pt dark text.

    Bullets (and pandoc's auto-numbers) take colour, size and font from the text
    and share one hanging indent, so bullet and numbered lists line up."""
    lst = sp.find("p:txBody/a:lstStyle", NS)
    chars = ["•", "–", "•", "–", "•"]
    for lvl in range(1, 6):
        ppr = lst.find(f"a:lvl{lvl}pPr", NS)
        if ppr is None:
            continue
        ppr.set("marL", str(LIST_INDENT * lvl))
        ppr.set("indent", str(-LIST_INDENT))
        ln = etree.Element(qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct"), val="90000")
        _set_child(ppr, "lnSpc", ln)
        bef = etree.Element(qn("a:spcBef"))
        etree.SubElement(bef, qn("a:spcPts"), val="1400")
        _set_child(ppr, "spcBef", bef)
        bu_none = ppr.find("a:buNone", NS)
        if bu_none is not None:
            ppr.remove(bu_none)
        for tag in ("buClr", "buClrTx", "buSzTx", "buSzPct", "buSzPts", "buFont", "buFontTx"):
            old = ppr.find(f"a:{tag}", NS)
            if old is not None:
                ppr.remove(old)
        # explicit colour (= text colour) - LibreOffice ignores buClrTx
        _set_child(ppr, "buClr", bullet_colour())
        _set_child(ppr, "buSzPct", etree.Element(qn("a:buSzPct"), val=str(BULLET_SIZE_PCT)))
        _set_child(ppr, "buFont", etree.Element(qn("a:buFont"), typeface="Arial"))
        _set_child(ppr, "buChar", etree.Element(qn("a:buChar"), char=chars[lvl - 1]))
        rpr = etree.Element(qn("a:defRPr"), sz=str(BODY_SIZES_PT[lvl - 1] * 100))
        fill = etree.SubElement(rpr, qn("a:solidFill"))
        etree.SubElement(fill, qn("a:schemeClr"), val="bg1")
        etree.SubElement(rpr, qn("a:latin"), typeface=BODY_FONT)
        _set_child(ppr, "defRPr", rpr)


def fix_slide_number(layout_el, footer):
    """Slide number in the bottom-right corner, on the footer's line.

    The theme's number box is 0.44" wide (2-digit numbers wrap) and sits top
    right; move it to the footer row (same y/height/text insets as the footer
    text of this layout), widen it, right-align it and give it the footer look
    (grey 24pt Arial)."""
    footer_sp = None
    for sp in layout_el.iter(qn("p:sp")):
        if sp.find("p:nvSpPr/p:nvPr/p:ph", NS) is None and \
                "".join(t.text or "" for t in sp.iter(qn("a:t"))) == footer:
            footer_sp = sp
    for sp in layout_el.iter(qn("p:sp")):
        ph = sp.find("p:nvSpPr/p:nvPr/p:ph", NS)
        if ph is None or ph.get("type") != "sldNum":
            continue
        width = 1219200                                  # 1.33"
        right = 406400 + 12192000                        # right edge of the content area
        if footer_sp is not None:
            _, y, _, h = geom(footer_sp)
            body_pr = copy.deepcopy(footer_sp.find("p:txBody/a:bodyPr", NS))
            old = sp.find("p:txBody/a:bodyPr", NS)
            old.getparent().replace(old, body_pr)
        else:
            y, h = 9067800, 457200
            body_pr = sp.find("p:txBody/a:bodyPr", NS)
        set_geom(sp, right - width, y, width, h)
        # spell out what the footer text box gets by default, so the master's
        # slide-number placeholder settings (insets/anchor) don't shift it
        body_pr.attrib.update({"wrap": "none", "anchor": "t", "lIns": "91440",
                               "tIns": "45720", "rIns": "91440", "bIns": "45720"})
        lvl1 = sp.find("p:txBody/a:lstStyle/a:lvl1pPr", NS)
        if lvl1 is not None:
            lvl1.set("algn", "r")
            rpr = lvl1.find("a:defRPr", NS)
            if rpr is not None:
                rpr.set("sz", "2400")


def build_reference(out_path, header, footer):
    prs = Presentation(BASE)
    src_title = layout_by_name(prs, SRC_TITLE)
    src_content = layout_by_name(prs, SRC_CONTENT)
    src_blank = layout_by_name(prs, SRC_BLANK)
    originals = list(prs.slide_layouts)

    # Title Slide ---------------------------------------------------------
    el = clone_layout(prs, src_title, "Title Slide")
    set_ph(find_ph(el, "title"), "ctrTitle", None)
    set_ph(find_ph(el, "body", 1), "subTitle", 1)
    to_static_text(find_ph(el, "body", 13), footer)

    # Section Header: same look as title slide, deck name in orange slot ---
    el = clone_layout(prs, src_title, "Section Header")
    to_static_text(find_ph(el, "body", 1), header, keep_style=True)
    title = find_ph(el, "title")
    # section titles are long: smaller and anchored under the rule
    title.find("p:txBody/a:bodyPr", NS).set("anchor", "t")
    defrpr = title.find("p:txBody/a:lstStyle/a:lvl1pPr/a:defRPr", NS)
    if defrpr is not None:
        defrpr.set("sz", str(SECTION_TITLE_PT * 100))
    to_static_text(find_ph(el, "body", 13), footer)

    # Title and Content ---------------------------------------------------
    def content_layout(name):
        el = clone_layout(prs, src_content, name)
        to_static_text(find_ph(el, "body", 1), header)
        to_static_text(find_ph(el, "body", 13), footer)
        body = find_ph(el, "body", 2)
        style_content(body)
        return el, body

    el, body = content_layout("Title and Content")
    set_ph(body, "obj", 1)
    x, y, cx, cy = geom(body)
    gap = 254000

    # Two Content ---------------------------------------------------------
    el, body = content_layout("Two Content")
    half = (cx - gap) // 2
    set_ph(body, "obj", 1, "half")
    set_geom(body, x, y, half, cy)
    right = copy.deepcopy(body)
    body.addnext(right)
    right.find("p:nvSpPr/p:cNvPr", NS).set("id", "200")
    set_ph(right, "obj", 2, "half")
    set_geom(right, x + half + gap, y, half, cy)

    # Comparison: heading + content per column ---------------------------
    el, body = content_layout("Comparison")
    head_h = 600000
    shapes = []
    for i, col_x in enumerate((x, x + half + gap)):
        head = copy.deepcopy(body)
        cont = copy.deepcopy(body)
        set_ph(head, "body", 1 + 2 * i, "quarter" if i else None)
        set_geom(head, col_x, y, half, head_h)
        set_ph(cont, "obj", 2 + 2 * i, "half" if i == 0 else "quarter")
        set_geom(cont, col_x, y + head_h, half, cy - head_h)
        head.find("p:nvSpPr/p:cNvPr", NS).set("id", str(210 + 2 * i))
        cont.find("p:nvSpPr/p:cNvPr", NS).set("id", str(211 + 2 * i))
        shapes += [head, cont]
    for s in reversed(shapes):
        body.addnext(s)
    body.getparent().remove(body)

    # Content with Caption: text on top, non-text (table/image) below -----
    el, body = content_layout("Content with Caption")
    cap_h = cy // 3
    caption = copy.deepcopy(body)
    caption.find("p:nvSpPr/p:cNvPr", NS).set("id", "220")
    set_ph(caption, "body", 2, "half")
    set_geom(caption, x, y, cx, cap_h)
    body.addprevious(caption)
    set_ph(body, "obj", 1)
    set_geom(body, x, y + cap_h, cx, cy - cap_h)

    # Blank -----------------------------------------------------------------
    el = clone_layout(prs, src_blank, "Blank")
    to_static_text(find_ph(el, "body", 13), footer)

    for layout in originals:
        prs.slide_layouts.remove(layout)
    for layout in prs.slide_layouts:
        fix_slide_number(layout._element, footer)
    prs.save(out_path)


# --------------------------------------------------------------------------
# post-processing
# --------------------------------------------------------------------------
MONO_FONTS = {"Courier", "Courier New", "Menlo", "Monaco", "monospace"}


def is_code_para(p_el):
    runs = p_el.findall("a:r", NS)
    if not runs:
        return False
    for r in runs:
        latin = r.find("a:rPr/a:latin", NS)
        if latin is None or latin.get("typeface") not in MONO_FONTS | {CODE_FONT}:
            return False
    return True


EMU_PER_PT = 12700


def para_size(p_el, code):
    """Effective font size (pt) of a paragraph before scaling."""
    for r in p_el.findall("a:r", NS):
        rpr = r.find("a:rPr", NS)
        if rpr is not None and rpr.get("sz"):
            return int(rpr.get("sz")) / 100
    if code:
        return CODE_SIZE_PT
    ppr = p_el.find("a:pPr", NS)
    lvl = int(ppr.get("lvl", "0")) if ppr is not None else 0
    return BODY_SIZES_PT[min(lvl, len(BODY_SIZES_PT) - 1)]


def text_lines(p_el):
    """Split a paragraph's text at <a:br/> into visual source lines."""
    lines, cur = [], ""
    for child in p_el:
        if child.tag == qn("a:br"):
            lines.append(cur)
            cur = ""
        elif child.tag == qn("a:r"):
            cur += "".join(t.text or "" for t in child.iter(qn("a:t")))
    lines.append(cur)
    # plain (unhighlighted) code keeps newlines inside a single run
    return [part for line in lines for part in line.split("\n")]


def text_height(tx, box_w, scale):
    """Rough rendered height (EMU) of all paragraphs at the given font scale."""
    total = 0.0
    for p_el in tx.findall("a:p", NS):
        code = is_code_para(p_el)
        size = para_size(p_el, code) * scale
        char_w = size * (0.55 if code else 0.50) * EMU_PER_PT
        per_line = max(1, int(box_w / char_w))
        n = sum(max(1, -(-len(line) // per_line)) for line in text_lines(p_el))
        line_h = size * (1.4 if code else 1.15) * EMU_PER_PT
        before = (6 if code else 14) * scale * EMU_PER_PT
        pct = p_el.find("a:pPr/a:spcBef/a:spcPct", NS)
        if pct is not None:
            before = size * 1.2 * int(pct.get("val")) / 100000 * EMU_PER_PT
        total += n * line_h + before
    return total


def fit_scale(tx, box_w, box_h):
    scale = 1.0
    while scale > MIN_SCALE and text_height(tx, box_w, scale) > box_h * FIT_MARGIN:
        scale -= 0.05
    return max(MIN_SCALE, scale)


def apply_scale(tx, scale):
    for p_el in tx.findall("a:p", NS):
        size = para_size(p_el, is_code_para(p_el))
        sz = str(int(round(size * scale)) * 100)
        for rpr in list(p_el.iter(qn("a:rPr"))) + list(p_el.iter(qn("a:endParaRPr"))):
            rpr.set("sz", sz)
        ppr = p_el.find("a:pPr", NS)
        if ppr is not None and not is_code_para(p_el):
            bef = ppr.find("a:spcBef", NS)
            if bef is not None and bef.find("a:spcPct", NS) is not None:
                continue            # relative spacing scales with the font already
            if bef is None:
                bef = etree.Element(qn("a:spcBef"))
                _set_child(ppr, "spcBef", bef)
            for c in list(bef):
                bef.remove(c)
            etree.SubElement(bef, qn("a:spcPts"), val=str(int(1400 * scale)))


# --------------------------------------------------------------------------
# tables and column re-flow
# --------------------------------------------------------------------------
TABLE_SIZE_PT = 16

# Table style "Light Style 1 - Accent 1". PowerPoint knows its built-in styles by
# this id; the definition is embedded in ppt/tableStyles.xml as well so other
# renderers (LibreOffice, Keynote) draw it the same way. It is PowerPoint's
# "Light Style 1" with the line/band colour tx1 replaced by accent1 (text stays tx1).
TABLE_STYLE_ID = "{3B4B98B0-60AC-42C2-AFA5-B58CD77FA1E5}"
_ACC = '<a:solidFill><a:schemeClr val="accent1"/></a:solidFill>'
_LINE = f'<a:ln w="12700" cmpd="sng">{_ACC}</a:ln>'
_NOLINE = '<a:ln><a:noFill/></a:ln>'
_BAND = '<a:fill><a:solidFill><a:schemeClr val="accent1"><a:alpha val="20000"/></a:schemeClr></a:solidFill></a:fill>'
TABLE_STYLE_XML = (
    f'<a:tblStyle xmlns:a="{A}" styleId="{TABLE_STYLE_ID}" styleName="Light Style 1 - Accent 1">'
    '<a:wholeTbl><a:tcTxStyle><a:fontRef idx="minor"><a:prstClr val="black"/></a:fontRef>'
    '<a:schemeClr val="tx1"/></a:tcTxStyle><a:tcStyle><a:tcBdr>'
    f'<a:left>{_NOLINE}</a:left><a:right>{_NOLINE}</a:right>'
    f'<a:top>{_LINE}</a:top><a:bottom>{_LINE}</a:bottom>'
    f'<a:insideH>{_NOLINE}</a:insideH><a:insideV>{_NOLINE}</a:insideV>'
    '</a:tcBdr><a:fill><a:noFill/></a:fill></a:tcStyle></a:wholeTbl>'
    f'<a:band1H><a:tcStyle><a:tcBdr/>{_BAND}</a:tcStyle></a:band1H>'
    '<a:band2H><a:tcStyle><a:tcBdr/></a:tcStyle></a:band2H>'
    f'<a:band1V><a:tcStyle><a:tcBdr/>{_BAND}</a:tcStyle></a:band1V>'
    '<a:lastCol><a:tcTxStyle b="on"/><a:tcStyle><a:tcBdr/></a:tcStyle></a:lastCol>'
    '<a:firstCol><a:tcTxStyle b="on"/><a:tcStyle><a:tcBdr/></a:tcStyle></a:firstCol>'
    f'<a:lastRow><a:tcTxStyle b="on"/><a:tcStyle><a:tcBdr><a:top>{_LINE}</a:top></a:tcBdr>'
    '<a:fill><a:noFill/></a:fill></a:tcStyle></a:lastRow>'
    f'<a:firstRow><a:tcTxStyle b="on"/><a:tcStyle><a:tcBdr><a:bottom>{_LINE}</a:bottom></a:tcBdr>'
    '<a:fill><a:noFill/></a:fill></a:tcStyle></a:firstRow>'
    '</a:tblStyle>')


def embed_table_style(prs):
    """Add the table style definition to ppt/tableStyles.xml (if not there yet)."""
    for part in prs.part.package.iter_parts():
        if str(part.partname) != "/ppt/tableStyles.xml":
            continue
        root = etree.fromstring(part.blob)
        if root.find(f'a:tblStyle[@styleId="{TABLE_STYLE_ID}"]', NS) is None:
            root.append(etree.fromstring(TABLE_STYLE_XML))
        root.set("def", TABLE_STYLE_ID)        # default for tables added later in PowerPoint
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
CELL_MARGIN = 91440          # default top+bottom cell inset (EMU)
INSET = 2 * 50800            # text box top+bottom inset used by the theme
GAP = 120000                 # vertical gap between stacked shapes


def style_table(gf):
    """Readable table text (Avenir 16pt, code runs keep Consolas) + explicit row heights."""
    table = gf.table
    tbl_pr = table._tbl.tblPr
    style_id = tbl_pr.find("a:tableStyleId", NS)
    if style_id is None:
        style_id = etree.SubElement(tbl_pr, qn("a:tableStyleId"))
    style_id.text = TABLE_STYLE_ID
    tbl_pr.set("firstRow", "1")                # header row formatting
    tbl_pr.set("bandRow", "1")                 # banded rows
    col_w = [c.width for c in table.columns]
    total = 0
    for r_i, row in enumerate(table.rows):
        row_h = 0
        for c_i, cell in enumerate(row.cells):
            tx = cell.text_frame._txBody
            for r in tx.iter(qn("a:r")):
                rpr = r.find("a:rPr", NS)
                if rpr is None:
                    rpr = etree.Element(qn("a:rPr"))
                    r.insert(0, rpr)
                rpr.set("sz", str(TABLE_SIZE_PT * 100))
                if r_i == 0:
                    rpr.set("b", "1")
                latin = rpr.find("a:latin", NS)
                if latin is None:
                    etree.SubElement(rpr, qn("a:latin"), typeface=BODY_FONT)
                elif latin.get("typeface") in MONO_FONTS:
                    latin.set("typeface", CODE_FONT)
            text = cell.text_frame.text
            char_w = TABLE_SIZE_PT * (0.62 if r_i == 0 else 0.55) * EMU_PER_PT
            per_line = max(1, int((col_w[c_i] - 2 * 91440) / char_w))
            lines = sum(max(1, -(-len(t) // per_line)) for t in text.split("\n"))
            row_h = max(row_h, int(lines * TABLE_SIZE_PT * 1.25 * EMU_PER_PT + CELL_MARGIN))
        row.height = row_h
        total += row_h
    gf.height = total


def content_bottom(slide):
    """Lowest edge of the layout's content placeholders (footer sits below)."""
    bottom = 0
    for ph in slide.slide_layout.placeholders:
        if ph.placeholder_format.idx != 0:
            bottom = max(bottom, ph.top + ph.height)
    return bottom


def needed_height(shape):
    if shape.has_text_frame:
        return int(text_height(shape.text_frame._txBody, shape.width - INSET, 1.0) + INSET)
    return shape.height          # tables (already sized) and pictures


def set_geom_shape(shape, left, top, width, height):
    shape.left, shape.top, shape.width, shape.height = int(left), int(top), int(width), int(height)


def reflow_columns(slide):
    """Pandoc puts every table/picture of a column at the same spot and crams
    text into the column heading box. Stack the shapes of each column top-down,
    sized to their content, and shrink text if the column gets too tall."""
    shapes = [sh for sh in slide.shapes
              if not (sh.is_placeholder and sh.placeholder_format.idx == 0)
              and sh.width and sh.height]
    columns = {}
    for sh in shapes:
        columns.setdefault(round(sh.left / 100000), []).append(sh)
    bottom = content_bottom(slide)
    done = set()
    for group in columns.values():
        overlap = any(a.top < b.top + b.height and b.top < a.top + a.height
                      for i, a in enumerate(group) for b in group[i + 1:])
        cramped = any(sh.has_text_frame and needed_height(sh) > sh.height for sh in group)
        if not (overlap or (cramped and len(group) > 1) or
                (cramped and group[0].height < (bottom - group[0].top) / 2)):
            continue
        top = min(sh.top for sh in group)
        text_shapes = [sh for sh in group if sh.has_text_frame]
        for _ in range(10):
            total = sum(needed_height(sh) for sh in group) + GAP * (len(group) - 1)
            if total <= bottom - top or not text_shapes:
                break
            fixed = sum(sh.height for sh in group if not sh.has_text_frame)
            text_need = sum(needed_height(sh) for sh in text_shapes)
            avail = bottom - top - fixed - GAP * (len(group) - 1)
            scale = max(MIN_SCALE, min(0.95, avail / text_need))
            for sh in text_shapes:
                apply_scale(sh.text_frame._txBody, scale)
        y = top
        for sh in group:
            h = needed_height(sh)
            set_geom_shape(sh, sh.left, y, sh.width, h)
            y += h + GAP
            done.add(sh.shape_id)
    return done



def is_list_para(p_el):
    """pandoc marks every non-list paragraph with buNone; list items inherit bullets or use buAutoNum."""
    ppr = p_el.find("a:pPr", NS)
    return ppr is None or ppr.find("a:buNone", NS) is None


def space_after_lists(tx):
    """Text that follows a list gets 1.5 lines of space before it."""
    prev_list = False
    for p_el in tx.findall("a:p", NS):
        cur_list = is_list_para(p_el)
        if prev_list and not cur_list:
            ppr = p_el.find("a:pPr", NS)
            bef = etree.Element(qn("a:spcBef"))
            etree.SubElement(bef, qn("a:spcPct"), val=str(LIST_END_SPACING_PCT))
            _set_child(ppr, "spcBef", bef)
        prev_list = cur_list


def add_slide_number(slide, number):
    """pandoc never instantiates the layout's slide-number placeholder; add it
    with a live 'slidenum' field (position/style come from the layout)."""
    if any(ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER for ph in slide.placeholders):
        return
    layout_ph = next((ph for ph in slide.slide_layout.placeholders
                      if ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER), None)
    if layout_ph is None:
        return
    shape_id = max(sh.shape_id for sh in slide.shapes) + 1 if len(slide.shapes) else 2
    sp = parse_xml(
        f'<p:sp {nsdecls("p", "a")}>'
        f'<p:nvSpPr><p:cNvPr id="{shape_id}" name="Slide Number {shape_id}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        f'<p:nvPr><p:ph type="sldNum" idx="{layout_ph.placeholder_format.idx}"/></p:nvPr></p:nvSpPr>'
        f'<p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/><a:p>'
        f'<a:fld id="{{{str(uuid.uuid4()).upper()}}}" type="slidenum">'
        f'<a:rPr lang="en-US" sz="2400"><a:solidFill><a:srgbClr val="{GREY}"/></a:solidFill>'
        f'<a:latin typeface="Arial"/><a:cs typeface="Arial"/></a:rPr>'
        f'<a:t>{number}</a:t></a:fld></a:p></p:txBody></p:sp>')
    slide.shapes._spTree.append(sp)


def postprocess(path):
    prs = Presentation(path)
    embed_table_style(prs)
    for number, slide in enumerate(prs.slides, 1):
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            tx = shape.text_frame._txBody
            # numbered items: pandoc sets marL but no hanging indent -> number
            # glued to the text. Use the same geometry as bullets.
            for ppr in tx.iter(qn("a:pPr")):
                if ppr.find("a:buAutoNum", NS) is not None:
                    lvl = int(ppr.get("lvl", "0"))
                    ppr.set("marL", str(LIST_INDENT * (lvl + 1)))
                    ppr.set("indent", str(-LIST_INDENT))
                    # numbers: text colour, 100 % size, text font
                    for tag in ("buClr", "buClrTx", "buSzPct", "buSzPts", "buSzTx", "buFont", "buFontTx"):
                        old = ppr.find(f"a:{tag}", NS)
                        if old is not None:
                            ppr.remove(old)
                    _set_child(ppr, "buClr", bullet_colour())
                    _set_child(ppr, "buSzPct", etree.Element(qn("a:buSzPct"), val="100000"))
                    _set_child(ppr, "buFontTx", etree.Element(qn("a:buFontTx")))
            # code blocks: Consolas, fixed size, no bullets, no indent, tight spacing
            for p_el in tx.findall("a:p", NS):
                if not is_code_para(p_el):
                    continue
                ppr = p_el.find("a:pPr", NS)
                if ppr is None:
                    ppr = etree.Element(qn("a:pPr"))
                    p_el.insert(0, ppr)
                ppr.set("marL", "0")
                ppr.set("indent", "0")
                for child in list(ppr):
                    if child.tag in (qn("a:spcBef"), qn("a:spcAft"), qn("a:buNone"), qn("a:buChar"), qn("a:lnSpc")):
                        ppr.remove(child)
                ln = etree.SubElement(ppr, qn("a:lnSpc"))
                etree.SubElement(ln, qn("a:spcPct"), val="100000")
                bef = etree.SubElement(ppr, qn("a:spcBef"))
                etree.SubElement(bef, qn("a:spcPts"), val="600")
                aft = etree.SubElement(ppr, qn("a:spcAft"))
                etree.SubElement(aft, qn("a:spcPts"), val="0")
                etree.SubElement(ppr, qn("a:buNone"))
                for r in p_el.findall("a:r", NS):
                    rpr = r.find("a:rPr", NS)
                    rpr.set("sz", str(CODE_SIZE_PT * 100))
                    for tag in ("a:latin", "a:ea", "a:cs"):
                        f = rpr.find(tag, NS)
                        if f is not None:
                            f.set("typeface", CODE_FONT)
        for shape in slide.shapes:
            if shape.has_text_frame and shape.is_placeholder \
                    and shape.placeholder_format.idx != 0:
                space_after_lists(shape.text_frame._txBody)
            if shape.has_table:
                style_table(shape)
        reflowed = reflow_columns(slide)
        for shape in slide.shapes:
            # shrink overflowing content placeholders (title = idx 0 is left alone)
            if shape.shape_id in reflowed or not shape.has_text_frame:
                continue
            if shape.is_placeholder and shape.placeholder_format.idx != 0:
                w, h = shape.width, shape.height
                if not w or not h:
                    continue
                tx = shape.text_frame._txBody
                scale = fit_scale(tx, w, h)
                if scale < 1.0:
                    apply_scale(tx, scale)
        if number > 1:                      # no number on the title slide
            add_slide_number(slide, number)
    prs.save(path)


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("-o", "--output")
    ap.add_argument("--header")
    ap.add_argument("--footer")
    ap.add_argument("--slide-level", type=int, default=2,
                    help="heading level that starts a slide (default 2: # = section divider)")
    ap.add_argument("--keep-reference", action="store_true",
                    help="also save the generated reference template next to the output")
    args = ap.parse_args()

    if not shutil.which("pandoc"):
        sys.exit("pandoc not found (brew install pandoc)")
    meta = read_front_matter(args.markdown)
    header = args.header or meta.get("header") or meta.get("title", "")
    footer = args.footer or meta.get("footer") or "KMI"
    out = args.output or os.path.splitext(args.markdown)[0] + ".pptx"

    with tempfile.TemporaryDirectory() as tmp:
        ref = os.path.join(tmp, "reference.pptx")
        build_reference(ref, header, footer)
        if args.keep_reference:
            shutil.copy(ref, os.path.splitext(out)[0] + "-reference.pptx")
        md_dir = os.path.dirname(os.path.abspath(args.markdown))
        subprocess.run(["pandoc", os.path.abspath(args.markdown), "-f", PANDOC_FROM, "-t", "pptx",
                        "--reference-doc", ref, "--resource-path", md_dir,
                        "--slide-level", str(args.slide_level),
                        "-o", os.path.abspath(out)], check=True)
    postprocess(out)
    print(f"wrote {out}  (header='{header}', footer='{footer}')")


if __name__ == "__main__":
    main()
