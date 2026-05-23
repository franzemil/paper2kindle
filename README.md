# paper2kindle

Convert paper-format PDFs to clean Markdown / EPUB using OCR + LLM.

## Pipeline

Three modes:

| Mode | Pipeline | Best for |
|---|---|---|
| **Text** (default) | PDF → PyMuPDF text extraction (+ Tesseract OCR fallback) → LLM cleaning → Markdown/EPUB | Clean digital PDFs |
| **Vision** (`--vision`) | PDF → page renders → vision LLM → Markdown/EPUB | Scanned docs, complex layouts, figures |
| **Hybrid** (`--hybrid`) | PDF → extract text + page renders → vision LLM (layout from image, text from extraction) → Markdown/EPUB | **Highest quality** — combines accurate text with correct layout |

## Usage

### Local

```bash
pip install .
python main.py paper.pdf                         # → paper.md
python main.py paper.pdf --to-epub                # → paper.md + paper.epub
python main.py paper.pdf --model qwen3:8b         # custom model
python main.py paper.pdf --ollama-host http://host:11434
```

**Vision mode** (layout-aware, may hallucinate text):
```bash
python main.py paper.pdf --vision --model llava
python main.py paper.pdf --vision --model llama3.2-vision:11b
```

**Hybrid mode** (layout from vision + accurate text from extraction — best quality):
```bash
python main.py paper.pdf --hybrid --model llava
python main.py paper.pdf --hybrid --model llama3.2-vision:11b --to-epub
```

System dependencies: `tesseract-ocr`, `poppler-utils`

### Docker

Build and run with a local ollama server:

```bash
docker build -t paper2kindle .
docker run --rm \
  -v $(pwd):/data \
  -e OLLAMA_HOST=http://host.docker.internal:11434 \
  paper2kindle /data/paper.pdf --to-epub
```

### Docker Compose (runs ollama automatically)

```bash
# Start ollama (pull a model first)
docker compose up -d ollama
docker compose exec ollama ollama pull llama3

# Run the converter
docker compose run --rm paper2kindle /data/paper.pdf --to-epub
```

Place PDF files in `./data/` — it is mounted at `/data` inside the container.

## Recommended Ollama Models

### Text mode (text extraction + LLM cleaning)

| Model | Pull command | Notes |
|---|---|---|
| `llama3.2` | `ollama pull llama3.2` | Best all-around, 8B |
| `qwen3:8b` | `ollama pull qwen3:8b` | Strong instruction following |
| `mistral` | `ollama pull mistral` | Fast, good quality |

### Vision mode (renders pages as images)

| Model | Pull command | VRAM | Quality |
|---|---|---|---|
| `llava` | `ollama pull llava` | ~6 GB | Good, fast |
| `llama3.2-vision:11b` | `ollama pull llama3.2-vision:11b` | ~8 GB | **Best quality** for documents |
| `qwen2.5-vl:7b` | `ollama pull qwen2.5-vl:7b` | ~6 GB | Excellent OCR |
| `gemma3:12b` | `ollama pull gemma3:12b` | ~10 GB | Great multimodal |
