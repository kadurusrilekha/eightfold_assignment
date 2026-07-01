from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, ListFlowable, ListItem


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "design_one_pager.md"
OUTPUT = ROOT / "design_one_pager.pdf"


def parse_markdown(lines):
    story = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=22,
        leading=28,
        textColor=colors.HexColor("#1f4e79"),
        spaceAfter=12,
    )
    heading2_style = ParagraphStyle(
        "Heading2Style",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#2f5597"),
        spaceBefore=10,
        spaceAfter=6,
    )
    heading3_style = ParagraphStyle(
        "Heading3Style",
        parent=styles["Heading3"],
        fontName="Times-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#3f5f8f"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyStyle",
        parent=styles["BodyText"],
        fontName="Times-Roman",
        fontSize=10.5,
        leading=14,
        spaceAfter=6,
        textColor=colors.HexColor("#222222"),
    )
    bullet_style = ParagraphStyle(
        "BulletStyle",
        parent=body_style,
        leftIndent=18,
        bulletIndent=0,
        spaceAfter=4,
    )

    title = None
    in_list = False
    list_items = []

    def flush_list():
        nonlocal in_list, list_items
        if list_items:
            story.append(ListFlowable([ListItem(Paragraph(item, bullet_style), bulletColor=colors.HexColor("#2f5597")) for item in list_items], bulletType="bullet"))
            story.append(Spacer(1, 0.1 * inch))
        list_items = []
        in_list = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_list()
            continue
        if stripped.startswith("# "):
            flush_list()
            if title is None:
                title = stripped[2:]
                story.append(Paragraph(title, title_style))
                story.append(Spacer(1, 0.15 * inch))
            else:
                story.append(Paragraph(stripped[2:], heading2_style))
        elif stripped.startswith("## "):
            flush_list()
            story.append(Paragraph(stripped[3:], heading2_style))
        elif stripped.startswith("### "):
            flush_list()
            story.append(Paragraph(stripped[4:], heading3_style))
        elif stripped.startswith("- "):
            in_list = True
            list_items.append(stripped[2:].strip())
        else:
            flush_list()
            story.append(Paragraph(stripped, body_style))

    flush_list()
    return story


def build_pdf():
    text = INPUT.read_text(encoding="utf-8")
    lines = text.splitlines()
    story = parse_markdown(lines)
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=LETTER, rightMargin=0.8 * inch, leftMargin=0.8 * inch, topMargin=0.8 * inch, bottomMargin=0.8 * inch)
    doc.build(story)


if __name__ == "__main__":
    build_pdf()
