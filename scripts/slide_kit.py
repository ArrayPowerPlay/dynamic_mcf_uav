"""Helpers for the slide deck: text/shape/table builders, LaTeX formulas (rendered to PNG with matplotlib's
mathtext), code boxes and the `Deck` wrapper around the HUST PowerPoint template.

Used by build_slides.py and slides_part_b.py. Sizes are in inches (slide 13.33 x 7.5); colours are hex strings.
"""
from __future__ import annotations

import copy
import io
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "slides"
FIG_DIR = ROOT / "figures" / "slides"
FONT = "Arial"  # metric-compatible with Liberation Sans, so the LibreOffice PDF matches PowerPoint

RED, DRED, ORANGE, GOLD = "C00000", "8B0000", "ED7D31", "FFC000"
INK, GREY, LIGHT, LIGHT2, BLUE, LBLUE = "262626", "595959", "FBEDED", "F2F2F2", "2F5597", "E8EEF8"
WHITE = "FFFFFF"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def rgb(hex_: str) -> RGBColor:
    """Hex string -> RGBColor."""
    return RGBColor.from_string(hex_)


# ----------------------------------------------------------------------------- text helpers
_SUBSUP = re.compile(r"(_\{[^}]+\}|_[A-Za-z0-9λρκ]|\^\{[^}]+\}|\^[A-Za-z]+)")


def _runs(par, text: str, size: float, color: str, bold: bool = False, italic: bool = False) -> None:
    """Fill paragraph `par` with runs from `text`; **x** marks bold, *x* italic, `x` monospace; outside
    monospace, `_k` / `_{kk}` is a subscript and `^k` / `^{kk}` a superscript (like d_k, P_k^prev)."""
    for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`.+?`)", text):
        if not part:
            continue
        mono = part.startswith("`")
        strong = part.startswith("**")
        ital = not strong and part.startswith("*")
        body = part[2:-2] if strong else part[1:-1] if (mono or ital) else part
        pieces = [body] if mono else _SUBSUP.split(body)
        for piece in pieces:
            if not piece:
                continue
            base = None
            if not mono and piece[0] in "_^" and len(piece) > 1:
                base = "-25000" if piece[0] == "_" else "30000"
                piece = piece[1:].strip("{}")
            r = par.add_run()
            r.text = piece
            f = r.font
            f.name, f.size, f.bold, f.italic = ("Consolas" if mono else FONT), Pt(size), bold or strong, italic or ital
            f.color.rgb = rgb(color)
            if base:
                f._element.set("baseline", base)


