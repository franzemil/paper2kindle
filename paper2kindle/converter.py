import re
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

    image_map = _collect_images(text, md_path.parent)
    for img in image_map.values():
        book.add_item(img)

    html = _md_to_html(text)
    html = _rewrite_image_paths(html, image_map)

    chapter = epub.EpubHtml(title=title, file_name="content.xhtml", lang="en")
    chapter.content = html

    book.add_item(chapter)
    book.toc = [epub.Link("content.xhtml", title, "content")]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    spine = ["nav", chapter]
    book.spine = spine

    epub.write_epub(str(epub_path), book)
    return epub_path


def _collect_images(md: str, base_dir: Path) -> dict[str, epub.EpubImage]:
    images: dict[str, epub.EpubImage] = {}
    for alt, src in re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', md):
        if src in images:
            continue
        img_path = Path(src)
        if not img_path.is_absolute():
            img_path = base_dir / img_path
        if not img_path.exists():
            continue
        uid = f"img_{len(images)}"
        ext = img_path.suffix.lower()
        media_type = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".svg": "image/svg+xml",
            ".webp": "image/webp",
        }.get(ext, "image/png")
        item = epub.EpubImage()
        item.file_name = f"images/{uid}{ext}"
        item.media_type = media_type
        item.content = img_path.read_bytes()
        images[src] = item
    return images


def _rewrite_image_paths(html: str, image_map: dict[str, epub.EpubImage]) -> str:
    def _replace(m: re.Match[str]) -> str:
        item = image_map.get(m.group(1))
        if item:
            return f'<img src="{item.file_name}" alt="{m.group(2)}"/>'
        return m.group(0)
    return re.sub(r'<img\s+[^>]*src="([^"]*)"[^>]*alt="([^"]*)"[^>]*/>', _replace, html)


def _md_to_html(md: str) -> str:
    """Minimal Markdown → HTML conversion (supports headings, paragraphs, lists, code, images, tables)."""
    lines = md.split("\n")
    html_parts: list[str] = []
    in_code_block = False
    code_buffer: list[str] = []
    in_table = False
    table_rows: list[str] = []

    def _close_table() -> None:
        nonlocal in_table, table_rows
        if in_table:
            html_parts.append("<table>")
            for row in table_rows:
                cells = [c.strip() for c in row.strip("|").split("|")]
                html_parts.append(f"<tr>{''.join(f'<td>{c}</td>' for c in cells)}</tr>")
            html_parts.append("</table>")
            in_table = False
            table_rows = []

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
            _close_table()
            continue

        if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") > 1:
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(stripped)
            continue
        else:
            _close_table()

        img_match = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', line)
        if img_match:
            html_parts.append(f'<img src="{img_match.group(2)}" alt="{img_match.group(1)}"/>')
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            level = len(heading_match.group(1))
            html_parts.append(f"<h{level}>{heading_match.group(2)}</h{level}>")
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            _close_table()
            if not (html_parts and html_parts[-1].startswith("<ul>")):
                html_parts.append("<ul>")
            html_parts.append(f"<li>{stripped[2:]}</li>")
            continue

        if html_parts and html_parts[-1].startswith("<ul>"):
            html_parts.append("</ul>")

        html_parts.append(f"<p>{stripped}</p>")

    _close_table()

    if html_parts and html_parts[-1].startswith("<ul>"):
        html_parts.append("</ul>")

    return "\n".join(html_parts)
