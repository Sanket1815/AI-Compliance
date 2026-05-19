from __future__ import annotations

import uuid
from collections.abc import Awaitable
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.document import Document
from app.models.schema_rulebook import SchemaRulebook
from app.schemas.rulebook import RuleDefinition
from app.services.agent_runner import AgentEvent, AgentRunner
from app.services.chunker import Chunk
from app.services.llm_client import EvaluationResult
from app.services.pdf_parser import BBox, PageData, TextBlock


@pytest.fixture
def sample_document() -> Document:
    return Document(
        id=uuid.uuid4(),
        filename="test.pdf",
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_hash="abc123",
        file_size_bytes=1024,
        page_count=1,
        status="evaluating",
    )


@pytest.fixture
def sample_rulebook() -> SchemaRulebook:
    return SchemaRulebook(
        id=uuid.uuid4(),
        name="Test Rulebook",
        description="Test",
        rules=[
            {
                "id": "TEST-001",
                "name": "Test Rule",
                "description": "Must have content",
                "severity": "high",
                "rule_type": "must_contain",
                "detection_prompt": "check for content",
                "applies_to_sections": ["*"],
                "auto_remediation_hint": "add content",
                "tags": [],
            }
        ],
        version=1,
        is_default=False,
    )


@pytest.fixture
def mock_pages() -> list[PageData]:
    page = PageData(page_number=1, width=612, height=792)
    page.text_blocks = [
        TextBlock(
            text="This is test content that violates the rule.",
            bbox=BBox(x0=72, y0=100, x1=540, y1=120),
            block_no=0, line_no=0, font_size=12.0, font_name="Helvetica",
            is_bold=False, page_number=1,
        )
    ]
    return [page]


@pytest.mark.asyncio
async def test_agent_runner_no_violations(
    sample_document: Document, sample_rulebook: SchemaRulebook, mock_pages: list[PageData]
) -> None:
    events: list[AgentEvent] = []

    async def capture(event: AgentEvent) -> None:
        events.append(event)

    mock_session = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.add = MagicMock()

    with (
        patch("app.services.agent_runner.PDFParser") as MockParser,
        patch("app.services.agent_runner.LLMClient") as MockLLM,
        patch("app.services.agent_runner.ProofMatrixService"),
        patch("builtins.open", MagicMock(__enter__=MagicMock(return_value=MagicMock(read=MagicMock(return_value=b"data"))), __exit__=MagicMock())),
    ):
        MockParser.return_value.extract_pages.return_value = mock_pages
        MockParser.return_value.extract_toc.return_value = []
        MockParser.return_value.render_page_image.return_value = b"image"

        MockLLM.return_value.evaluate_chunk = AsyncMock(
            return_value=EvaluationResult(
                violated=False, confidence=0.2, explanation="OK", offending_phrase=""
            )
        )

        runner = AgentRunner()
        summary = await runner.run_evaluation(
            sample_document, sample_rulebook, capture, mock_session
        )

    assert summary.violations_found == 0
    event_types = [e.event_type for e in events]
    assert "evaluation_complete" in event_types


@pytest.mark.asyncio
async def test_agent_runner_finds_violations(
    sample_document: Document, sample_rulebook: SchemaRulebook, mock_pages: list[PageData]
) -> None:
    events: list[AgentEvent] = []

    async def capture(event: AgentEvent) -> None:
        events.append(event)

    mock_session = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.add = MagicMock()

    with (
        patch("app.services.agent_runner.PDFParser") as MockParser,
        patch("app.services.agent_runner.LLMClient") as MockLLM,
        patch("app.services.agent_runner.ProofMatrixService") as MockProof,
        patch("builtins.open", MagicMock(__enter__=MagicMock(return_value=MagicMock(read=MagicMock(return_value=b"data"))), __exit__=MagicMock())),
    ):
        MockParser.return_value.extract_pages.return_value = mock_pages
        MockParser.return_value.extract_toc.return_value = []
        MockParser.return_value.render_page_image.return_value = b"image"

        MockLLM.return_value.evaluate_chunk = AsyncMock(
            return_value=EvaluationResult(
                violated=True,
                confidence=0.95,
                explanation="Violation found",
                offending_phrase="test content",
            )
        )
        mock_proof = MagicMock()
        mock_proof.id = uuid.uuid4()
        MockProof.return_value.generate.return_value = mock_proof

        runner = AgentRunner()
        summary = await runner.run_evaluation(
            sample_document, sample_rulebook, capture, mock_session
        )

    assert summary.violations_found > 0
    violation_events = [e for e in events if e.event_type == "violation_found"]
    assert len(violation_events) > 0
