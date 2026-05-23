# paper2kindle

**Single-file CLI** at `main.py` — no test/lint/typecheck infrastructure exists.

## Setup

- Requires **Python ≥3.12** (enforced by `.python-version` + `pyproject.toml`)
- **System deps** (not installed by pip): `tesseract-ocr`, `poppler-utils`
- `pip install -e .` installs: `pymupdf`, `pdf2image`, `pytesseract`, `Pillow`, `ollama`, `ebooklib`

## Architecture

Three internal modules in `paper2kindle/`, each exporting a single public function:

| Module | Function | Purpose |
|---|---|---|
| `extractor.py` | `extract_text(pdf_path, *, ocr_dpi=300) → list[str]` | Per-page: try PyMuPDF native text; <100 chars → OCR fallback via pdf2image + pytesseract |
| `cleaner.py` | `clean_text(raw_text, *, model="llama3", host=None) → str` | Sends text to ollama LLM; strips headers/footers/page numbers, returns Markdown |
| `converter.py` | `md_to_epub(md_path, epub_path, *, title="Document")` | Converts MD to EPUB via ebooklib (uses a **minimal custom** `_md_to_html`, not a full library) |

## Ollama connection

Host resolution order: `--ollama-host` CLI flag > `OLLAMA_HOST` env var > `http://localhost:11434`.

## Docker

- **Root `Dockerfile`** — production image with `ENTRYPOINT ["python", "main.py"]`. Usage: `docker run paper2kindle /data/paper.pdf`
- **`.devcontainer/Dockerfile`** — dev image, no ENTRYPOINT, adds `curl` + ollama CLI
- **`.devcontainer/devcontainer.json`** — sets `OLLAMA_HOST=http://host.docker.internal:11434`, mounts `./data/ → /data`, runs `pip install -e .` post-create
- **`docker-compose.yml`** — `ollama` service (always on) + `paper2kindle` service (profile: `manual`, must be run with `docker compose run --rm`)
- Place PDFs in `./data/` (mounted at `/data` in Docker contexts)

## CLI flags

```bash
python main.py <pdf> [--output dir] [--model model] [--ollama-host url] [--to-epub] [--ocr-dpi 300]
```
