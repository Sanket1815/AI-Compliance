from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

import structlog

from app.models.document import Document
from app.models.proof_matrix import ProofMatrix
from app.models.schema_rulebook import SchemaRulebook
from app.models.violation import Violation
from app.schemas.rulebook import RuleDefinition
from app.services.chunker import Chunk, HierarchicalChunker
from app.services.llm_client import LLMClient
from app.services.pdf_parser import PDFParser
from app.services.proof_matrix import ProofMatrixService
from app.utils.bbox import find_phrase_bbox

log = structlog.get_logger()

MAX_CONCURRENT_LLM_CALLS = 10


@dataclass
class AgentEvent:
    event_type: str  # chunk_start|chunk_complete|violation_found|rule_complete|evaluation_complete|error
    chunk_index: int = 0
    total_chunks: int = 0
    rule_id: Optional[str] = None
    violation: Optional[dict] = None
    proof_matrix: Optional[dict] = None
    progress_pct: float = 0.0
    message: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_json(self) -> str:
        d = {
            "event_type": self.event_type,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
            "rule_id": self.rule_id,
            "violation": self.violation,
            "proof_matrix": self.proof_matrix,
            "progress_pct": round(self.progress_pct, 2),
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
        }
        return json.dumps(d, default=str)


@dataclass
class EvaluationSummary:
    document_id: uuid.UUID
    total_chunks: int
    violations_found: int
    rules_evaluated: int


