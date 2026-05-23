from pathlib import Path

from ebooklib import epub


def md_to_epub(md_path: str | Path, epub_path: str | Path, *, title: str = "Document") -> Path:
    """Convert a Markdown file to EPUB using ebooklib."""
    md_path = Path(md_path)
    epub_path = Path(epub_path)

    text = md_path.read_text(encoding="utf-8")

    book = epub.EpubBook()
    book.set_identifier(str(hash(text)))
    book.set_title(title)
    book.set_language("en")

    chapter = epub.EpubHtml(title=title, file_name="content.xhtml", lang="en")
    chapter.content = _md_to_html(text)

    book.add_item(chapter)
    book.toc = [epub.Link("content.xhtml", title, "content")]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    spine = ["nav", chapter]
    book.spine = spine

    epub.write_epub(str(epub_path), book)
    return epub_path


def _md_to_html(md: str) -> str:
    """Minimal Markdown → HTML conversion (supports headings, paragraphs, lists, code)."""
    import re

    lines = md.split("\n")
    html_parts: list[str] = []
    in_code_block = False
    code_buffer: list[str] = []

    for line in lines:
        if line.startswith("```"):
            if in_code_block:
                html_parts.append(f"<pre><code>{''.join(code_buffer)}</code></pre>")
                code_buffer = []
                in_code_block = False
            else:
                in_code_block = True
            continue

        if in_code_block:
            code_buffer.append(line + "\n")
            continue

        stripped = line.strip()

        if not stripped:
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            level = len(heading_match.group(1))
            html_parts.append(f"<h{level}>{heading_match.group(2)}</h{level}>")
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            if not (html_parts and html_parts[-1].startswith("<ul>")):
                html_parts.append("<ul>")
            html_parts.append(f"<li>{stripped[2:]}</li>")
            continue

        if html_parts and html_parts[-1].startswith("<ul>"):
            html_parts.append("</ul>")

        html_parts.append(f"<p>{stripped}</p>")

    if html_parts and html_parts[-1].startswith("<ul>"):
        html_parts.append("</ul>")

    return "\n".join(html_parts)
