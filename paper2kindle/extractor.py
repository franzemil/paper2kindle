from pathlib import Path

import fitz
import pytesseract
from pdf2image import convert_from_path
from PIL import Image


def _page_images(
    page: fitz.Page, doc: fitz.Document, page_num: int, output_dir: Path
) -> list[str]:
    """Extract embedded images from a page and save them. Returns list of saved filenames."""
    saved: list[str] = []
    img_dir = output_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    for img_idx, img_info in enumerate(page.get_images(full=True)):
        xref = img_info[0]
        base_image = doc.extract_image(xref)
        if not base_image:
            continue
        ext = base_image["ext"]
        filename = f"page_{page_num + 1}_img_{img_idx}.{ext}"
        (img_dir / filename).write_bytes(base_image["image"])
        saved.append(f"images/{filename}")

    return saved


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


def extract_images(
    pdf_path: str | Path, output_dir: str | Path, *, ocr_dpi: int = 300
) -> list[list[str]]:
    """Extract images from each page of a PDF and save them.

    Returns a list of lists, where outer index is page number and inner list
    contains relative paths to saved images for that page.
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)

    doc = fitz.open(str(pdf_path))
    all_images: list[list[str]] = []

    for i, page in enumerate(doc):
        page_images = _page_images(page, doc, i, output_dir)
        all_images.append(page_images)

    doc.close()
    return all_images
