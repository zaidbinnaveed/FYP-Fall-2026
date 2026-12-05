"""Format the Pandoc-generated editable FYP-I report before PDF export."""

import argparse
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


def format_report(path: Path) -> None:
    document = Document(path)
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = section.right_margin = Cm(2.3)
    section.top_margin = section.bottom_margin = Cm(2.15)
    section.different_first_page_header_footer = True
    teal = RGBColor.from_string("12564D")

    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.12
    for level, size in enumerate((19, 14, 12), start=1):
        heading = document.styles[f"Heading {level}"]
        heading.font.name = "Calibri"
        heading.font.color.rgb = teal
        heading.font.size = Pt(size)
        heading.paragraph_format.keep_with_next = True

    first = document.paragraphs[0]
    cover = (
        ("FAST-NU Karachi  |  Artificial Intelligence", 14, True, 65),
        ("OSCC Health Intelligence", 32, True, 8),
        ("A Comparative Study of CNNs, Vision Transformers and Classical Baselines "
         "for H&E Image Screening", 19, False, 30),
        ("Final Year Project I Report  |  Project AI FYP 1015", 13, True, 24),
        ("Zaid Bin Naveed\nMudassir Bhatti\nSheheryar Somro", 15, False, 20),
        ("Supervisor: Miss Rubab Manzar", 13, False, 12),
        ("December 2026", 13, False, 0),
    )
    for value, size, bold, spacing in cover:
        paragraph = first.insert_paragraph_before()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(spacing)
        run = paragraph.add_run(value)
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = teal if bold else RGBColor.from_string("253B38")
    first.paragraph_format.page_break_before = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("OSCC HEALTH INTELLIGENCE  /  FYP-I")
    run.font.size = Pt(8)
    run.font.color.rgb = teal
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("FYP-I  |  ").font.size = Pt(9)
    page_field = OxmlElement("w:fldSimple")
    page_field.set(qn("w:instr"), "PAGE")
    footer._p.append(page_field)

    for table in document.tables:
        for index, row in enumerate(table.rows):
            properties = row._tr.get_or_add_trPr()
            properties.append(OxmlElement("w:cantSplit"))
            if index == 0:
                properties.append(OxmlElement("w:tblHeader"))
            for cell in row.cells:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "12564D" if index == 0 else ("EFF5F2" if index % 2 else "FFFFFF"))
                cell._tc.get_or_add_tcPr().append(shade)
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_before = Pt(3)
                    paragraph.paragraph_format.space_after = Pt(3)
                    for run in paragraph.runs:
                        run.font.size = Pt(9)
                        if index == 0:
                            run.bold = True
                            run.font.color.rgb = RGBColor.from_string("FFFFFF")

    for paragraph in document.paragraphs:
        if paragraph._p.xpath(".//w:drawing"):
            paragraph.paragraph_format.keep_with_next = True

    document.core_properties.title = "OSCC Health Intelligence — Final Year Project I Report"
    document.core_properties.author = "Zaid Bin Naveed; Mudassir Bhatti; Sheheryar Somro"
    document.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    format_report(parser.parse_args().docx)
