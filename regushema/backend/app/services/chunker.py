from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from typing import Optional

import structlog

from app.services.pdf_parser import PageData, TextBlock, TOCEntry

log = structlog.get_logger()

CHUNK_SIZES = [2048, 512, 128]
CHUNK_OVERLAP = 64


@dataclass
class Chunk:
    chunk_id: str
    chunk_index: int
    text: str
    page_number: int
    section_label: str
    parent_chunk_id: Optional[str]
    child_chunk_ids: list[str]
    bbox_hint: dict
    token_count: int
    all_text_blocks: list[dict] = field(default_factory=list)


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _build_section_label(toc: list[TOCEntry], page: int) -> str:
    label = "Document"
    for entry in reversed(toc):
        if entry.page <= page:
            label = entry.title
            break
    return label


def _split_text(text: str, max_chars: int, overlap: int) -> list[str]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks


class HierarchicalChunker:
    def chunk_document(self, pages: list[PageData], toc: list[TOCEntry]) -> list[Chunk]:
        chunks: list[Chunk] = []
        chunk_index = 0

        # Group pages into parent chunks (~2048 chars each)
        full_text_parts: list[tuple[str, int, list[TextBlock]]] = []
        for page in pages:
            page_text = " ".join(b.text for b in page.text_blocks)
            if page_text.strip():
                full_text_parts.append((page_text, page.page_number, page.text_blocks))

        for page_text, page_number, text_blocks in full_text_parts:
            section_label = _build_section_label(toc, page_number)
            parent_splits = _split_text(page_text, CHUNK_SIZES[0], CHUNK_OVERLAP)

            for parent_text in parent_splits:
                parent_id = str(uuid.uuid4())
                parent_bbox = _bbox_hint_for_text(parent_text, text_blocks, page_number)
                parent_tokens = _estimate_tokens(parent_text)

                parent_chunk = Chunk(
                    chunk_id=parent_id,
                    chunk_index=chunk_index,
                    text=parent_text,
                    page_number=page_number,
                    section_label=section_label,
                    parent_chunk_id=None,
                    child_chunk_ids=[],
                    bbox_hint=parent_bbox,
                    token_count=parent_tokens,
                    all_text_blocks=[
                        {
                            "text": b.text,
                            "bbox": b.bbox.to_dict(),
                            "page_number": b.page_number,
                        }
                        for b in text_blocks
                    ],
                )
                chunk_index += 1

                child_splits = _split_text(parent_text, CHUNK_SIZES[1], CHUNK_OVERLAP)
                for child_text in child_splits:
                    child_id = str(uuid.uuid4())
                    child_bbox = _bbox_hint_for_text(child_text, text_blocks, page_number)
                    child_chunk = Chunk(
                        chunk_id=child_id,
                        chunk_index=chunk_index,
                        text=child_text,
                        page_number=page_number,
                        section_label=section_label,
                        parent_chunk_id=parent_id,
                        child_chunk_ids=[],
                        bbox_hint=child_bbox,
                        token_count=_estimate_tokens(child_text),
                        all_text_blocks=[
                            {
                                "text": b.text,
                                "bbox": b.bbox.to_dict(),
                                "page_number": b.page_number,
                            }
                            for b in text_blocks
                        ],
                    )
                    parent_chunk.child_chunk_ids.append(child_id)
                    chunks.append(child_chunk)
                    chunk_index += 1

                chunks.append(parent_chunk)

        return chunks


def _bbox_hint_for_text(text: str, text_blocks: list[TextBlock], page_number: int) -> dict:
    snippet = text[:80].lower()
    for block in text_blocks:
        if block.text.lower()[:80] in snippet or snippet in block.text.lower()[:80]:
            return {**block.bbox.to_dict(), "page": page_number}
    if text_blocks:
        b = text_blocks[0]
        return {**b.bbox.to_dict(), "page": page_number}
    return {"x0": 0, "y0": 0, "x1": 0, "y1": 0, "page": page_number}
