from __future__ import annotations

import pytest

from app.services.chunker import Chunk, HierarchicalChunker, _split_text
from app.services.pdf_parser import BBox, PageData, TextBlock, TOCEntry


def make_page(text: str, page_number: int = 1) -> PageData:
    page = PageData(page_number=page_number, width=612, height=792)
    page.text_blocks = [
        TextBlock(
            text=text,
            bbox=BBox(x0=72, y0=100, x1=540, y1=700),
            block_no=0,
            line_no=0,
            font_size=12.0,
            font_name="Helvetica",
            is_bold=False,
            page_number=page_number,
        )
    ]
    return page


def test_split_text_basic() -> None:
    text = "a" * 100
    chunks = _split_text(text, max_chars=30, overlap=5)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 30


def test_split_text_overlap() -> None:
    text = "hello world this is a test"
    chunks = _split_text(text, max_chars=15, overlap=5)
    assert len(chunks) >= 2
    # Overlap: end of chunk n overlaps start of chunk n+1
    assert chunks[0][-5:] in chunks[1] if len(chunks) > 1 else True


def test_hierarchical_chunker_basic() -> None:
    chunker = HierarchicalChunker()
    pages = [make_page("This is test document content. " * 50)]
    toc: list[TOCEntry] = []
    chunks = chunker.chunk_document(pages, toc)
    assert len(chunks) > 0
    assert all(isinstance(c, Chunk) for c in chunks)


def test_chunk_has_bbox_hint() -> None:
    chunker = HierarchicalChunker()
    pages = [make_page("Hello world")]
    chunks = chunker.chunk_document(pages, [])
    for chunk in chunks:
        assert "x0" in chunk.bbox_hint
        assert "y0" in chunk.bbox_hint
        assert chunk.page_number == 1


def test_chunk_section_label_from_toc() -> None:
    chunker = HierarchicalChunker()
    toc = [TOCEntry(level=1, title="Risk Factors", page=1)]
    pages = [make_page("Material risks include market volatility." * 20)]
    chunks = chunker.chunk_document(pages, toc)
    labels = [c.section_label for c in chunks]
    assert any("Risk Factors" in lbl for lbl in labels)


def test_child_chunks_reference_parent() -> None:
    chunker = HierarchicalChunker()
    long_text = "word " * 1000
    pages = [make_page(long_text)]
    chunks = chunker.chunk_document(pages, [])
    children = [c for c in chunks if c.parent_chunk_id is not None]
    parents = [c for c in chunks if c.parent_chunk_id is None]
    assert len(children) > 0
    parent_ids = {p.chunk_id for p in parents}
    for child in children:
        assert child.parent_chunk_id in parent_ids
