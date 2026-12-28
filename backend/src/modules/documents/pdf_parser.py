from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pdfplumber.page import Page
from pdfplumber.utils.exceptions import MalformedPDFException, PdfminerException


@dataclass
class TextBlock:
    text: str
    bounding_box: list[float]  # [x0, top, x1, bottom] in PDF points


def parse_pdf(path: Path) -> list[list[TextBlock]]:
    pages = []
    try:
        with pdfplumber.open(path, laparams={}) as pdf:
            for page in pdf.pages:
                pages.append(_text_blocks(page))
                page.close()
    except (MalformedPDFException, PdfminerException):
        return []
    return pages


def _text_blocks(page: Page) -> list[TextBlock]:
    blocks = []
    for box in page.objects.get("textboxhorizontal", []):
        text = box["text"].strip()
        if text:
            bounds = [box["x0"], box["top"], box["x1"], box["bottom"]]
            blocks.append(TextBlock(text, bounds))
    return blocks
