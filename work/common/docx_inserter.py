"""Утиліта для вставки структурованого контенту (текст, OMML-формули, таблиці, код, PNG)
у копію офіційного шаблону RGR_PA_2026 (2).docx без порушення його стилів.
"""
from pathlib import Path
import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

TEMPLATE_PATH = Path("/home/vasia/projects/RGR_PA/RGR_PA_2026 (2).docx")


def _set_cell_borders(cell, color: str = "000000", sz: str = "4"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        tcBorders.append(el)


def _set_cell_shading(cell, fill: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _set_cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for name, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{name}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _style_run(run, font_name="Times New Roman", size_pt=12, bold=False, italic=False, color=None):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)


class SectionCursor:
    """Курсор для послідовної вставки елементів одразу після якірного абзацу."""

    def __init__(self, doc: docx.Document, anchor_p):
        self.doc = doc
        self._last_elm = anchor_p._p

    def _insert_p(
        self,
        text: str = "",
        size_pt: float = 12,
        bold: bool = False,
        italic: bool = False,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_before: float = 2,
        space_after: float = 4,
        first_line_cm: float = 0.0,
        font_name: str = "Times New Roman",
    ):
        p_elm = OxmlElement("w:p")
        self._last_elm.addnext(p_elm)
        self._last_elm = p_elm
        p = docx.text.paragraph.Paragraph(p_elm, self.doc)
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        if first_line_cm:
            p.paragraph_format.first_line_indent = Cm(first_line_cm)
        if text:
            run = p.add_run(text)
            _style_run(run, font_name=font_name, size_pt=size_pt, bold=bold, italic=italic)
        return p

    def add_text(self, text: str, bold: bool = False, italic: bool = False, size_pt: float = 12,
                 align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before: float = 2, space_after: float = 4):
        return self._insert_p(
            text=text, size_pt=size_pt, bold=bold, italic=italic,
            align=align, space_before=space_before, space_after=space_after
        )

    def add_subheading(self, text: str):
        return self._insert_p(
            text=text, size_pt=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT,
            space_before=7, space_after=3
        )

    def add_rich_paragraph(self, parts: list, align=WD_ALIGN_PARAGRAPH.LEFT,
                           space_before: float = 2, space_after: float = 4, size_pt: float = 12):
        """Вставляє абзац зі змішаних елементів: (str, dict_style) або готовий lxml OMML-елемент."""
        p = self._insert_p(text="", align=align, space_before=space_before, space_after=space_after)
        for item in parts:
            if isinstance(item, str):
                r = p.add_run(item)
                _style_run(r, size_pt=size_pt)
            elif isinstance(item, tuple):
                txt, opts = item
                r = p.add_run(txt)
                _style_run(
                    r,
                    font_name=opts.get("font", "Times New Roman"),
                    size_pt=opts.get("size", size_pt),
                    bold=opts.get("bold", False),
                    italic=opts.get("italic", False),
                )
            else:
                # lxml element (<m:oMath> or <m:oMathPara>)
                p._p.append(item)
        return p

    def add_omath_display(self, omath_elm, space_before: float = 3, space_after: float = 4):
        p = self._insert_p(text="", align=WD_ALIGN_PARAGRAPH.CENTER,
                           space_before=space_before, space_after=space_after)
        p._p.append(omath_elm)
        return p

    def add_table(
        self,
        headers: list[str] | None,
        rows: list[list[str]],
        font_size: float = 10.5,
        col_widths_cm: list[float] | None = None,
        align_cols: list | None = None,
        mono_cols: set[int] | None = None,
    ):
        ncols = len(headers) if headers else len(rows[0])
        total_rows = len(rows) + (1 if headers else 0)
        tbl = self.doc.add_table(rows=total_rows, cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        # Переносимо створену таблицю з кінця документа одразу після _last_elm
        self._last_elm.addnext(tbl._tbl)
        self._last_elm = tbl._tbl

        mono_cols = mono_cols or set()
        row_idx = 0
        if headers:
            for c, htext in enumerate(headers):
                cell = tbl.cell(0, c)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                _set_cell_borders(cell)
                _set_cell_margins(cell, top=40, bottom=40, left=60, right=60)
                if col_widths_cm:
                    cell.width = Cm(col_widths_cm[c])
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                r = p.add_run(str(htext))
                _style_run(r, size_pt=font_size, bold=False)
            row_idx = 1

        for r_data in rows:
            for c, val in enumerate(r_data):
                cell = tbl.cell(row_idx, c)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                _set_cell_borders(cell)
                _set_cell_margins(cell, top=30, bottom=30, left=60, right=60)
                if col_widths_cm:
                    cell.width = Cm(col_widths_cm[c])
                p = cell.paragraphs[0]
                if align_cols and c < len(align_cols):
                    p.alignment = align_cols[c]
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(1)
                r = p.add_run(str(val))
                _style_run(
                    r,
                    font_name="Consolas" if c in mono_cols else "Times New Roman",
                    size_pt=font_size - 0.5 if c in mono_cols else font_size,
                )
            row_idx += 1

        # Порожній малий відступ після таблиці
        self._insert_p(text="", space_before=0, space_after=3, size_pt=6)
        return tbl

    def add_code_block(self, code_text: str, font_size: float = 9.5):
        """Звичайні абзаци моноширинним шрифтом без фону та рамок (як при вставці з IDE у Word)."""
        lines = code_text.rstrip("\n").splitlines()
        for line in lines:
            p = self._insert_p(
                text=line,
                size_pt=font_size,
                bold=False,
                italic=False,
                align=WD_ALIGN_PARAGRAPH.LEFT,
                space_before=0,
                space_after=0,
                font_name="Courier New",
            )
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.line_spacing = 1.05
        self._insert_p(text="", space_before=0, space_after=4, size_pt=6)

    def add_image(self, image_path: Path | str, width_cm: float = 15.5, caption: str | None = None):
        p = self._insert_p(text="", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4, space_after=2)
        run = p.add_run()
        run.add_picture(str(image_path), width=Cm(width_cm))
        if caption:
            self._insert_p(
                text=caption,
                size_pt=10.5,
                italic=True,
                align=WD_ALIGN_PARAGRAPH.CENTER,
                space_before=1,
                space_after=6,
            )
        return p


class RgrTemplate:
    def __init__(self, template_path: Path = TEMPLATE_PATH):
        self.doc = docx.Document(str(template_path))

    def set_variant_title(self, variant_num: int = 14):
        for p in self.doc.paragraphs:
            if "Варіант 1,2" in p.text:
                p.text = ""
                r = p.add_run(f"Варіант {variant_num}")
                _style_run(r, size_pt=14, bold=False)
                break

    def cursor_after_task_heading(self, task_num: int, sub_label: str) -> SectionCursor:
        """Знаходить якірний абзац `sub_label` усередині секції `Завдання {task_num}.`."""
        in_task = False
        target_start = f"Завдання {task_num}."
        next_start = f"Завдання {task_num + 1}."
        for p in self.doc.paragraphs:
            t = p.text.strip()
            if t.startswith(target_start):
                in_task = True
                continue
            if in_task and t.startswith(next_start):
                break
            if in_task and t == sub_label:
                return SectionCursor(self.doc, p)
        raise KeyError(f"Anchor not found: task={task_num}, sub_label={sub_label!r}")

    def save(self, out_path: Path | str):
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(out_path))