def add_text(slide, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, bullet=False, space=4, italic=False):
    """Add a text box (inches). `paras`: str or list of str / (str, {size,color,bold,bullet,level}) items."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_frame(tb.text_frame, paras, size, color, bold, align, anchor, bullet, space, italic)
    return tb


def fill_frame(tf, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
               bullet=False, space=4, italic=False, margin=0.05) -> None:
    """Write `paras` into text frame `tf` (shared by text boxes and shapes)."""
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = [paras] if isinstance(paras, str) else paras
    for i, item in enumerate(paras):
        text, opt = (item, {}) if isinstance(item, str) else item
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = opt.get("align", align)
        par.space_after = Pt(opt.get("space", space))
        par.line_spacing = 1.0
        _runs(par, text, opt.get("size", size), opt.get("color", color), opt.get("bold", bold),
              opt.get("italic", italic))
        if opt.get("bullet", bullet):
            lvl = opt.get("level", 0)
            pPr = par._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(0.22 + 0.25 * lvl))))
            pPr.set("indent", str(int(-Inches(0.22))))
            pPr.append(parse_xml(f'<a:buClr xmlns:a="{NS_A}"><a:srgbClr val="{RED}"/></a:buClr>'))
            pPr.append(parse_xml(f'<a:buFont xmlns:a="{NS_A}" typeface="Arial"/>'))
            pPr.append(parse_xml(f'<a:buChar xmlns:a="{NS_A}" char="{"•" if lvl == 0 else "–"}"/>'))


def box(slide, x, y, w, h, paras="", fill=LIGHT, line=None, size=14, color=INK, bold=False,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, bullet=False,
        radius=0.08, lw=1.25, space=2):
    """Add a (rounded) rectangle with text; sizes in inches."""
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(lw)
    fill_frame(s.text_frame, paras, size, color, bold, align, anchor, bullet, space, margin=0.1)
    return s


def card(slide, x, y, w, h, title, lines, accent=RED, size=13, title_size=15, bullet=True, fill=LIGHT2):
    """Card: coloured header strip with `title`, body of bullet `lines`."""
    hh = 0.5
    box(slide, x, y, w, h, "", fill=fill, radius=0.03)
    box(slide, x, y, w, hh, title, fill=accent, color=WHITE, bold=True, size=title_size, radius=0.1,
        align=PP_ALIGN.LEFT)
    add_text(slide, x + 0.1, y + hh + 0.06, w - 0.2, h - hh - 0.1, lines, size=size, bullet=bullet, space=5)


def arrow(slide, x1, y1, x2, y2, color=GREY, width=2.25):
    """Straight arrow from (x1, y1) to (x2, y2), inches."""
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    c.line._get_or_add_ln().append(parse_xml(f'<a:tailEnd xmlns:a="{NS_A}" type="triangle" w="med" len="med"/>'))
    return c


def table(slide, x, y, col_w, rows, size=12, row_h=0.36, align=None, head_fill=RED, first_bold=False):
    """Native table (inches); `rows[0]` is the header. Alternating light fills, no theme style."""
    gf = slide.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y), Inches(sum(col_w)),
                                Inches(row_h * len(rows)))
    gf.table._tbl.tblPr.find(f"{{{NS_A}}}tableStyleId").text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, w in enumerate(col_w):
        gf.table.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        gf.table.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = gf.table.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(head_fill if i == 0 else (LIGHT if i % 2 == 0 else WHITE))
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            par = c.text_frame.paragraphs[0]
            par.alignment = (align[j] if align else PP_ALIGN.LEFT)
            _runs(par, str(val), size, WHITE if i == 0 else INK, bold=(i == 0 or (first_bold and j == 0)))
    return gf


def stat(slide, x, y, w, h, big, small, accent=RED):
    """Big-number tile."""
    box(slide, x, y, w, h, "", fill=WHITE, line=accent, radius=0.08, lw=1.5)
    add_text(slide, x, y + 0.05, w, h * 0.55, big, size=28, color=accent, bold=True, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, x + 0.05, y + h * 0.58, w - 0.1, h * 0.4, small, size=11, color=GREY, align=PP_ALIGN.CENTER)


# ----------------------------------------------------------------------------- deck helpers
class Deck:
    """Wraps a Presentation made from the template: all template sample slides are dropped, new ones are
    created from the template layouts so the HUST artwork, footer and numbering are kept."""

    def __init__(self, template: Path):
        self.prs = Presentation(str(template))
        ids = self.prs.slides._sldIdLst
        for sld in list(ids):
            self.prs.part.drop_rel(sld.rId)
            ids.remove(sld)
        self.layouts = {lay.name: lay for lay in self.prs.slide_layouts}

    def _new(self, layout: str, number: bool = True):
        """Add a slide from `layout`; copy the layout's slide-number placeholder (python-pptx skips it)."""
        lay = self.layouts[layout]
        s = self.prs.slides.add_slide(lay)
        for ph in list(s.placeholders):
            if ph.placeholder_format.type != PP_PLACEHOLDER.TITLE:
                ph._element.getparent().remove(ph._element)
        if number:
            for ph in lay.placeholders:
                if ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
                    s.shapes._spTree.append(copy.deepcopy(ph._element))
        return s

    def content(self, title: str, notes: str = "", size: int | None = None):
        """White content slide with a red title (kept left of the top-right artwork); long titles get a smaller font."""
        if size is None:
            size = 26 if len(title) <= 40 else 23 if len(title) <= 50 else 20
        s = self._new("2_Comparison")
        t = s.shapes.title
        t.left, t.top, t.width, t.height = Inches(0.37), Inches(0.18), Inches(8.9), Inches(0.62)
        t.text_frame.word_wrap = True
        t.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = t.text_frame.paragraphs[0]
        _runs(p, title, size, RED, bold=True)
        self.notes(s, notes)
        return s

    def divider(self, title: str, sub: str, notes: str = ""):
        """Red section-divider slide."""
        s = self._new("Title Slide", number=False)
        t = s.shapes.title
        t.left, t.top, t.width, t.height = Inches(1.0), Inches(2.4), Inches(9.0), Inches(1.3)
        t.text_frame.word_wrap = True
        t.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
        t.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        _runs(t.text_frame.paragraphs[0], title, 34, WHITE, bold=True)
        add_text(s, 1.0, 3.8, 9.0, 1.0, sub, size=18, color="FFE5E5")
        self.notes(s, notes)
        return s

    def placeholder(self, title: str, hint: str):
        """Title-only slide left for another team member; `hint` (speaker notes) says what belongs here."""
        s = self.content(title, f"Placeholder, thành viên khác bổ sung. Gợi ý nội dung: {hint}")
        box(s, 3.2, 3.0, 6.9, 1.2, "Nội dung phần này do thành viên khác bổ sung", fill=None, line="BFBFBF",
            size=16, color="7F7F7F", lw=1.5)
        return s

    @staticmethod
    def notes(slide, text: str) -> None:
        """Set speaker notes."""
        if text:
            slide.notes_slide.notes_text_frame.text = text


