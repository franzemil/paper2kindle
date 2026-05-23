import argparse
import base64
import io
import os
import re
from pathlib import Path

import fitz
import ollama
from pdf2image import convert_from_path

from paper2kindle.cleaner import clean_text
from paper2kindle.converter import md_to_epub
from paper2kindle.extractor import extract_images, extract_text

VISION_PROMPT = """Convert this academic paper page to clean Markdown. Follow these rules:
- Use # for the title, ## for sections, ### for subsections, etc.
- Use - for bullet lists, 1. for numbered lists.
- Format tables with pipe syntax: | col1 | col2 | and a separator row |---|---|.
- Preserve all text, captions, and footnotes exactly.
- Keep mathematical notation as plain text.
- Output only the Markdown, no commentary."""

HYBRID_PROMPT = """Below is the text extracted from this academic paper page, followed by the page image.

Use the image to understand the layout: identify headings, sub-headings, bullet lists, numbered lists, tables, figure captions, and body paragraphs. Then format the EXTRACTED TEXT as clean Markdown using that layout structure.

IMPORTANT:
- Do NOT OCR from the image — use the provided text for content accuracy.
- Use # for the title, ## for sections, ### for subsections, etc.
- Use - for bullet lists, 1. for numbered lists.
- Format tables with pipe syntax: | col1 | col2 | and a separator row |---|---|.
- Output only the Markdown, no commentary."""


def _page_to_base64(pdf_path: Path, page_num: int, dpi: int) -> str:
    images = convert_from_path(
        str(pdf_path), first_page=page_num, last_page=page_num, dpi=dpi
    )
    if not images:
        raise ValueError(f"Failed to render page {page_num}")
    buf = io.BytesIO()
    images[0].save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _process_with_vision(pdf_path: Path, model: str, host: str, dpi: int) -> str:
    client = ollama.Client(host=host)
    num_pages = len(list(fitz.open(str(pdf_path))))
    md_pages: list[str] = []

    for i in range(num_pages):
        print(f"  👁️  Page {i + 1}/{num_pages}")
        b64 = _page_to_base64(pdf_path, i + 1, dpi)
        resp = client.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": VISION_PROMPT,
                    "images": [b64],
                }
            ],
        )
        md_pages.append(resp["message"]["content"].strip())

    return "\n\n".join(md_pages)


def _process_hybrid(pdf_path: Path, model: str, host: str, dpi: int) -> str:
    from paper2kindle.extractor import extract_text

    client = ollama.Client(host=host)
    num_pages = len(list(fitz.open(str(pdf_path))))
    md_pages: list[str] = []
    page_texts = extract_text(pdf_path, ocr_dpi=dpi)

    for i in range(num_pages):
        print(f"  🔀 Page {i + 1}/{num_pages}")
        b64 = _page_to_base64(pdf_path, i + 1, dpi)
        content = f"{HYBRID_PROMPT}\n\nExtracted text:\n{page_texts[i]}"
        resp = client.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": content,
                    "images": [b64],
                }
            ],
        )
        md_pages.append(resp["message"]["content"].strip())

    return "\n\n".join(md_pages)


def _sanitize_text(text: str) -> str:
    chars = {
        "\u2020": "*",  # †
        "\u2021": "*",  # ‡
        "\u2022": "-",  # •
        "\u2013": "-",  # –
        "\u2014": "--",  # —
        "\u2026": "...",  # …
        "\u00a0": " ",  # non-breaking space
        "\u2018": "'",  # '
        "\u2019": "'",  # '
        "\u201c": '"',  # "
        "\u201d": '"',  # "
    }
    for old, new in chars.items():
        text = text.replace(old, new)
    return text


def _match_images_to_figures(cleaned: str, page_images: list[list[str]]) -> str:
    all_images = [img for imgs in page_images for img in imgs]
    if not all_images:
        return cleaned

    figure_re = re.compile(
        r"^(\**?\s*(?:Fig(?:ure)?|Figure)\s*\d+[\.:])",
        re.MULTILINE | re.IGNORECASE,
    )

    lines = cleaned.split("\n")
    out: list[str] = []
    img_idx = 0

    for line in lines:
        out.append(line)
        if figure_re.match(line.strip()):
            if img_idx < len(all_images):
                out.append(f"![{line.strip()}]({all_images[img_idx]})")
                img_idx += 1

    for i in range(img_idx, len(all_images)):
        out.append(f"![]({all_images[i]})")

    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a paper-format PDF to clean Markdown (and optionally EPUB)."
    )
    parser.add_argument("pdf", type=Path, help="Path to the input PDF file")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Output directory (default: same as input)",
    )
    parser.add_argument(
        "--model", "-m", default="llama3", help="Ollama model to use (default: llama3)"
    )
    parser.add_argument(
        "--ollama-host",
        default=None,
        help="Ollama server URL (default: OLLAMA_HOST env var or http://localhost:11434)",
    )
    parser.add_argument(
        "--vision",
        action="store_true",
        help="Use a vision model (e.g. llava) on rendered page images instead of text extraction + LLM cleaning",
    )
    parser.add_argument(
        "--hybrid",
        action="store_true",
        help="Combine vision layout understanding with accurate extracted text (best quality)",
    )
    parser.add_argument(
        "--to-epub", action="store_true", help="Also generate an EPUB file"
    )
    parser.add_argument(
        "--ocr-dpi", type=int, default=300, help="DPI for OCR rendering (default: 300)"
    )
    args = parser.parse_args()

    if not args.pdf.is_file():
        raise FileNotFoundError(f"PDF not found: {args.pdf}")

    out_dir = args.output or args.pdf.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    stem = args.pdf.stem
    md_path = out_dir / f"{stem}.md"
    epub_path = out_dir / f"{stem}.epub"

    page_images = extract_images(args.pdf, out_dir, ocr_dpi=args.ocr_dpi)

    host = args.ollama_host or os.getenv("OLLAMA_HOST", "http://localhost:11434")

    if args.hybrid:
        print(f"🔀 Hybrid mode: vision layout + extracted text via {args.model} ...")
        cleaned = _process_hybrid(args.pdf, args.model, host, args.ocr_dpi)
    elif args.vision:
        print(f"👁️  Vision mode with {args.model} ...")
        cleaned = _process_with_vision(args.pdf, args.model, host, args.ocr_dpi)
    else:
        print(f"📄 Extracting text from {args.pdf.name} ...")
        pages = extract_text(args.pdf, ocr_dpi=args.ocr_dpi)
        raw_text = "\n\n".join(pages)

        print(f"🧹 Cleaning with {args.model} ...")
        cleaned = clean_text(raw_text, model=args.model, host=host)

    cleaned = _sanitize_text(cleaned)
    cleaned = _match_images_to_figures(cleaned, page_images)

    md_path.write_text(cleaned, encoding="utf-8")
    print(f"✅ Markdown saved to {md_path}")

    if args.to_epub:
        print("📖 Converting to EPUB ...")
        md_to_epub(md_path, epub_path, title=stem)
        print(f"✅ EPUB saved to {epub_path}")


if __name__ == "__main__":
    main()
