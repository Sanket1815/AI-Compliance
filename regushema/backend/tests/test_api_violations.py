from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.violation import Violation


async def _create_test_document(db: AsyncSession) -> Document:
    doc = Document(
        id=uuid.uuid4(),
        filename="test.pdf",
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_hash="abc123",
        file_size_bytes=1024,
        page_count=5,
        status="complete",
    )
    db.add(doc)
    await db.flush()
    return doc


async def _create_test_violation(db: AsyncSession, document_id: uuid.UUID) -> Violation:
    v = Violation(
        id=uuid.uuid4(),
        document_id=document_id,
        rule_id="TEST-001",
        rule_name="Test Rule",
        severity="high",
        description="Test violation description",
        page_number=1,
        chunk_index=0,
        raw_text="Violating text here",
        bbox={"x0": 100.0, "y0": 200.0, "x1": 400.0, "y1": 220.0, "page": 1},
        confidence=0.9,
    )
    db.add(v)
    await db.flush()
    return v


@pytest.mark.asyncio
async def test_list_violations_empty(client: AsyncClient) -> None:
    response = await client.get("/api/violations/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_list_violations_by_document(client: AsyncClient, db_session: AsyncSession) -> None:
    doc = await _create_test_document(db_session)
    await _create_test_violation(db_session, doc.id)

    response = await client.get(f"/api/violations/?document_id={doc.id}")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["document_id"] == str(doc.id)


@pytest.mark.asyncio
async def test_get_violation_not_found(client: AsyncClient) -> None:
    response = await client.get(f"/api/violations/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_violation(client: AsyncClient, db_session: AsyncSession) -> None:
    doc = await _create_test_document(db_session)
    v = await _create_test_violation(db_session, doc.id)

    response = await client.get(f"/api/violations/{v.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(v.id)
    assert data["severity"] == "high"


@pytest.mark.asyncio
async def test_list_violations_filter_severity(client: AsyncClient, db_session: AsyncSession) -> None:
    doc = await _create_test_document(db_session)
    await _create_test_violation(db_session, doc.id)

    response = await client.get(f"/api/violations/?document_id={doc.id}&severity=critical")
    assert response.status_code == 200
    data = response.json()
    assert all(v["severity"] == "critical" for v in data)


@pytest.mark.asyncio
async def test_get_proof_no_proof(client: AsyncClient, db_session: AsyncSession) -> None:
    doc = await _create_test_document(db_session)
    v = await _create_test_violation(db_session, doc.id)

    response = await client.get(f"/api/violations/{v.id}/proof")
    assert response.status_code == 404
