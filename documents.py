"""Everything about PDF and Markdown files."""
import re

import pymupdf
import streamlit as st
from google import genai
from google.genai import types

TYPES = ["pdf", "md"]
MAX_CHARS = 100_000   # longer files are cut here to save time

SUMMARY_PROMPT = (
    "Summarize the key concepts of the lecture material below for a university "
    "student majoring in the subject. Use clear Markdown headings and bullet points."
)
QUIZ_PROMPT = (
    "Based on the lecture material below, write 5 likely exam questions "
    "(3 multiple choice, 2 short answer). Put all answers and explanations at the bottom."
)


def read_file(uploaded):
    """Turn an uploaded PDF or Markdown file into plain text."""
    data = uploaded.getvalue()
    if uploaded.name.lower().endswith(".md"):
        return data.decode("utf-8-sig", errors="replace")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return "\n".join(f"[Page {n}]\n{page.get_text()}" for n, page in enumerate(doc, 1))


def ask(api_key, model, instruction, material, pdf_bytes=None):
    """Send the text (and optionally the PDF itself) to Gemini, piece by piece."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=120_000))
    contents = f"{instruction}\n\n--- MATERIAL ---\n{material}"
    if pdf_bytes:
        contents = [
            types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
            "The lecture PDF is attached. Also use how its pages look to notice parts "
            "that are highlighted, underlined, circled or in colored text.\n" + contents,
        ]
    stream = client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="low")
        ),
    )
    for chunk in stream:
        if chunk.text:
            yield chunk.text


# ===== Finding marked parts =====
MAX_MARKS = 150          # how many marked parts are sent to Gemini
MAX_MARKS_PER_PAGE = 60  # more drawn shapes than this on a page are probably design

COLORS = {
    "red": (220, 40, 40), "orange": (240, 140, 30), "yellow": (240, 220, 40),
    "green": (40, 160, 60), "blue": (40, 80, 220), "purple": (140, 50, 180),
    "pink": (240, 110, 170), "brown": (140, 90, 40),
}
ANNOT_KINDS = {
    "Highlight": "highlight", "Underline": "underline", "Squiggly": "wavy underline",
    "StrikeOut": "crossed out", "Circle": "circled", "Square": "boxed",
    "Ink": "hand-drawn mark", "FreeText": "note", "Text": "note",
}


def color_name(rgb):
    """Closest simple color name, like 'red'."""
    return min(COLORS, key=lambda n: sum((a - b) ** 2 for a, b in zip(COLORS[n], rgb)))


def is_colored(rgb):
    """True for real colors, False for black, white and gray."""
    return max(rgb) - min(rgb) >= 70


def to_rgb(color):
    """Turn PyMuPDF colors (a number or a tuple of 0-1 values) into (r, g, b) from 0-255."""
    if color is None:
        return None
    if isinstance(color, int):
        return ((color >> 16) & 255, (color >> 8) & 255, color & 255)
    if len(color) == 3:
        return tuple(int(v * 255) for v in color)
    if len(color) == 1:
        return (int(color[0] * 255),) * 3
    return None


def words_of(page):
    """List of (rectangle, word) for a page."""
    return [(pymupdf.Rect(w[:4]), w[4]) for w in page.get_text("words")]


def words_in(words, area, how="center"):
    """Words inside an area ('center' = middle of word inside, 'touch' = any overlap)."""
    found = []
    for rect, word in words:
        if how == "center":
            point = pymupdf.Point((rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2)
            hit = area.contains(point)
        else:
            hit = rect.intersects(area)
        if hit:
            found.append(word)
    return " ".join(found)


def marks_from_annotations(page, words, number):
    """Highlights, underlines, circles and pen marks added with a PDF app."""
    marks = []
    for annot in page.annots() or []:
        kind = ANNOT_KINDS.get(annot.type[1], annot.type[1].lower())
        note = (annot.info.get("content") or "").strip()
        if kind == "note":
            text = ""
        elif annot.type[1] in ("Highlight", "Underline", "Squiggly", "StrikeOut"):
            vertices = annot.vertices or []
            quads = [pymupdf.Quad(vertices[i:i + 4]).rect for i in range(0, len(vertices) - 3, 4)]
            text = " ".join(words_in(words, q) for q in quads)
        else:
            area = annot.rect + (-2, -2, 2, 2)
            text = words_in(words, area, "touch" if kind == "hand-drawn mark" else "center")
        if text.strip() or note:
            marks.append({"page": number, "kind": kind, "text": text.strip(), "note": note})
    return marks


def marks_from_drawings(page, words, number):
    """Highlights and underlines that are part of the page itself (not separate notes)."""
    marks = []
    page_area = page.rect.width * page.rect.height
    highlights, underlines = [], []
    for drawing in page.get_drawings():
        fill = to_rgb(drawing.get("fill"))
        rect = drawing["rect"]
        if fill and is_colored(fill) and rect.height < 40 and rect.width * rect.height < 0.3 * page_area:
            highlights.append((rect, fill))
        stroke = to_rgb(drawing.get("color"))
        if stroke and is_colored(stroke):
            for item in drawing["items"]:
                if item[0] == "l" and abs(item[1].y - item[2].y) < 1.5 and abs(item[1].x - item[2].x) > 10:
                    underlines.append((item[1], item[2], stroke))
    if len(highlights) <= MAX_MARKS_PER_PAGE:
        for rect, fill in highlights:
            text = words_in(words, rect)
            if text:
                marks.append({"page": number, "kind": f"highlight ({color_name(fill)})",
                              "text": text, "note": ""})
    if len(underlines) <= MAX_MARKS_PER_PAGE:
        for start, end, stroke in underlines:
            y, left, right = start.y, min(start.x, end.x), max(start.x, end.x)
            area = pymupdf.Rect(left, y - 14, right, y + 1)
            text = " ".join(
                word for rect, word in words
                if abs(rect.y1 - y) < 5 and rect.x0 >= left - 2 and rect.x1 <= right + 2
            )
            if text:
                marks.append({"page": number, "kind": f"underline ({color_name(stroke)})",
                              "text": text, "note": ""})
    return marks


def marks_from_colored_text(page, number):
    """Text written in a color other than black or gray, such as red."""
    marks = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            run, run_color = [], None
            for span in line["spans"] + [None]:      # None = end of line
                rgb = to_rgb(span["color"]) if span else None
                name = color_name(rgb) if rgb and is_colored(rgb) and span["text"].strip() else None
                if name != run_color and run:
                    marks.append({"page": number, "kind": f"{run_color} text",
                                  "text": "".join(run).strip(), "note": ""})
                    run = []
                if name != run_color:
                    run_color = name
                if name:
                    run.append(span["text"])
    return marks


def marks_from_markdown(text):
    """Marked parts in Markdown: ==text==, <mark>, <u>, and colored text."""
    patterns = [
        (r"==(.+?)==", "highlight"),
        (r"<mark[^>]*>(.*?)</mark>", "highlight"),
        (r"<(?:u|ins)>(.*?)</(?:u|ins)>", "underline"),
    ]
    marks = []
    for pattern, kind in patterns:
        for match in re.finditer(pattern, text, re.S | re.I):
            marks.append((match.start(), kind, match.group(1)))
    for match in re.finditer(r"<span[^>]*style=\"[^\"]*?(?<![-\w])color:\s*([^;\"]+)[^\"]*\"[^>]*>(.*?)</span>",
                             text, re.S | re.I):
        marks.append((match.start(), f"{match.group(1).strip()} text", match.group(2)))
    for match in re.finditer(r"<font[^>]*color=[\"']?([^\"' >]+)[\"']?[^>]*>(.*?)</font>", text, re.S | re.I):
        marks.append((match.start(), f"{match.group(1).strip()} text", match.group(2)))
    result = []
    for position, kind, found in sorted(marks):
        line = text.count("\n", 0, position) + 1
        clean = re.sub(r"<[^>]+>", "", found).strip()
        if clean:
            result.append({"page": f"line {line}", "kind": kind, "text": clean, "note": ""})
    return result


@st.cache_data(show_spinner=False)
def find_marks(data, name):
    """All marked parts of a file, as a list of dictionaries."""
    if name.lower().endswith(".md"):
        return marks_from_markdown(data.decode("utf-8-sig", errors="replace"))
    marks = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for number, page in enumerate(doc, 1):
            words = words_of(page)
            marks += marks_from_annotations(page, words, number)
            marks += marks_from_drawings(page, words, number)
            marks += marks_from_colored_text(page, number)
    seen, unique = set(), []
    for mark in marks:                                # remove exact duplicates
        key = (mark["page"], mark["kind"], mark["text"])
        if key not in seen:
            seen.add(key)
            unique.append(mark)
    return unique


def add_marks(material, marks):
    """Add the list of marked parts to the text that goes to Gemini."""
    lines = []
    for mark in marks[:MAX_MARKS]:
        line = f"- (page {mark['page']}, {mark['kind']}) {mark['text'][:300]}"
        if mark["note"]:
            line += f" [comment: {mark['note'][:200]}]"
        lines.append(line)
    return (
        f"{material}\n\n--- MARKED PARTS ---\n"
        "The student marked the parts listed below (highlighted, underlined, circled or in "
        "colored text). Give them extra attention: make sure they appear in the summary, and "
        "base about half of the quiz questions on them. Parts marked 'crossed out' were struck "
        "through by the student, so do not emphasize those.\n" + "\n".join(lines)
    )


# ===== Explanations shown on the page =====
FOCUS_HELP = (
    "Adds the list of marked parts to the request, so the summary includes them and about "
    "half of the quiz questions are based on them. Crossed-out text is not emphasized."
)
IMAGES_HELP = (
    "Sends the PDF itself to Gemini, so it can also see how the pages look. This is slower "
    "and uses more of your free quota, but helps with scanned pages and marks drawn on top "
    "of the page, such as circles from a flattened export. PDFs over 15 MB can't use it."
)
LIMITS_TEXT = """
**What is detected**
- **PDF marks added in PDF apps:** highlights, underlines, wavy underlines, crossed-out text, circles, boxes, pen marks and your comments
- **Marks that are part of the page itself:** colored highlights and underlines
- **Fonts:** colored text, such as red
- **Markdown:** `==text==`, `<mark>`, `<u>` and colored `<span>` or `<font>` text

**Limitations**
- Black or gray drawn underlines are ignored, to avoid mistaking table lines for underlines.
- Colored slide designs, banners and blue links can appear as marks, so check the table.
- Circles from a flattened export are found only with the page-image option.
- If your PDF app saves marks as pictures instead of real PDF marks, the table may be empty.
- The result is automatic and may be incomplete, so it's worth a quick check.
"""
