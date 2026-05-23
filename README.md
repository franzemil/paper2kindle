# paper2kindle

Convert paper-format PDFs to clean Markdown / EPUB using OCR + LLM.

## Usage

### Local

```bash
pip install .
python main.py paper.pdf                         # → paper.md
python main.py paper.pdf --to-epub                # → paper.md + paper.epub
python main.py paper.pdf --model mistral          # custom model
python main.py paper.pdf --ollama-host http://host:11434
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
