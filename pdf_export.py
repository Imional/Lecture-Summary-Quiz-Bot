"""Turns a result (Markdown text) into a PDF file."""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from texts import t

# Put a font file (.ttf) in this folder for the best Korean text, for example Nanum Gothic.
FONT_FOLDER = Path(__file__).with_name("fonts")


# ----- Fonts -----
def _register_ttf(name, path):
    try:
        pdfmetrics.registerFont(TTFont(name, str(path)))
    except TTFError:   # font collections (.ttc) need a number
        pdfmetrics.registerFont(TTFont(name, str(path), subfontIndex=0))


def choose_fonts(text):
    """Returns (regular, bold) font names. Uses your font file if there is one."""
    files = []
    if FONT_FOLDER.exists():
        files = sorted(list(FONT_FOLDER.glob("*.ttf")) + list(FONT_FOLDER.glob("*.ttc")))
    if files:
        regular = next((f for f in files if "bold" not in f.name.lower()), files[0])
        bold = next((f for f in files if "bold" in f.name.lower()), regular)
        names = {"QuizRegular": regular, "QuizBold": bold}
        for name, path in names.items():
            _register_ttf(name, path)
        pdfmetrics.registerFontFamily("QuizRegular", normal="QuizRegular", bold="QuizBold",
                                      italic="QuizRegular", boldItalic="QuizBold")
        return "QuizRegular", "QuizBold"

    # No font file: use PDF's built-in Asian fonts (they rely on the viewer's fonts)
    if re.search(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]", text):
        face = "HYGothic-Medium"
    elif re.search(r"[\u3040-\u30ff\u3400-\u9fff]", text):
        face = "HeiseiKakuGo-W5"
    else:
        return "Helvetica", "Helvetica-Bold"
    if face not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(UnicodeCIDFont(face))
    pdfmetrics.registerFontFamily(face, normal=face, bold=face, italic=face, boldItalic=face)
    return face, face


# ----- Text cleaning -----
ARROWS = {"→": "->", "←": "<-", "≥": ">=", "≤": "<=", "≠": "!=", "…": "..."}


def clean(text, simple_font):
    text = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]", "", text)   # emoji and symbols
    if simple_font:
        for old, new in ARROWS.items():
            text = text.replace(old, new)
        text = text.encode("cp1252", "replace").decode("cp1252")
    return text


def inline(text):
    """Markdown bold, italic and code to PDF text styles."""
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r'<font backColor="#EEEEEE">\1</font>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", text)
    return text


def paragraph(text, style, **kwargs):
    try:
        return Paragraph(inline(text), style, **kwargs)
    except Exception:    # broken styling: fall back to plain text
        return Paragraph(escape(text), style, **kwargs)


# ----- Building the PDF -----
@st.cache_data(show_spinner=False, max_entries=50)
def pdf_bytes(title, markdown_text, footer):
    regular, bold = choose_fonts(title + markdown_text + footer)
    simple = regular == "Helvetica"
    title, markdown_text, footer = (clean(x, simple) for x in (title, markdown_text, footer))

    base = ParagraphStyle("base", fontName=regular, fontSize=10.5, leading=16, spaceAfter=3)
    heads = {
        1: ParagraphStyle("h1", parent=base, fontName=bold, fontSize=16, leading=21, spaceBefore=8, spaceAfter=5),
        2: ParagraphStyle("h2", parent=base, fontName=bold, fontSize=13.5, leading=18, spaceBefore=8, spaceAfter=4),
        3: ParagraphStyle("h3", parent=base, fontName=bold, fontSize=11.5, leading=16, spaceBefore=6, spaceAfter=3),
    }
    title_style = ParagraphStyle("title", parent=base, fontName=bold, fontSize=20, leading=26, spaceAfter=6)
    code_style = ParagraphStyle("code", parent=base, backColor="#F3F4F6", leftIndent=6, rightIndent=6, spaceAfter=0)

    width = A4[0] - 40 * mm
    story = [paragraph(title, title_style),
             HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#4F46E5")),
             Spacer(1, 8)]

    lines = markdown_text.splitlines()
    i, in_code = 0, False
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        i += 1

        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            story.append(Paragraph(escape(line).replace(" ", "&nbsp;") or "&nbsp;", code_style))
            continue
        if not stripped:
            story.append(Spacer(1, 4))
            continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
            continue

        heading = re.match(r"(#{1,6})\s+(.*)", stripped)
        if heading:
            level = min(len(heading.group(1)), 3)
            story.append(paragraph(heading.group(2), heads[level]))
            continue

        if stripped.startswith("|"):     # a table
            rows = [stripped]
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            data = []
            for row in rows:
                cells = [c.strip() for c in row.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    continue
                data.append(cells)
            columns = max(len(r) for r in data)
            cell_style = ParagraphStyle("cell", parent=base, fontSize=9.5, leading=13, spaceAfter=0)
            data = [[paragraph(c, cell_style) for c in r + [""] * (columns - len(r))] for r in data]
            table = Table(data, colWidths=[width / columns] * columns, repeatRows=1)
            table.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story += [table, Spacer(1, 6)]
            continue

        bullet = re.match(r"(\s*)[-*+]\s+(.*)", line)
        numbered = re.match(r"(\s*)(\d+)[.)]\s+(.*)", line)
        if bullet or numbered:
            match = bullet or numbered
            level = len(match.group(1)) // 2
            style = ParagraphStyle("item", parent=base, leftIndent=16 + 14 * level,
                                   bulletIndent=4 + 14 * level, spaceAfter=2)
            if bullet:
                story.append(paragraph(match.group(2), style, bulletText="•" if not simple else "-"))
            else:
                story.append(paragraph(match.group(3), style, bulletText=f"{match.group(2)}."))
            continue

        story.append(paragraph(stripped.lstrip("> "), base))

    def page_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(regular, 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(20 * mm, 10 * mm, footer[:110])
        canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, str(doc.page))
        canvas.restoreState()

    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title=title, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=18 * mm, bottomMargin=20 * mm).build(
        story, onFirstPage=page_footer, onLaterPages=page_footer)
    return buffer.getvalue()


# ----- Buttons -----
def download_buttons(name, result, title, key):
    """Two download buttons for one result: Markdown and PDF."""
    left, right = st.columns(2)
    left.download_button(t("download", name=t(name)), result,
                         file_name=f"{name.lower()}.md", key=f"md_{key}")
    try:
        data = pdf_bytes(f"{title} - {t(name)}", result, t("pdf_footer"))
        right.download_button(t("download_pdf", name=t(name)), data,
                              file_name=f"{name.lower()}.pdf", mime="application/pdf", key=f"pdf_{key}")
    except Exception as error:
        right.caption(t("pdf_failed", error=error))
