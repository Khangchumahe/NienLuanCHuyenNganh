"""Build the submission Word document from the checked report and rendered figures.

Requirements: Python 3.10+, python-docx, and Pandoc on PATH. Word can refresh
the three native index fields after figures, headings, or pagination change.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import tempfile

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph


FONT = "Times New Roman"
WIDTH = Cm(15.5)
CAPTION = re.compile(r"^(Hình|Bảng) (\d+)\.(\d+)\. ")
INDEX_CODES = {
    "HEADINGS": r'TOC \o "1-3" \h \z \u',
    "FIGURES": r'TOC \h \z \t "Report Figure,1"',
    "TABLES": r'TOC \h \z \t "Report Table,1"',
}
TABLE_WIDTHS = {
    "0.1": (0.26, 0.38, 0.36),
    "1.1": (0.23, 0.77),
    "1.2": (0.19, 0.29, 0.52),
    "1.3": (0.14, 0.47, 0.39),
    "1.4": (0.14, 0.39, 0.47),
    "1.5": (0.29, 0.71),
    "2.1": (0.19, 0.37, 0.44),
    "2.2": (0.27, 0.73),
    "2.3": (0.23, 0.43, 0.34),
    "2.4": (0.25, 0.75),
    "3.1": (0.20, 0.40, 0.40),
    "3.2": (0.17, 0.22, 0.25, 0.22, 0.14),
    "3.3": (0.12, 0.48, 0.40),
    "3.4": (0.25, 0.75),
    "3.5": (0.38, 0.19, 0.43),
    "3.6": (0.27, 0.20, 0.20, 0.33),
    "3.7": (0.29, 0.71),
    "4.1": (0.20, 0.43, 0.37),
}


def xml(tag: str, **attrs):
    element = OxmlElement(tag)
    for key, value in attrs.items():
        element.set(qn(f"w:{key}"), str(value))
    return element


def replace_child(parent, child):
    for old in parent.findall(child.tag):
        parent.remove(old)
    parent.append(child)


def sort_properties(element, order):
    positions = {qn(f"w:{key}"): index for index, key in enumerate(order.split())}
    element[:] = sorted(element, key=lambda child: positions.get(child.tag, len(positions)))


def font_xml(props):
    fonts = props.find(qn("w:rFonts"))
    if fonts is None:
        fonts = xml("w:rFonts")
        props.insert(0, fonts)
    fonts.attrib.clear()
    for attribute in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{attribute}"), FONT)
    for tag in ("sz", "szCs"):
        replace_child(props, xml(f"w:{tag}", val="26"))


def normalize_styles(doc):
    for style in doc.styles:
        if style.type in (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER):
            font_xml(style.element.get_or_add_rPr())
            style.font.color.rgb = RGBColor(0, 0, 0)
            if style.type == WD_STYLE_TYPE.PARAGRAPH:
                style.paragraph_format.line_spacing = 1.2
    for props in doc.part.numbering_part.element.xpath(".//w:rPr"):
        font_xml(props)
    default_style = doc.styles["Normal"]
    default_style.paragraph_format.space_after = Pt(4)
    default_style.paragraph_format.widow_control = True
    default_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name in ("Body Text", "First Paragraph", "Compact", "Source Code"):
        if name in doc.styles:
            style = doc.styles[name]
            style.paragraph_format.space_before = Pt(0)
            style.paragraph_format.space_after = Pt(4)
            style.paragraph_format.widow_control = True
    if "Source Code" in doc.styles:
        doc.styles["Source Code"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for level in range(1, 10):
        style = next(item for item in doc.styles if item.style_id == f"Heading{level}")
        style.font.bold = True
        style.font.italic = False
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.keep_together = True
        style.paragraph_format.space_before = Pt(14 if level > 1 else 0)
        style.paragraph_format.space_after = Pt(8)
        style.paragraph_format.alignment = (
            WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
        )
        for border in style.element.xpath("./w:pPr/w:pBdr"):
            border.getparent().remove(border)
    for name in ("Report Figure", "Report Table", "Report Index Title", "Report Cover",
                 "Report Image", "Report Equation", "Report Cell", "Report Entry"):
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = default_style
        font_xml(style.element.get_or_add_rPr())
    for name in ("Report Figure", "Report Table", "Report Index Title"):
        style = doc.styles[name]
        style.font.bold = True
        style.paragraph_format.keep_together = True
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for name in ("Report Table", "Report Index Title", "Report Image"):
        doc.styles[name].paragraph_format.keep_with_next = True
    for name in ("Report Cover", "Report Image"):
        doc.styles[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Report Figure"].paragraph_format.space_before = Pt(3)
    doc.styles["Report Table"].paragraph_format.space_before = Pt(6)
    doc.styles["Report Table"].paragraph_format.space_after = Pt(5)
    doc.styles["Report Index Title"].paragraph_format.space_after = Pt(14)
    doc.styles["Report Image"].paragraph_format.space_after = Pt(0)
    doc.styles["Report Cell"].paragraph_format.space_after = Pt(0)
    doc.styles["Report Cell"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.styles["Report Entry"].paragraph_format.space_after = Pt(0)
    doc.styles["Report Entry"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # Formatting for results created by Word when an index field refreshes.
    for level in range(1, 10):
        name = f"TOC {level}"
        style = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles["Report Entry"]
        font_xml(style.element.get_or_add_rPr())
        style.paragraph_format.left_indent = Cm(0.42 * (level - 1))
        style.paragraph_format.space_after = Pt(0)
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.line_spacing = 1.2


def field_token(paragraph, kind, *, dirty=False):
    attrs = {"fldCharType": kind}
    if dirty:
        attrs["dirty"] = "true"
    paragraph.add_run()._r.append(xml("w:fldChar", **attrs))


def field_code(paragraph, instruction):
    field = xml("w:instrText")
    field.set(qn("xml:space"), "preserve")
    field.text = f" {instruction} "
    paragraph.add_run()._r.append(field)


def field(paragraph, instruction, value):
    field_token(paragraph, "begin")
    field_code(paragraph, instruction)
    field_token(paragraph, "separate")
    paragraph.add_run(value)
    field_token(paragraph, "end")


def get_or_add_section_break(paragraph, properties):
    doc = paragraph._parent
    element = xml("w:p")
    paragraph._p.addprevious(element)
    marker = Paragraph(element, doc)
    marker.paragraph_format.space_before = Pt(0)
    marker.paragraph_format.space_after = Pt(0)
    marker.paragraph_format.line_spacing = Pt(1)
    marker._p.get_or_add_pPr().append(deepcopy(properties))


def insert_index(doc, marker, kind, entries, page_map):
    for position, (title, level) in enumerate(entries):
        paragraph = marker.insert_paragraph_before(style=f"TOC {level}")
        paragraph.paragraph_format.left_indent = Cm(.42 * (level - 1))
        paragraph.paragraph_format.tab_stops.add_tab_stop(WIDTH, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        paragraph.paragraph_format.keep_with_next = False
        if position == 0:
            field_token(paragraph, "begin", dirty=True)
            field_code(paragraph, INDEX_CODES[kind])
            field_token(paragraph, "separate")
        paragraph.add_run(title)
        if title in page_map:
            paragraph.add_run(f"\t{page_map[title]}")
        if position == len(entries) - 1:
            field_token(paragraph, "end")
    marker._p.getparent().remove(marker._p)


def prepare_markdown(source):
    source = re.sub(
        r"<!-- WORD_FIELD TOC_(HEADINGS|FIGURES|TABLES) -->.*?(?=^# )",
        lambda m: f"AURAFIELD{m[1]}\n\n", source, flags=re.M | re.S,
    )
    source = re.sub(
        r"```mermaid\n[\s\S]*?\n```\n(?=Hình (\d+)\.(\d+)\.)",
        lambda m: f"AURAFIG{m[1]}X{m[2]}\n\n", source,
    )
    source = re.sub(
        r"(?m)^\$\$\n([\s\S]*?)\\tag\{(\d+)\.(\d+)\}\n\$\$",
        lambda m: f"$$\n{m[1].rstrip()}\n$$\n\nAURAMATH{m[2]}X{m[3]}", source,
    )
    return source


def notes_for_index(source):
    headings, figures, tables = [], [], []
    start = False
    for line in source.splitlines():
        if line == "# LỜI CẢM ƠN":
            start = True
        heading = re.match(r"^(#{1,3}) (.+)$", line)
        if start and heading and heading[2] != "MỤC LỤC":
            headings.append((heading[2], len(heading[1])))
        if CAPTION.match(line):
            (figures if line.startswith("Hình") else tables).append((line, 1))
    return {"HEADINGS": headings, "FIGURES": figures, "TABLES": tables}


def format_tables(doc, labels):
    for table, label in zip(doc.tables, labels, strict=True):
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        cover = label == "cover"
        widths = (0.5, 0.5) if cover else TABLE_WIDTHS[label]
        for column, ratio in zip(table.columns, widths, strict=True):
            column.width = int(WIDTH * ratio)
        props = table._tbl.tblPr
        replace_child(props, xml("w:tblW", type="dxa", w=WIDTH.twips))
        borders = xml("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            borders.append(xml(f"w:{side}", val="nil" if cover else "single", sz=5, color="B9C1C9"))
        replace_child(props, borders)
        margins = xml("w:tblCellMar")
        vertical_padding = 30 if label == "4.1" else 65
        for side in ("top", "left", "bottom", "right"):
            margins.append(xml(f"w:{side}", type="dxa", w=vertical_padding if side in ("top", "bottom") else 90))
        replace_child(props, margins)
        sort_properties(props, "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize "
                       "tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd "
                       "tblLayout tblCellMar tblLook tblCaption tblDescription tblPrChange")
        for index, row in enumerate(table.rows):
            props = row._tr.get_or_add_trPr()
            replace_child(props, xml("w:cantSplit"))
            if index == 0:
                replace_child(props, xml("w:tblHeader"))
            for cell, ratio in zip(row.cells, widths, strict=True):
                cell.width = int(WIDTH * ratio)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
                if index == 0 and not cover:
                    replace_child(cell._tc.get_or_add_tcPr(), xml("w:shd", fill="EEF2F6", val="clear"))
                for paragraph in cell.paragraphs:
                    paragraph.style = doc.styles["Report Cell"]
                    paragraph.paragraph_format.keep_with_next = index == 0
                    paragraph.paragraph_format.keep_together = True
                    if cover:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    if index == 0:
                        for run in paragraph.runs:
                            run.bold = True


def format_document(doc, source, figure_folder, page_map):
    normalize_styles(doc)
    props = doc.core_properties
    props.title = "AURA Fashion — Báo cáo niên luận ngành Kỹ thuật phần mềm"
    props.author = "Nguyễn Đức Khang, Nguyễn Trường Thịnh, Trịnh Hoàng Nam Phương"
    props.subject = "Niên luận ngành Kỹ thuật phần mềm — Trường Đại học Cần Thơ"
    props.keywords = "AURA Fashion, niên luận, kỹ thuật phần mềm, RAG, VNPay Sandbox"
    default_language = xml("w:lang", val="vi-VN")
    replace_child(doc.styles["Normal"].element.get_or_add_rPr(), default_language)
    for props in doc.element.xpath(".//w:rPr"):
        font_xml(props)

    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(3), Cm(3)
    section.left_margin, section.right_margin = Cm(3.5), Cm(2)
    section.footer_distance, section.header_distance = Cm(1.5), Cm(1.5)
    base = section._sectPr
    replace_child(base, xml("w:type", val="nextPage"))
    cover = deepcopy(base)
    border = xml("w:pgBorders", offsetFrom="page")
    for side in ("top", "left", "bottom", "right"):
        border.append(xml(f"w:{side}", val="double", sz=8, space=27, color="52677A"))
    replace_child(cover, border)
    source_indices = notes_for_index(source)
    labels = ["cover"]
    images = 0
    in_cover = True
    compact_section = False
    last = None

    for p in list(doc.paragraphs):
        value = p.text.strip()
        if value in ("BÌA NGOÀI", "BÌA TRONG"):
            if value == "BÌA TRONG":
                get_or_add_section_break(p, cover)
            p._p.getparent().remove(p._p)
            continue
        if value == "LỜI CẢM ƠN":
            get_or_add_section_break(p, cover)
            in_cover = False
        if in_cover:
            p.style = doc.styles["Report Cover"]
            p.paragraph_format.keep_together = True
            if value.startswith("NIÊN LUẬN"):
                p.paragraph_format.space_before = Pt(55)
                p.paragraph_format.space_after = Pt(22)
            elif value == "Đề tài":
                p.paragraph_format.space_after = Pt(12)
            elif value.startswith("AURA FASHION"):
                p.paragraph_format.space_after = Pt(43)
            elif value.startswith("Cần Thơ,"):
                p.paragraph_format.space_before = Pt(80)
        elif value == "MỤC LỤC":
            p.style = doc.styles["Report Index Title"]
            p.paragraph_format.page_break_before = True
        elif p.style.name == "Heading 1" and value != "LỜI CẢM ƠN":
            p.paragraph_format.page_break_before = True
            compact_section = value == "KẾT LUẬN" or value.startswith("PHỤ LỤC.")
        elif value.startswith("AURAFIELD"):
            insert_index(doc, p, value.removeprefix("AURAFIELD"), source_indices[value.removeprefix("AURAFIELD")], page_map)
            continue
        elif re.fullmatch(r"AURAFIG\d+X\d+", value):
            chapter, item = value.removeprefix("AURAFIG").split("X")
            p.clear()
            p.style = doc.styles["Report Image"]
            picture = p.add_run().add_picture(str(figure_folder / f"hinh_{chapter}_{item}.png"))
            height_limit = Cm(17.0 if (chapter, item) == ("2", "3") else 19.0)
            factor = min(WIDTH / picture.width, height_limit / picture.height)
            picture.width = int(picture.width * factor)
            picture.height = int(picture.height * factor)
            images += 1
        elif re.fullmatch(r"AURAMATH\d+X\d+", value):
            number = value.removeprefix("AURAMATH").replace("X", ".")
            eq = last._p.xpath(".//m:oMath")
            if len(eq) != 1:
                raise ValueError(f"Pandoc did not emit an editable equation for {number}")
            p.clear()
            p.style = doc.styles["Report Equation"]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.keep_together = True
            p.paragraph_format.tab_stops.add_tab_stop(WIDTH // 2, WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(WIDTH, WD_TAB_ALIGNMENT.RIGHT)
            p.add_run("\t")
            p._p.append(deepcopy(eq[0]))
            p.add_run(f"\t({number})")
            last._p.getparent().remove(last._p)
        elif match := CAPTION.match(value):
            if match[1] == "Bảng":
                p.style = doc.styles["Report Table"]
                labels.append(f"{match[2]}.{match[3]}")
            else:
                p.style = doc.styles["Report Figure"]
                if last is not None:
                    last.paragraph_format.keep_with_next = True
        if compact_section and p.style.name != "Report Image":
            p.paragraph_format.space_after = Pt(2)
            if p.style.name == "Heading 2":
                p.paragraph_format.space_before = Pt(7)
                p.paragraph_format.space_after = Pt(4)
            elif p.style.name != "Heading 1":
                p.paragraph_format.space_before = Pt(0)
        last = p

    if images != 8 or len(doc.tables) != len(labels):
        raise ValueError("Expected eight embedded diagrams and one native table per caption")
    format_tables(doc, labels)
    final_section = doc.sections[-1]
    # Page numbers start at one after the two cover pages.
    number = xml("w:pgNumType", start=1, fmt="decimal")
    final_section._sectPr.insert_element_before(number, "w:cols", "w:docGrid")
    final_section.footer.is_linked_to_previous = False
    page = final_section.footer.paragraphs[0]
    page.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(page, "PAGE", "1")
    for section in doc.sections:
        sort_properties(section._sectPr, "headerReference footerReference footnotePr endnotePr "
                        "type pgSz pgMar paperSrc pgBorders lnNumType pgNumType cols formProt "
                        "vAlign noEndnote titlePg textDirection bidi rtlGutter docGrid printerSettings sectPrChange")
    settings = doc.settings.element
    for old in settings.findall(qn("w:updateFields")):
        settings.remove(old)
    settings.insert_element_before(xml("w:updateFields", val="true"), "w:hdrShapeDefaults",
                                   "w:footnotePr", "w:endnotePr", "w:compat", "w:docVars",
                                   "w:rsids", "m:mathPr", "w:themeFontLang")



def main():
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=folder / "FULL_REPORT.md")
    parser.add_argument("--figures", type=Path, default=folder / "figures")
    parser.add_argument("--output", type=Path, default=folder / "BaoCao_NienLuan_AURA_Fashion.docx")
    parser.add_argument("--page-map", type=Path, help="Optional cached heading and caption page numbers")
    args = parser.parse_args()
    source = args.input.read_text(encoding="utf-8")
    page_map = json.loads(args.page_map.read_text()) if args.page_map else {}
    with tempfile.TemporaryDirectory(prefix="aura-word-") as tmp:
        intermediate = Path(tmp) / "intermediate.docx"
        subprocess.run(
            ["pandoc", "--from=markdown-implicit_figures", "--to=docx", "--output", str(intermediate)],
            input=prepare_markdown(source), encoding="utf-8", check=True,
        )
        doc = Document(intermediate)
        format_document(doc, source, args.figures, page_map)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        doc.save(args.output)


if __name__ == "__main__":
    main()
