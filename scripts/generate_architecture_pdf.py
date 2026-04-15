from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "architecture" / "README.md"
TARGET = ROOT / "docs" / "architecture" / "TraceDriven_GPT_Hub_Architecture.pdf"
FONT_REGULAR = Path("C:/Windows/Fonts/arial.ttf")
FONT_BOLD = Path("C:/Windows/Fonts/arialbd.ttf")
FONT_ITALIC = Path("C:/Windows/Fonts/ariali.ttf")


def register_fonts() -> tuple[str, str, str]:
    if FONT_REGULAR.exists() and FONT_BOLD.exists():
        pdfmetrics.registerFont(TTFont("DocFont", str(FONT_REGULAR)))
        pdfmetrics.registerFont(TTFont("DocFont-Bold", str(FONT_BOLD)))
        if FONT_ITALIC.exists():
            pdfmetrics.registerFont(TTFont("DocFont-Italic", str(FONT_ITALIC)))
        return "DocFont", "DocFont-Bold", "DocFont-Italic" if FONT_ITALIC.exists() else "DocFont"
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


def build_styles():
    regular, bold, italic = register_fonts()
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName=bold,
            fontSize=22,
            leading=27,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1B1F24"),
            spaceAfter=10 * mm,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName=bold,
            fontSize=15,
            leading=19,
            textColor=colors.HexColor("#B00020"),
            spaceBefore=5 * mm,
            spaceAfter=2 * mm,
        ),
        "h3": ParagraphStyle(
            "h3",
            parent=base["Heading3"],
            fontName=bold,
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#1B1F24"),
            spaceBefore=3 * mm,
            spaceAfter=1.5 * mm,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=10,
            leading=14,
            spaceAfter=2.2 * mm,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=10,
            leading=14,
            leftIndent=4 * mm,
        ),
        "code": ParagraphStyle(
            "code",
            parent=base["Code"],
            fontName=regular,
            fontSize=8.5,
            leading=11,
            backColor=colors.HexColor("#F5F5F5"),
            borderColor=colors.HexColor("#DDDDDD"),
            borderWidth=0.5,
            borderPadding=5,
            spaceBefore=2 * mm,
            spaceAfter=3 * mm,
        ),
        "table": ParagraphStyle(
            "table",
            parent=base["BodyText"],
            fontName=regular,
            fontSize=8,
            leading=10,
        ),
        "table_header": ParagraphStyle(
            "table_header",
            parent=base["BodyText"],
            fontName=bold,
            fontSize=8,
            leading=10,
            textColor=colors.white,
        ),
    }
    return styles


def inline_markup(text: str) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r'<font name="DocFont-Bold">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return text


def parse_table(lines: list[str], styles) -> Table:
    rows: list[list[Paragraph]] = []
    for index, line in enumerate(lines):
        if index == 1 and re.fullmatch(r"\|?[\s:\-|]+\|?", line.strip()):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        style = styles["table_header"] if not rows else styles["table"]
        rows.append([Paragraph(inline_markup(cell), style) for cell in cells])

    width = 180 * mm
    col_count = max(len(row) for row in rows)
    col_widths = [width / col_count] * col_count
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D5001F")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FFFFFF")),
            ]
        )
    )
    return table


def markdown_to_flowables(markdown: str):
    styles = build_styles()
    story = []
    lines = markdown.splitlines()
    i = 0
    pending_bullets: list[str] = []

    def flush_bullets():
        nonlocal pending_bullets
        if not pending_bullets:
            return
        items = [
            ListItem(Paragraph(inline_markup(item), styles["bullet"]), leftIndent=8)
            for item in pending_bullets
        ]
        story.append(ListFlowable(items, bulletType="bullet", start="circle", leftIndent=10))
        story.append(Spacer(1, 2 * mm))
        pending_bullets = []

    while i < len(lines):
        line = lines[i].rstrip()

        if not line:
            flush_bullets()
            i += 1
            continue

        if line.startswith("```"):
            flush_bullets()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            story.append(Preformatted("\n".join(code_lines), styles["code"]))
            i += 1
            continue

        if line.startswith("|"):
            flush_bullets()
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            story.append(parse_table(table_lines, styles))
            story.append(Spacer(1, 3 * mm))
            continue

        if line.startswith("# "):
            flush_bullets()
            story.append(Paragraph(inline_markup(line[2:].strip()), styles["title"]))
        elif line.startswith("## "):
            flush_bullets()
            story.append(Paragraph(inline_markup(line[3:].strip()), styles["h2"]))
        elif line.startswith("### "):
            flush_bullets()
            story.append(Paragraph(inline_markup(line[4:].strip()), styles["h3"]))
        elif line.startswith("- "):
            pending_bullets.append(line[2:].strip())
        elif re.match(r"^\d+\. ", line):
            flush_bullets()
            story.append(Paragraph(inline_markup(line), styles["body"]))
        else:
            flush_bullets()
            story.append(Paragraph(inline_markup(line), styles["body"]))

        i += 1

    flush_bullets()
    return story


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("DocFont" if "DocFont" in pdfmetrics.getRegisteredFontNames() else "Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawRightString(200 * mm, 10 * mm, f"TraceDriven GPTHub | {doc.page}")
    canvas.restoreState()


def main() -> None:
    doc = SimpleDocTemplate(
        str(TARGET),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title="Архитектура TraceDriven GPTHub",
        author="TraceDriven",
    )
    story = markdown_to_flowables(SOURCE.read_text(encoding="utf-8"))
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(TARGET)


if __name__ == "__main__":
    main()