def pic(slide, name: str, x, y, w=None, h=None):
    """Insert figures/slides/<name>.png at (x, y) inches, scaled to width `w` or height `h`."""
    kw = {"width": Inches(w)} if w else {"height": Inches(h)}
    return slide.shapes.add_picture(str(FIG_DIR / f"{name}.png"), Inches(x), Inches(y), **kw)



# ----------------------------------------------------------------------------- formulas, code, glossary
matplotlib.rcParams["mathtext.fontset"] = "cm"  # Computer Modern: the look of LaTeX


def tex(slide, expr: str, x: float, y: float, size: float = 20, color: str = INK, max_w: float | None = None,
        align: str = "left"):
    """Render the LaTeX math `expr` (matplotlib mathtext subset) to a transparent PNG and place it at (x, y) inches.

    The picture has the natural size of `size` pt text; it is shrunk to `max_w` if wider. With align="center"
    / "right", x is the centre / right edge of the box of width `max_w`. Returns the picture shape.
    """
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, f"${expr}$", fontsize=size, color=f"#{color}")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0.03, transparent=True)
    plt.close(fig)
    buf.seek(0)
    w_px, h_px = Image.open(buf).size
    buf.seek(0)
    w, h = w_px / 300, h_px / 300
    if max_w and w > max_w:
        h, w = h * max_w / w, max_w
    if align != "left" and max_w:
        x = x + (max_w - w) / 2 if align == "center" else x - w
    return slide.shapes.add_picture(buf, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def formula_box(slide, x, y, w, h, exprs, size=20, fill=LIGHT, line=None, caption=None, color=INK):
    """Rounded box holding one or more centred LaTeX formulas (list of str); optional grey caption line below."""
    box(slide, x, y, w, h, "", fill=fill, line=line, radius=0.06)
    n = len(exprs)
    slot = (h - (0.34 if caption else 0.0)) / n
    for i, e in enumerate(exprs):
        pic = tex(slide, e, x + 0.1, y + i * slot + 0.05, size=size, color=color, max_w=w - 0.2, align="center")
        pic.top = Inches(y + i * slot + (slot - pic.height / 914400) / 2)
    if caption:
        add_text(slide, x + 0.1, y + h - 0.36, w - 0.2, 0.32, caption, size=11, color=GREY, align=PP_ALIGN.CENTER)


def code_box(slide, x, y, w, h, lines, size=10.5, title=None, fill="F7F7F7", line="BFBFBF"):
    """Monospace box showing a real file excerpt. In `lines`, [[text]] is highlighted (red, bold) and a line
    starting with '#' is dimmed grey (our own annotation, not part of the file)."""
    box(slide, x, y, w, h, "", fill=fill, line=line, radius=0.02, lw=1)
    top = y + 0.05
    if title:
        add_text(slide, x + 0.08, y + 0.04, w - 0.16, 0.28, title, size=11, color=GREY, bold=True)
        top += 0.3
    tb = slide.shapes.add_textbox(Inches(x + 0.08), Inches(top), Inches(w - 0.16), Inches(h - (top - y) - 0.05))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, ln in enumerate(lines):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.space_after = Pt(0)
        par.line_spacing = 1.0
        dim = ln.startswith("#")
        for part in re.split(r"(\[\[.+?\]\])", ln):
            if not part:
                continue
            hl = part.startswith("[[")
            r = par.add_run()
            r.text = part[2:-2] if hl else part
            r.font.name, r.font.size, r.font.bold = "Consolas", Pt(size), hl
            r.font.color.rgb = rgb(RED if hl else (GREY if dim else INK))
    return tb


def gloss(slide, x, y, w, h, items, title="Giải thích khái niệm", size=11.5, accent=ORANGE, fill="FFF8E5"):
    """Glossary box: `items` is a list of (term, plain-language meaning); the term is shown in bold."""
    box(slide, x, y, w, h, "", fill=fill, line=accent, radius=0.04, lw=1.25)
    add_text(slide, x + 0.1, y + 0.04, w - 0.2, 0.3, title, size=12, bold=True, color=accent)
    add_text(slide, x + 0.1, y + 0.36, w - 0.2, h - 0.4, [(f"**{t}**: {m}", {}) for t, m in items], size=size,
             bullet=True, space=3)


def note_box(slide, x, y, w, h, lines, size=12, fill=WHITE, line="D9D9D9"):
    """Bordered box with bullet `lines`; used where plain text would sit on the decorative ribbon."""
    return box(slide, x, y, w, h, lines, fill=fill, line=line, size=size, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
               bullet=True, space=4, radius=0.04, lw=1)
