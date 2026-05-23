from pathlib import Path

import fitz
import pytesseract
from pdf2image import convert_from_path
from PIL import Image


def extract_text(pdf_path: str | Path, *, ocr_dpi: int = 300) -> list[str]:
    """Extract text from a PDF, page by page.

    For each page, native text is attempted first via PyMuPDF.
    If that yields little content (<100 chars), the page is rendered
    and OCR'd with Tesseract.
    """
    pdf_path = Path(pdf_path)
    pages: list[str] = []

    doc = fitz.open(str(pdf_path))

    for i, page in enumerate(doc):
        native_text = page.get_text().strip()

        if len(native_text) < 100:
            images = convert_from_path(
                str(pdf_path), first_page=i + 1, last_page=i + 1, dpi=ocr_dpi
            )
            if images:
                native_text = pytesseract.image_to_string(images[0])

        pages.append(native_text.strip())

    doc.close()
    return pages
