"""Load markdown files and split them into heading-aware chunks."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    heading: str
    text: str


def load_documents(data_dir: str | Path) -> list[tuple[str, str]]:
    """Return (source_name, text) for every .md file, sorted for stable chunk ids."""
    root = Path(data_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"data directory not found: {root}")
    return [(p.name, p.read_text(encoding="utf-8")) for p in sorted(root.glob("*.md"))]


def _split_long(words: list[str], max_words: int, overlap: int) -> list[str]:
    step = max(1, max_words - overlap)
    return [" ".join(words[i : i + max_words]) for i in range(0, len(words), step)]


def chunk_markdown(source: str, text: str, max_words: int = 90, overlap: int = 15) -> list[Chunk]:
    """Split on headings, then pack paragraphs up to max_words.

    A paragraph longer than max_words is split into overlapping windows so no
    single chunk grows past the limit.
    """
    sections: list[tuple[str, list[str]]] = []
    heading = source
    paragraphs: list[str] = []
    buf: list[str] = []

    def flush_paragraph() -> None:
        if buf:
            paragraphs.append(" ".join(buf).strip())
            buf.clear()

    def flush_section() -> None:
        flush_paragraph()
        if paragraphs:
            sections.append((heading, paragraphs.copy()))
            paragraphs.clear()

    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if m:
            flush_section()
            heading = m.group(2)
        elif not line.strip():
            flush_paragraph()
        else:
            buf.append(line.strip())
    flush_section()

    chunks: list[Chunk] = []
    n = 0
    for head, paras in sections:
        current: list[str] = []
        count = 0

        def emit() -> None:
            nonlocal n, current, count
            if current:
                chunks.append(Chunk(f"{source}#{n}", source, head, " ".join(current)))
                n += 1
                current, count = [], 0

        for para in paras:
            words = para.split()
            if len(words) > max_words:
                emit()
                for piece in _split_long(words, max_words, overlap):
                    current, count = [piece], len(piece.split())
                    emit()
                continue
            if count + len(words) > max_words:
                emit()
            current.append(para)
            count += len(words)
        emit()
    return chunks


def build_chunks(data_dir: str | Path, max_words: int = 90, overlap: int = 15) -> list[Chunk]:
    out: list[Chunk] = []
    for source, text in load_documents(data_dir):
        out.extend(chunk_markdown(source, text, max_words, overlap))
    return out
