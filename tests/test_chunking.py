"""Chunking boundary tests: token overlap integrity and code-fence safety."""

import re

import pytest
import tiktoken

from src.chunking import FixedSizeChunker, StructureAwareChunker

_ENC = tiktoken.get_encoding("cl100k_base")

_FENCE_RE = re.compile(r"^\s*```")


def test_fixed_chunks_exact_token_overlap():
    text = "\n".join(
        f"Section paragraph alpha bravo charlie delta echo foxtrot golf {i}"
        for i in range(60)
    )
    chunker = FixedSizeChunker(chunk_size=32, chunk_overlap=8)
    chunks = chunker.chunk(text, "doc.md")
    assert len(chunks) > 2
    # Every non-final window holds exactly chunk_size tokens.
    for c in chunks[:-1]:
        assert len(_ENC.encode(c.content)) == 32
    # Consecutive windows share exactly the configured overlap tokens.
    for prev, nxt in zip(chunks, chunks[1:]):
        assert _ENC.encode(prev.content)[-8:] == _ENC.encode(nxt.content)[:8]


def test_fixed_chunks_never_split_multi_token_characters():
    # Emoji / rare CJK encode to several tokens each; a window edge that
    # lands mid-character must not decode to U+FFFD or drop characters.
    text = "\n".join(f"line {i}: 🦄 龘 ✅ data" for i in range(20))
    assert any(len(_ENC.encode(ch)) > 1 for ch in "🦄龘")
    chunks = FixedSizeChunker(chunk_size=5, chunk_overlap=2).chunk(text, "doc.md")
    for c in chunks:
        assert "\ufffd" not in c.content, f"split character in {c.chunk_id}"
        assert c.content in text, f"content not a verbatim span: {c.chunk_id}"


def test_fixed_chunker_rejects_overlap_ge_size():
    with pytest.raises(ValueError):
        FixedSizeChunker(chunk_size=10, chunk_overlap=10)


_FENCED_DOC = """\
# Guide

Intro text.

## Setup

- list item with an indented, annotated fence:

  ```python {group="x"}
  def example():
      # not a header
      return 1
  ```

Trailing text.

## Usage

No code here.
"""


def test_structure_aware_never_splits_code_fence():
    chunks = StructureAwareChunker().chunk(_FENCED_DOC, "doc.md")
    for c in chunks:
        n_fences = sum(
            1 for line in c.content.splitlines() if _FENCE_RE.match(line)
        )
        assert n_fences % 2 == 0, f"severed fence in {c.chunk_id}"


_COLUMN0_COMMENT_DOC = """\
# Guide

## Install

```bash
# install deps
pip install example
```

Done.
"""


def test_column0_comment_inside_fence_is_not_a_header():
    chunks = StructureAwareChunker().chunk(_COLUMN0_COMMENT_DOC, "doc.md")
    assert all("install deps" not in c.metadata["header_path"] for c in chunks)
    install = next(c for c in chunks if c.metadata["header_path"] == ["Guide", "Install"])
    assert "# install deps" in install.content and "```" in install.content
    assert sum(1 for line in install.content.splitlines() if _FENCE_RE.match(line)) == 2


def test_headers_inside_fences_do_not_split():
    chunks = StructureAwareChunker().chunk(_FENCED_DOC, "doc.md")
    paths = [t for c in chunks for t in c.metadata["header_path"]]
    assert "not a header" not in paths
    setup = next(
        c for c in chunks if c.metadata["header_path"][-1] == "Setup"
    )
    assert "```python" in setup.content and "return 1" in setup.content


def test_chunks_record_token_count_metadata():
    """Every chunk carries ``n_tokens`` — the true token count of content."""
    text = "# A\n\nSome words here.\n\n## B\n\nMore words.\n"
    for chunker in (FixedSizeChunker(16, 4), StructureAwareChunker()):
        for c in chunker.chunk(text, "doc.md"):
            assert c.metadata["n_tokens"] == len(_ENC.encode(c.content))
