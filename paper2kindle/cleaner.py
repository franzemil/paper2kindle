import os

import ollama


SYSTEM_PROMPT = """You are a document-cleaning assistant. Your job is to:

1. Remove all headers, footers, page numbers, running heads, and marginalia.
2. Preserve only the main content: title, authors, abstract, section headings, body text, figures/tables captions, and references.
3. Reconstruct the flow so that text from consecutive pages reads continuously.
4. Output the result as clean Markdown using proper heading levels (#, ##, etc.).
5. Do not add any commentary or explanation — output only the cleaned Markdown."""


def clean_text(raw_text: str, *, model: str = "llama3", host: str | None = None) -> str:
    """Send raw extracted text to an ollama LLM for cleanup."""
    client = ollama.Client(host=host or os.getenv("OLLAMA_HOST", "http://localhost:11434"))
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
