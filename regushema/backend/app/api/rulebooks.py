from __future__ import annotations

import json
import uuid
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.schema_rulebook import SchemaRulebook
from app.schemas.rulebook import (
    RulebookCreate,
    RulebookListResponse,
    RulebookResponse,
    RulebookUpdate,
)

log = structlog.get_logger()
router = APIRouter(prefix="/api/rulebooks", tags=["rulebooks"])


@router.get("/", response_model=list[RulebookListResponse])
async def list_rulebooks(db: AsyncSession = Depends(get_db)) -> list[RulebookListResponse]:
    result = await db.execute(select(SchemaRulebook).order_by(SchemaRulebook.created_at.desc()))
    rulebooks = result.scalars().all()
    return [
        RulebookListResponse(
            id=rb.id,
            name=rb.name,
            description=rb.description,
            version=rb.version,
            is_default=rb.is_default,
            rule_count=len(rb.rules),
            created_at=rb.created_at,
            updated_at=rb.updated_at,
        )
        for rb in rulebooks
    ]


@router.post("/", response_model=RulebookResponse, status_code=status.HTTP_201_CREATED)
async def create_rulebook(
    payload: RulebookCreate, db: AsyncSession = Depends(get_db)
) -> RulebookResponse:
    rulebook = SchemaRulebook(
        id=uuid.uuid4(),
        name=payload.name,
        description=payload.description,
        rules=[r.model_dump() for r in payload.rules],
        version=1,
        is_default=payload.is_default,
    )
    db.add(rulebook)
    await db.commit()
    await db.refresh(rulebook)
    return _to_response(rulebook)


@router.get("/{rulebook_id}", response_model=RulebookResponse)
async def get_rulebook(rulebook_id: str, db: AsyncSession = Depends(get_db)) -> RulebookResponse:
    rb = await _get_rb_or_404(rulebook_id, db)
    return _to_response(rb)


@router.put("/{rulebook_id}", response_model=RulebookResponse)
async def update_rulebook(
    rulebook_id: str, payload: RulebookUpdate, db: AsyncSession = Depends(get_db)
) -> RulebookResponse:
    rb = await _get_rb_or_404(rulebook_id, db)

    if payload.name is not None:
        rb.name = payload.name
    if payload.description is not None:
        rb.description = payload.description
    if payload.rules is not None:
        rb.rules = [r.model_dump() for r in payload.rules]
    if payload.is_default is not None:
        rb.is_default = payload.is_default

    rb.version = rb.version + 1
    db.add(rb)
    await db.commit()
    await db.refresh(rb)
    return _to_response(rb)


@router.delete("/{rulebook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rulebook(rulebook_id: str, db: AsyncSession = Depends(get_db)) -> None:
    rb = await _get_rb_or_404(rulebook_id, db)
    await db.delete(rb)
    await db.commit()


@router.get("/{rulebook_id}/export")
async def export_rulebook(rulebook_id: str, db: AsyncSession = Depends(get_db)) -> Response:
    rb = await _get_rb_or_404(rulebook_id, db)
    export_data = {
        "name": rb.name,
        "description": rb.description,
        "version": rb.version,
        "rules": rb.rules,
    }
    return Response(
        content=json.dumps(export_data, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{rb.name.replace(" ", "_")}_v{rb.version}.json"'
        },
    )


@router.post("/import", response_model=RulebookResponse, status_code=status.HTTP_201_CREATED)
async def import_rulebook(
    file: UploadFile = File(...), db: AsyncSession = Depends(get_db)
) -> RulebookResponse:
    content = await file.read()
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid JSON: {exc}")

    try:
        payload = RulebookCreate(**data)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid rulebook format: {exc}")

    rulebook = SchemaRulebook(
        id=uuid.uuid4(),
        name=payload.name,
        description=payload.description,
        rules=[r.model_dump() for r in payload.rules],
        version=1,
        is_default=False,
    )
    db.add(rulebook)
    await db.commit()
    await db.refresh(rulebook)
    return _to_response(rulebook)


async def _get_rb_or_404(rulebook_id: str, db: AsyncSession) -> SchemaRulebook:
    try:
        rb_uuid = uuid.UUID(rulebook_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid rulebook_id format")

    result = await db.execute(select(SchemaRulebook).where(SchemaRulebook.id == rb_uuid))
    rb = result.scalar_one_or_none()
    if not rb:
        raise HTTPException(status_code=404, detail="Rulebook not found")
    return rb


def _to_response(rb: SchemaRulebook) -> RulebookResponse:
    from app.schemas.rulebook import RuleDefinition
    return RulebookResponse(
        id=rb.id,
        name=rb.name,
        description=rb.description,
        rules=[RuleDefinition(**r) for r in rb.rules],
        version=rb.version,
        is_default=rb.is_default,
        created_at=rb.created_at,
        updated_at=rb.updated_at,
    )
