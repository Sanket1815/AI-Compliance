from __future__ import annotations

import uuid

import pytest

from app.models.document import Document
from app.models.violation import Violation
from app.schemas.rulebook import RuleDefinition
from app.services.proof_matrix import ProofMatrixService


@pytest.fixture
def sample_document() -> Document:
    return Document(
        id=uuid.uuid4(),
        filename="test.pdf",
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_hash="abc123",
        file_size_bytes=1024,
        page_count=5,
        status="complete",
    )


@pytest.fixture
def sample_violation(sample_document: Document) -> Violation:
    return Violation(
        id=uuid.uuid4(),
        document_id=sample_document.id,
        rule_id="TEST-001",
        rule_name="Test Rule",
        severity="high",
        description="Test violation",
        page_number=1,
        chunk_index=0,
        raw_text="This is the violating text",
        bbox={"x0": 100.0, "y0": 200.0, "x1": 400.0, "y1": 220.0, "page": 1},
        confidence=0.9,
    )


@pytest.fixture
def sample_rule() -> RuleDefinition:
    return RuleDefinition(
        id="TEST-001",
        name="Test Rule",
        description="A test rule",
        severity="high",
        rule_type="must_contain",
        detection_prompt="Check for test content",
        applies_to_sections=["*"],
        auto_remediation_hint="Fix it",
        tags=["test"],
    )


def test_proof_matrix_generation(
    sample_document: Document, sample_violation: Violation, sample_rule: RuleDefinition
) -> None:
    service = ProofMatrixService()
    file_bytes = b"fake pdf bytes"
    page_image_bytes = b"fake image bytes"

    proof = service.generate(sample_document, sample_violation, sample_rule, file_bytes, page_image_bytes)

    assert proof.document_hash is not None
    assert len(proof.document_hash) == 64
    assert proof.chunk_hash is not None
    assert len(proof.chunk_hash) == 64
    assert proof.signature is not None
    assert proof.algorithm == "HMAC-SHA256-v1"
    assert proof.nonce is not None
    assert len(proof.nonce) == 64
    assert proof.composite_hash is not None


def test_proof_matrix_verify_valid(
    sample_document: Document, sample_violation: Violation, sample_rule: RuleDefinition
) -> None:
    service = ProofMatrixService()
    file_bytes = b"fake pdf bytes"
    page_image_bytes = b"fake image bytes"

    proof = service.generate(sample_document, sample_violation, sample_rule, file_bytes, page_image_bytes)
    assert service.verify(proof) is True


def test_proof_matrix_tamper_detection(
    sample_document: Document, sample_violation: Violation, sample_rule: RuleDefinition
) -> None:
    service = ProofMatrixService()
    file_bytes = b"fake pdf bytes"
    page_image_bytes = b"fake image bytes"

    proof = service.generate(sample_document, sample_violation, sample_rule, file_bytes, page_image_bytes)

    # Tamper with signature
    proof.signature = "0" * 64
    assert service.verify(proof) is False


def test_proof_matrix_tamper_composite_hash(
    sample_document: Document, sample_violation: Violation, sample_rule: RuleDefinition
) -> None:
    service = ProofMatrixService()
    proof = service.generate(
        sample_document, sample_violation, sample_rule, b"data", b"image"
    )
    proof.composite_hash = "tampered" * 8
    assert service.verify(proof) is False


def test_proof_matrix_deterministic_different_nonces(
    sample_document: Document, sample_violation: Violation, sample_rule: RuleDefinition
) -> None:
    service = ProofMatrixService()
    p1 = service.generate(sample_document, sample_violation, sample_rule, b"data", b"img")
    p2 = service.generate(sample_document, sample_violation, sample_rule, b"data", b"img")
    # Nonces differ → signatures differ, but both verify
    assert p1.nonce != p2.nonce
    assert service.verify(p1) is True
    assert service.verify(p2) is True
