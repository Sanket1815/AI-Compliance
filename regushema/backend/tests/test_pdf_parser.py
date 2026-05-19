from __future__ import annotations

import io
import os
import tempfile

import pytest

from app.services.pdf_parser import PDFParser


@pytest.fixture
def pdf_path(sample_pdf_bytes: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(sample_pdf_bytes)
        return f.name


def test_pdf_parser_extract_pages(pdf_path: str) -> None:
    parser = PDFParser()
    try:
        pages = parser.extract_pages(pdf_path)
        assert isinstance(pages, list)
        assert len(pages) >= 1
        page = pages[0]
        assert page.page_number == 1
        assert page.width > 0
        assert page.height > 0
    finally:
        os.unlink(pdf_path)


def test_pdf_parser_page_count(pdf_path: str) -> None:
    parser = PDFParser()
    try:
        count = parser.get_page_count(pdf_path)
        assert count == 1
    finally:
        os.unlink(pdf_path)


def test_pdf_parser_render_page(pdf_path: str) -> None:
    parser = PDFParser()
    try:
        image_bytes = parser.render_page_image(pdf_path, page_number=1, dpi=72)
        assert isinstance(image_bytes, bytes)
        assert len(image_bytes) > 100
        assert image_bytes[:8] == b"\x89PNG\r\n\x1a\n"  # PNG magic
    finally:
        os.unlink(pdf_path)


def test_pdf_parser_toc_empty(pdf_path: str) -> None:
    parser = PDFParser()
    try:
        toc = parser.extract_toc(pdf_path)
        assert isinstance(toc, list)
    finally:
        os.unlink(pdf_path)


def test_pdf_parser_invalid_path() -> None:
    parser = PDFParser()
    with pytest.raises(Exception):
        parser.extract_pages("/nonexistent/path/file.pdf")


def test_text_block_has_bbox(pdf_path: str) -> None:
    parser = PDFParser()
    try:
        pages = parser.extract_pages(pdf_path)
        assert len(pages) > 0
        for page in pages:
            for block in page.text_blocks:
                assert block.bbox.x0 >= 0
                assert block.bbox.y0 >= 0
    finally:
        os.unlink(pdf_path)
