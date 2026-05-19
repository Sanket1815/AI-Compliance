from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Optional

import fitz  # PyMuPDF
import structlog

log = structlog.get_logger()


@dataclass
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float

    def to_dict(self) -> dict:
        return {"x0": self.x0, "y0": self.y0, "x1": self.x1, "y1": self.y1}


@dataclass
class TextBlock:
    text: str
    bbox: BBox
    block_no: int
    line_no: int
    font_size: float
    font_name: str
    is_bold: bool
    page_number: int


@dataclass
class PageData:
    page_number: int
    width: float
    height: float
    text_blocks: list[TextBlock] = field(default_factory=list)


@dataclass
class TOCEntry:
    level: int
    title: str
    page: int


class PDFParser:
    def extract_pages(self, file_path: str) -> list[PageData]:
        pages: list[PageData] = []
        try:
            doc = fitz.open(file_path)
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                page_number = page_idx + 1
                rect = page.rect
                page_data = PageData(
                    page_number=page_number,
                    width=rect.width,
                    height=rect.height,
                )
                blocks = page.get_text("rawdict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
                for block in blocks:
                    if block.get("type") != 0:
                        continue
                    block_no = block.get("number", 0)
                    b_bbox = block.get("bbox", (0, 0, 0, 0))
                    for line_idx, line in enumerate(block.get("lines", [])):
                        for span in line.get("spans", []):
                            text = span.get("text", "").strip()
                            if not text:
                                continue
                            s_bbox = span.get("bbox", b_bbox)
                            flags = span.get("flags", 0)
                            is_bold = bool(flags & 2**4)
                            page_data.text_blocks.append(
                                TextBlock(
                                    text=text,
                                    bbox=BBox(
                                        x0=s_bbox[0],
                                        y0=s_bbox[1],
                                        x1=s_bbox[2],
                                        y1=s_bbox[3],
                                    ),
                                    block_no=block_no,
                                    line_no=line_idx,
                                    font_size=span.get("size", 12.0),
                                    font_name=span.get("font", ""),
                                    is_bold=is_bold,
                                    page_number=page_number,
                                )
                            )
                pages.append(page_data)
            doc.close()
        except Exception as exc:
            log.error("pdf_parse_error", file_path=file_path, error=str(exc))
            raise
        return pages

    def render_page_image(self, file_path: str, page_number: int, dpi: int = 150) -> bytes:
        try:
            doc = fitz.open(file_path)
            page = doc[page_number - 1]
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            image_bytes = pix.tobytes("png")
            doc.close()
            return image_bytes
        except Exception as exc:
            log.error("pdf_render_error", file_path=file_path, page=page_number, error=str(exc))
            raise

    def extract_toc(self, file_path: str) -> list[TOCEntry]:
        entries: list[TOCEntry] = []
        try:
            doc = fitz.open(file_path)
            toc = doc.get_toc()
            for level, title, page in toc:
                entries.append(TOCEntry(level=level, title=title, page=page))
            doc.close()
        except Exception as exc:
            log.warning("toc_extract_warning", file_path=file_path, error=str(exc))
        return entries

    def get_page_count(self, file_path: str) -> int:
        try:
            doc = fitz.open(file_path)
            count = len(doc)
            doc.close()
            return count
        except Exception as exc:
            log.error("page_count_error", file_path=file_path, error=str(exc))
            raise
