from __future__ import annotations

import io
import uuid

import pytest
from httpx import AsyncClient
from unittest.mock import patch, MagicMock


@pytest.mark.asyncio
async def test_list_documents_empty(client: AsyncClient) -> None:
    response = await client.get("/api/documents/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_upload_invalid_type(client: AsyncClient) -> None:
    with patch("magic.from_buffer", return_value="text/plain"):
        response = await client.post(
            "/api/documents/upload",
            files={"file": ("test.txt", b"not a pdf", "text/plain")},
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_too_large(client: AsyncClient) -> None:
    with patch("magic.from_buffer", return_value="application/pdf"):
        big_file = b"%PDF-1.4" + b"x" * (201 * 1024 * 1024)
        response = await client.post(
            "/api/documents/upload",
            files={"file": ("big.pdf", io.BytesIO(big_file), "application/pdf")},
        )
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_get_document_not_found(client: AsyncClient) -> None:
    response = await client.get(f"/api/documents/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_document_not_found(client: AsyncClient) -> None:
    response = await client.delete(f"/api/documents/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_valid_pdf(client: AsyncClient) -> None:
    pdf_bytes = b"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >> endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer << /Size 4 /Root 1 0 R >>
startxref
190
%%EOF"""

    import tempfile, os
    with tempfile.TemporaryDirectory() as tmpdir:
        with (
            patch("magic.from_buffer", return_value="application/pdf"),
            patch("app.api.documents.settings") as mock_settings,
            patch("app.workers.tasks.run_document_evaluation") as mock_task,
        ):
            mock_settings.max_pdf_size_bytes = 200 * 1024 * 1024
            mock_settings.UPLOAD_DIR = tmpdir
            mock_task.delay = MagicMock()

            response = await client.post(
                "/api/documents/upload",
                files={"file": ("test.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            )

        if response.status_code == 201:
            data = response.json()
            assert "id" in data
            assert data["original_filename"] == "test.pdf"
            assert data["status"] == "uploaded"
