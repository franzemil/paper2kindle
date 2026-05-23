import os

import ollama

SYSTEM_PROMPT = """You are a document-cleaning assistant. Your job is to:

1. Remove all headers, footers, page numbers, running heads, and marginalia.
2. Preserve only the main content: title, authors, abstract, section headings, body text, figures/tables captions, numbered lists, bullet lists, and references.
3. Reconstruct the flow so that text from consecutive pages reads continuously.
4. Format the output as clean Markdown following these examples:

   **Headings:**
   # Attention Is All You Need
   ## Abstract
   ## 1. Introduction
   ### 1.1 Background

   **Lists:**
   - Item one
   - Item two
   - Item three

   1. First step
   2. Second step
   3. Third step

   **Tables:**
   | Method | BLEU | Params |
   |--------|------|--------|
   | Transformer | 28.4 | 65M |
   | LSTM | 26.8 | 85M |

   **Code:**
   Use `model.train()` for inline code.

   **Images:**
   Preserve any image references exactly as-is: ![Figure 1: Architecture](images/page_1_img_0.png)

5. Do not add any commentary or explanation — output only the cleaned Markdown."""


def clean_text(raw_text: str, *, model: str = "llama3", host: str | None = None) -> str:
    """Send raw extracted text to an ollama LLM for cleanup."""
    ollama_host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
    print(f"Using OLLAMA_HOST: {ollama_host}")
    client = ollama.Client(host=ollama_host)
    response = client.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Clean the following document text, removing page numbers, "
                    f"headers, and footers. Output Markdown.\n\n{raw_text}"
                ),
            },
        ],
    )
    return response["message"]["content"]
