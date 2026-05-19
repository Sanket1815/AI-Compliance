from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Optional

import magic
import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.document import Document
from app.models.violation import Violation
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.utils.crypto import sha256_bytes

log = structlog.get_logger()
router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    rulebook_id: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    file_bytes = await file.read()
    size = len(file_bytes)

    if size > settings.max_pdf_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_PDF_SIZE_MB}MB",
        )

    mime = magic.from_buffer(file_bytes[:2048], mime=True)
    if mime != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Only PDF files are accepted. Got: {mime}",
        )

    file_hash = sha256_bytes(file_bytes)
    doc_uuid = uuid.uuid4()
    upload_dir = Path(settings.UPLOAD_DIR) / str(doc_uuid)
    upload_dir.mkdir(parents=True, exist_ok=True)

    original_filename = file.filename or "document.pdf"
    safe_filename = f"{doc_uuid}_{original_filename.replace('/', '_')}"
    file_path = upload_dir / safe_filename

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    parsed_rulebook_id: Optional[uuid.UUID] = None
    if rulebook_id:
        try:
            parsed_rulebook_id = uuid.UUID(rulebook_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid rulebook_id format")

    document = Document(
        id=doc_uuid,
        filename=safe_filename,
        original_filename=original_filename,
        file_path=str(file_path),
        file_hash=file_hash,
        file_size_bytes=size,
        page_count=0,
        status="uploaded",
        rulebook_id=parsed_rulebook_id,
    )
    db.add(document)
    await db.flush()

    # Determine rulebook to use
    effective_rulebook_id = parsed_rulebook_id
    if not effective_rulebook_id:
        from app.models.schema_rulebook import SchemaRulebook
        result = await db.execute(
            select(SchemaRulebook).where(SchemaRulebook.is_default == True).limit(1)
        )
        default_rb = result.scalar_one_or_none()
        if default_rb:
            effective_rulebook_id = default_rb.id
            document.rulebook_id = effective_rulebook_id
            db.add(document)
            await db.flush()

    await db.commit()
    await db.refresh(document)

    if effective_rulebook_id:
        from app.workers.tasks import run_document_evaluation
        run_document_evaluation.delay(str(doc_uuid), str(effective_rulebook_id))

    return _build_doc_response(document, 0, 0, 0)


@router.get("/", response_model=list[DocumentListResponse])
async def list_documents(db: AsyncSession = Depends(get_db)) -> list[DocumentListResponse]:
    result = await db.execute(select(Document).order_by(Document.created_at.desc()))
    documents = result.scalars().all()

    out = []
    for doc in documents:
        count_result = await db.execute(
            select(func.count()).where(Violation.document_id == doc.id)
        )
        violation_count = count_result.scalar_one()
        out.append(
            DocumentListResponse(
                id=doc.id,
                original_filename=doc.original_filename,
                file_size_bytes=doc.file_size_bytes,
                page_count=doc.page_count,
                status=doc.status,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
                rulebook_id=doc.rulebook_id,
                violation_count=violation_count,
            )
        )
    return out


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)) -> DocumentResponse:
    doc = await _get_doc_or_404(document_id, db)
    counts = await _get_violation_counts(doc.id, db)
    return _build_doc_response(doc, counts["total"], counts["critical"], counts["high"])


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)) -> None:
    doc = await _get_doc_or_404(document_id, db)

    try:
        import shutil
        file_dir = Path(doc.file_path).parent
        if file_dir.exists():
            shutil.rmtree(str(file_dir), ignore_errors=True)
    except Exception as exc:
        log.warning("file_delete_error", error=str(exc))

    await db.delete(doc)
    await db.commit()


@router.get("/{document_id}/file")
async def serve_document_file(document_id: str, db: AsyncSession = Depends(get_db)):
    from fastapi.responses import FileResponse
    doc = await _get_doc_or_404(document_id, db)
    if not Path(doc.file_path).exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(
        doc.file_path,
        media_type="application/pdf",
        filename=doc.original_filename,
    )


async def _get_doc_or_404(document_id: str, db: AsyncSession) -> Document:
    try:
        doc_uuid = uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document_id format")

    result = await db.execute(select(Document).where(Document.id == doc_uuid))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


async def _get_violation_counts(document_id: uuid.UUID, db: AsyncSession) -> dict:
    total_r = await db.execute(
        select(func.count()).where(Violation.document_id == document_id)
    )
    critical_r = await db.execute(
        select(func.count()).where(
            Violation.document_id == document_id, Violation.severity == "critical"
        )
    )
    high_r = await db.execute(
        select(func.count()).where(
            Violation.document_id == document_id, Violation.severity == "high"
        )
    )
    return {
        "total": total_r.scalar_one(),
        "critical": critical_r.scalar_one(),
        "high": high_r.scalar_one(),
    }


def _build_doc_response(
    doc: Document, total: int, critical: int, high: int
) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        filename=doc.filename,
        original_filename=doc.original_filename,
        file_hash=doc.file_hash,
        file_size_bytes=doc.file_size_bytes,
        page_count=doc.page_count,
        status=doc.status,
        error_message=doc.error_message,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        rulebook_id=doc.rulebook_id,
        violation_count=total,
        critical_count=critical,
        high_count=high,
    )
