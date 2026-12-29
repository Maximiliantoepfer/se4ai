import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pdfplumber.page import Page
from pdfplumber.utils.exceptions import MalformedPDFException, PdfminerException


@dataclass
class TextBlock:
    text: str
    bounding_box: list[float]  # [x0, top, x1, bottom] in PDF points
    kind: str = "text"

    def contains(self, x: float, y: float) -> bool:
        left, top, right, bottom = self.bounding_box
        return left <= x <= right and top <= y <= bottom


def parse_pdf(path: Path) -> list[list[TextBlock]]:
    pages = []
    margins = defaultdict(list)
    try:
        with pdfplumber.open(path, laparams={}) as pdf:
            for page in pdf.pages:
                blocks = _text_blocks(page)
                pages.append(blocks)
                for block in blocks:
                    _, top, _, bottom = block.bounding_box
                    if bottom < page.height * 0.08 or top > page.height * 0.92:
                        margins[block.text].append(block)
                page.close()
    except (MalformedPDFException, PdfminerException):
        return []

    # Keep running headers, footers and page numbers available as source anchors.
    for text, blocks in margins.items():
        if len(blocks) > 1 or text.isdigit():
            for block in blocks:
                block.kind = "margin"
    return pages


def _text_blocks(page: Page) -> list[TextBlock]:
    blocks = []
    visuals = _visual_blocks(page)
    sizes = Counter(round(c["size"]) for c in page.chars if c["text"].strip())
    body_size = max(sizes, key=sizes.get, default=0)
    for box in page.objects.get("textboxhorizontal", []):
        text = box["text"].strip()
        if not text:
            continue
        x = (box["x0"] + box["x1"]) / 2
        y = (box["top"] + box["bottom"]) / 2
        bounds = [box["x0"], box["top"], box["x1"], box["bottom"]]
        visual = next((v for v in visuals if v.contains(x, y)), None)
        if visual and visual.kind == "table":
            continue  # Already included in the table rows.
        chars = page.within_bbox(tuple(bounds), strict=False).chars
        kind = "text" if visual else _kind(text, chars, body_size)
        blocks.append(TextBlock(text, bounds, kind))

    # Preserve the parser's reading order, including multi-column text.
    for visual in visuals:
        middle = (visual.bounding_box[1] + visual.bounding_box[3]) / 2
        index = next((i for i, b in enumerate(blocks) if b.bounding_box[1] > middle), len(blocks))
        blocks.insert(index, visual)
    return blocks


def _visual_blocks(page: Page) -> list[TextBlock]:
    blocks = []
    for table in page.find_tables():
        rows = table.extract()
        if len(rows) < 2 or len(rows[0]) < 2 or not any(cell for row in rows for cell in row):
            continue
        lines = [" | ".join((cell or "").replace("\n", " ") for cell in row) for row in rows]
        blocks.append(TextBlock("\n".join(lines), list(table.bbox), "table"))

    min_area = 0.02 * page.width * page.height
    for image in page.images:
        if image.get("tag") == "Artifact" or image["width"] * image["height"] < min_area:
            continue
        bounds = [
            max(0, image["x0"]), max(0, image["top"]),
            min(page.width, image["x1"]), min(page.height, image["bottom"]),
        ]
        blocks.append(TextBlock(f"[Abbildung auf Seite {page.page_number}]", bounds, "figure"))
    return blocks


def _kind(text: str, chars: list[dict], body_size: int) -> str:
    if re.match(r"^(?:[•▪◦‣*−–—-]|\[\d+\]|\(?\d+\)|[a-zA-Z][.)])\s+", text):
        return "list"
    if re.match(r"^(?:Abb\.|Abbildung|Fig\.|Figure|Tab\.|Tabelle|Table)\s*\d", text, re.I):
        return "caption"
    styles = Counter((round(c["size"]), c["fontname"]) for c in chars if c["text"].isalpha())
    if styles and len(text) <= 150:
        size, _ = max(styles, key=styles.get)
        all_bold = all("bold" in font.lower() for _, font in styles)
        numbered = re.match(r"^\d{1,2}(?:\.\d+)*\s+[^\W\d_]", text)
        if numbered and not re.search(r"[.!?]\s+\S", text):
            return "heading"
        if size > body_size * 1.15 or (all_bold and size >= body_size):
            return "heading"
    return "list" if re.match(r"^\d+\.\s+", text) else "text"
