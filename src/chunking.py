"""Chunking strategies for Markdown technical documents.

Two strategies are provided:

* :class:`FixedSizeChunker` — fixed-size token windows with configurable
  overlap, tokenized with ``tiktoken``.
* :class:`StructureAwareChunker` — splits on Markdown headers while keeping
  fenced code blocks intact inside their parent section.

Both emit :class:`DocumentChunk` records carrying the header hierarchy and
line numbers in ``metadata`` so downstream evaluation can map chunks back to
source sections.
"""

from __future__ import annotations

import re

import tiktoken
from pydantic import BaseModel, Field

_HEADER_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
# Fences may be indented (list items / admonitions) and may carry mkdocs-style
# info strings such as ```python {group="x"} — any leading ``` toggles state.
_FENCE_RE = re.compile(r"^\s*```")
_ENCODING = "cl100k_base"


class DocumentChunk(BaseModel):
    """A retrievable unit of text with provenance metadata.

    ``metadata`` keys:
      * ``header_path``: list[str] — ancestor header titles, deepest last.
      * ``start_line`` / ``end_line``: 1-based line span in ``parent_doc``.
      * ``strategy``: which chunker produced this chunk.
      * ``n_tokens``: ``cl100k_base`` token count of ``content``.
    """

    chunk_id: str
    content: str
    metadata: dict = Field(default_factory=dict)
    parent_doc: str


def header_events(text: str) -> list[tuple[int, int, str]]:
    """Return ``(line_index, level, title)`` for every real Markdown header.

    Headers inside fenced code blocks are ignored so that doctest comments,
    commented code, or markdown examples inside fences are never mistaken for
    document structure.
    """
    events: list[tuple[int, int, str]] = []
    in_fence = False
    for i, line in enumerate(text.splitlines()):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADER_RE.match(line)
        if m:
            events.append((i, len(m.group(1)), m.group(2).strip()))
    return events


def _path_at(events: list[tuple[int, int, str]], line_idx: int) -> list[str]:
    """Header path in force at 0-based ``line_idx`` (empty list if none)."""
    stack: list[tuple[int, str]] = []
    for eline, level, title in events:
        if eline > line_idx:
            break
        stack = [(lvl, t) for lvl, t in stack if lvl < level]
        stack.append((level, title))
    return [t for _, t in stack]


class FixedSizeChunker:
    """Split text into fixed-size token windows with overlap.

    The chunker is structure-agnostic: windows may split sentences, sections,
    or code fences at arbitrary token boundaries. Each chunk still records
    the header path in force at its starting line and its line span.

    Window edges never split a character: when a multi-token character
    (emoji, rare CJK) straddles an edge, the start moves back and the end
    moves forward to the nearest character boundary, so a window may exceed
    ``chunk_size`` (and the overlap may grow) by a few tokens there.
    """

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._enc = tiktoken.get_encoding(_ENCODING)

    def chunk(self, text: str, parent_doc: str) -> list[DocumentChunk]:
        """Split ``text`` into overlapping token windows."""
        enc = self._enc
        tokens: list[int] = []
        token_lines: list[int] = []  # token index -> 1-based source line
        for lineno, line in enumerate(text.splitlines(keepends=True), start=1):
            toks = enc.encode(line)
            tokens.extend(toks)
            token_lines.extend([lineno] * len(toks))
        if not tokens:
            return []

        # boundary[i]: token i starts a new character (not a UTF-8
        # continuation byte); boundary[len(tokens)] closes the text.
        boundary = [enc.decode_single_token_bytes(t)[0] & 0xC0 != 0x80 for t in tokens]
        boundary.append(True)

        events = header_events(text)
        step = self.chunk_size - self.chunk_overlap
        chunks: list[DocumentChunk] = []
        for n, start in enumerate(range(0, len(tokens), step)):
            s, e = start, min(start + self.chunk_size, len(tokens))
            while not boundary[s]:
                s -= 1
            while not boundary[e]:
                e += 1
            window = tokens[s:e]
            start_line = token_lines[s]
            end_line = token_lines[e - 1]
            content = enc.decode(window)
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{parent_doc}::fixed-{self.chunk_size}::{n}",
                    content=content,
                    metadata={
                        "header_path": _path_at(events, start_line - 1),
                        "start_line": start_line,
                        "end_line": end_line,
                        "strategy": f"fixed-{self.chunk_size}",
                        "n_tokens": len(enc.encode(content)),
                    },
                    parent_doc=parent_doc,
                )
            )
            if e >= len(tokens):
                break
        return chunks


class StructureAwareChunker:
    """Split documents on Markdown headers.

    Each chunk runs from one header up to the next header (or EOF), so fenced
    code blocks stay inside their parent section and are never severed. Text
    before the first header is emitted as a preamble chunk with an empty
    ``header_path``.
    """

    def chunk(self, text: str, parent_doc: str) -> list[DocumentChunk]:
        """Split ``text`` into one chunk per Markdown section."""
        enc = tiktoken.get_encoding(_ENCODING)
        lines = text.splitlines()
        events = header_events(text)
        events_by_line = {line: (lvl, t) for line, lvl, t in events}
        starts = sorted({0, *(line for line, _, _ in events)})

        chunks: list[DocumentChunk] = []
        stack: list[tuple[int, str]] = []
        for n, start in enumerate(starts):
            end = starts[n + 1] - 1 if n + 1 < len(starts) else len(lines) - 1
            content = "\n".join(lines[start : end + 1]).strip()
            if not content:
                continue
            if start in events_by_line:
                level, title = events_by_line[start]
                stack = [(lvl, t) for lvl, t in stack if lvl < level]
                stack.append((level, title))
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{parent_doc}::struct::{n}",
                    content=content,
                    metadata={
                        "header_path": [t for _, t in stack],
                        "start_line": start + 1,
                        "end_line": end + 1,
                        "strategy": "structure",
                        "n_tokens": len(enc.encode(content)),
                    },
                    parent_doc=parent_doc,
                )
            )
        return chunks