class AgentRunner:
    def __init__(self) -> None:
        self.pdf_parser = PDFParser()
        self.chunker = HierarchicalChunker()
        self.llm_client = LLMClient()
        self.proof_service = ProofMatrixService()

    async def run_evaluation(
        self,
        document: Document,
        rulebook: SchemaRulebook,
        progress_callback: Callable[[AgentEvent], Awaitable[None]],
        db_session: Any,
    ) -> EvaluationSummary:
        violations_found = 0

        try:
            await progress_callback(
                AgentEvent(event_type="chunk_start", message="Parsing PDF...", progress_pct=0.0)
            )

            pages = self.pdf_parser.extract_pages(document.file_path)
            toc = self.pdf_parser.extract_toc(document.file_path)
            chunks = self.chunker.chunk_document(pages, toc)

            leaf_chunks = [c for c in chunks if c.parent_chunk_id is not None]
            if not leaf_chunks:
                leaf_chunks = chunks

            total = len(leaf_chunks)
            rules = [RuleDefinition(**r) for r in rulebook.rules]
            document_context = leaf_chunks[0].text[:500] if leaf_chunks else ""

            with open(document.file_path, "rb") as f:
                file_bytes = f.read()

            semaphore = asyncio.Semaphore(MAX_CONCURRENT_LLM_CALLS)
            rules_evaluated = 0

            for rule_idx, rule in enumerate(rules):
                applicable_chunks = _filter_chunks_by_sections(leaf_chunks, rule.applies_to_sections)

                async def evaluate_one(chunk: Chunk, rule: RuleDefinition = rule) -> None:
                    nonlocal violations_found
                    async with semaphore:
                        await progress_callback(
                            AgentEvent(
                                event_type="chunk_start",
                                chunk_index=chunk.chunk_index,
                                total_chunks=total,
                                rule_id=rule.id,
                                message=f"Evaluating chunk {chunk.chunk_index}/{total} for {rule.id}",
                            )
                        )
                        result = await self.llm_client.evaluate_chunk(
                            chunk, rule, document_context
                        )
                        pct = (chunk.chunk_index / max(total, 1)) * 100

                        await progress_callback(
                            AgentEvent(
                                event_type="chunk_complete",
                                chunk_index=chunk.chunk_index,
                                total_chunks=total,
                                rule_id=rule.id,
                                progress_pct=pct,
                            )
                        )

                        if result.violated and result.confidence >= 0.7:
                            bbox = _compute_bbox(
                                result.offending_phrase, chunk, pages
                            )
                            violation = Violation(
                                id=uuid.uuid4(),
                                document_id=document.id,
                                rule_id=rule.id,
                                rule_name=rule.name,
                                severity=rule.severity,
                                description=result.explanation,
                                page_number=chunk.page_number,
                                chunk_index=chunk.chunk_index,
                                raw_text=chunk.text[:4096],
                                bbox=bbox,
                                confidence=result.confidence,
                            )
                            db_session.add(violation)
                            await db_session.flush()

                            try:
                                page_image = self.pdf_parser.render_page_image(
                                    document.file_path, chunk.page_number
                                )
                                proof = self.proof_service.generate(
                                    document, violation, rule, file_bytes, page_image
                                )
                                db_session.add(proof)
                                await db_session.flush()
                                proof_dict = {
                                    "id": str(proof.id),
                                    "composite_hash": proof.composite_hash,
                                    "signature": proof.signature,
                                    "algorithm": proof.algorithm,
                                    "timestamp": proof.timestamp.isoformat(),
                                }
                            except Exception as exc:
                                log.error("proof_gen_error", error=str(exc))
                                proof_dict = None

                            violations_found += 1
                            await progress_callback(
                                AgentEvent(
                                    event_type="violation_found",
                                    chunk_index=chunk.chunk_index,
                                    total_chunks=total,
                                    rule_id=rule.id,
                                    violation={
                                        "id": str(violation.id),
                                        "document_id": str(violation.document_id),
                                        "rule_id": violation.rule_id,
                                        "rule_name": violation.rule_name,
                                        "severity": violation.severity,
                                        "description": violation.description,
                                        "page_number": violation.page_number,
                                        "chunk_index": violation.chunk_index,
                                        "raw_text": violation.raw_text[:500],
                                        "bbox": violation.bbox,
                                        "confidence": violation.confidence,
                                        "proof_matrix_id": str(proof.id) if proof_dict else None,
                                        "created_at": datetime.now(timezone.utc).isoformat(),
                                    },
                                    proof_matrix=proof_dict,
                                    progress_pct=pct,
                                    message=f"Violation: {rule.name} on page {chunk.page_number}",
                                )
                            )

                tasks = [evaluate_one(c) for c in applicable_chunks]
                await asyncio.gather(*tasks)

                rules_evaluated += 1
                await progress_callback(
                    AgentEvent(
                        event_type="rule_complete",
                        rule_id=rule.id,
                        progress_pct=(rule_idx + 1) / len(rules) * 100,
                        message=f"Finished rule {rule.id}",
                    )
                )

        except Exception as exc:
            log.error("agent_runner_error", document_id=str(document.id), error=str(exc))
            await progress_callback(
                AgentEvent(event_type="error", message=str(exc), progress_pct=0.0)
            )
            raise

        await progress_callback(
            AgentEvent(
                event_type="evaluation_complete",
                progress_pct=100.0,
                message=f"Evaluation complete. {violations_found} violations found.",
            )
        )

        return EvaluationSummary(
            document_id=document.id,
            total_chunks=len(leaf_chunks),
            violations_found=violations_found,
            rules_evaluated=rules_evaluated,
        )


def _filter_chunks_by_sections(chunks: list[Chunk], applies_to: list[str]) -> list[Chunk]:
    if "*" in applies_to:
        return chunks
    filtered = []
    for chunk in chunks:
        label_lower = chunk.section_label.lower()
        if any(s.lower() in label_lower for s in applies_to):
            filtered.append(chunk)
    return filtered if filtered else chunks


def _compute_bbox(offending_phrase: str, chunk: Chunk, pages: list) -> dict:
    if offending_phrase and chunk.all_text_blocks:
        result = find_phrase_bbox(offending_phrase, chunk.all_text_blocks)
        if result:
            return result.to_dict()
    return chunk.bbox_hint
