from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.proof_matrix import ProofMatrix
from app.models.violation import Violation
from app.schemas.violation import (
    ProofMatrixResponse,
    ProofVerificationResponse,
    ViolationResponse,
    ViolationWithProofResponse,
)
from app.services.proof_matrix import ProofMatrixService

log = structlog.get_logger()
router = APIRouter(prefix="/api/violations", tags=["violations"])
proof_service = ProofMatrixService()


@router.get("/", response_model=list[ViolationResponse])
async def list_violations(
    document_id: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    rule_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[ViolationResponse]:
    query = select(Violation).options(selectinload(Violation.proof_matrix))

    if document_id:
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid document_id")
        query = query.where(Violation.document_id == doc_uuid)

    if severity:
        query = query.where(Violation.severity == severity)

    if rule_id:
        query = query.where(Violation.rule_id == rule_id)

    query = query.order_by(Violation.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    violations = result.scalars().all()
    return [_to_response(v) for v in violations]


@router.get("/{violation_id}", response_model=ViolationWithProofResponse)
async def get_violation(
    violation_id: str, db: AsyncSession = Depends(get_db)
) -> ViolationWithProofResponse:
    v = await _get_violation_or_404(violation_id, db)
    proof = v.proof_matrix  # already loaded via selectinload

    resp = ViolationWithProofResponse(
        **_to_response(v).model_dump(),
        proof_matrix=ProofMatrixResponse.model_validate(proof) if proof else None,
    )
    return resp


@router.get("/{violation_id}/proof", response_model=ProofMatrixResponse)
async def get_proof(
    violation_id: str, db: AsyncSession = Depends(get_db)
) -> ProofMatrixResponse:
    v = await _get_violation_or_404(violation_id, db)
    proof = v.proof_matrix
    if not proof:
        raise HTTPException(status_code=404, detail="No proof matrix for this violation")
    return ProofMatrixResponse.model_validate(proof)


@router.post("/{violation_id}/verify", response_model=ProofVerificationResponse)
async def verify_proof(
    violation_id: str, db: AsyncSession = Depends(get_db)
) -> ProofVerificationResponse:
    v = await _get_violation_or_404(violation_id, db)
    proof = v.proof_matrix
    if not proof:
        raise HTTPException(status_code=404, detail="No proof matrix for this violation")

    valid = proof_service.verify(proof)
    return ProofVerificationResponse(
        valid=valid,
        checked_at=datetime.now(timezone.utc),
        violation_id=v.id,
        message="Signature verified successfully" if valid else "Signature verification failed",
    )


async def _get_violation_or_404(violation_id: str, db: AsyncSession) -> Violation:
    try:
        v_uuid = uuid.UUID(violation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid violation_id")

    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Violation)
        .options(selectinload(Violation.proof_matrix))
        .where(Violation.id == v_uuid)
    )
    v = result.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Violation not found")
    return v


async def _get_proof_by_violation(violation_id: uuid.UUID, db: AsyncSession) -> Optional[ProofMatrix]:
    result = await db.execute(select(ProofMatrix).where(ProofMatrix.violation_id == violation_id))
    return result.scalar_one_or_none()


async def _get_proof(proof_id: uuid.UUID, db: AsyncSession) -> Optional[ProofMatrix]:
    result = await db.execute(select(ProofMatrix).where(ProofMatrix.id == proof_id))
    return result.scalar_one_or_none()


def _to_response(v: Violation) -> ViolationResponse:
    return ViolationResponse(
        id=v.id,
        document_id=v.document_id,
        rule_id=v.rule_id,
        rule_name=v.rule_name,
        severity=v.severity,
        description=v.description,
        page_number=v.page_number,
        chunk_index=v.chunk_index,
        raw_text=v.raw_text,
        bbox=v.bbox,
        confidence=v.confidence,
        proof_matrix_id=v.proof_matrix.id if v.proof_matrix else None,
        created_at=v.created_at,
    )
