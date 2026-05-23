import argparse
from pathlib import Path

from paper2kindle.cleaner import clean_text
from paper2kindle.converter import md_to_epub
from paper2kindle.extractor import extract_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a paper-format PDF to clean Markdown (and optionally EPUB).")
    parser.add_argument("pdf", type=Path, help="Path to the input PDF file")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output directory (default: same as input)")
    parser.add_argument("--model", "-m", default="llama3", help="Ollama model to use (default: llama3)")
    parser.add_argument("--ollama-host", default=None, help="Ollama server URL (default: OLLAMA_HOST env var or http://localhost:11434)")
    parser.add_argument("--to-epub", action="store_true", help="Also generate an EPUB file")
    parser.add_argument("--ocr-dpi", type=int, default=300, help="DPI for OCR rendering (default: 300)")
    args = parser.parse_args()

    if not args.pdf.is_file():
        raise FileNotFoundError(f"PDF not found: {args.pdf}")

    out_dir = args.output or args.pdf.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    stem = args.pdf.stem
    md_path = out_dir / f"{stem}.md"
    epub_path = out_dir / f"{stem}.epub"

    print(f"📄 Extracting text from {args.pdf.name} ...")
    pages = extract_text(args.pdf, ocr_dpi=args.ocr_dpi)
    raw_text = "\n\n".join(pages)

    print(f"🧹 Cleaning with {args.model} ...")
    cleaned = clean_text(raw_text, model=args.model, host=args.ollama_host)

    md_path.write_text(cleaned, encoding="utf-8")
    print(f"✅ Markdown saved to {md_path}")

    if args.to_epub:
        print("📖 Converting to EPUB ...")
        md_to_epub(md_path, epub_path, title=stem)
        print(f"✅ EPUB saved to {epub_path}")


if __name__ == "__main__":
    main()
