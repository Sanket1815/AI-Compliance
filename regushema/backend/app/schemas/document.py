from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentBase(BaseModel):
    original_filename: str
    rulebook_id: Optional[UUID] = None


class DocumentCreate(DocumentBase):
    filename: str
    file_path: str
    file_hash: str
    file_size_bytes: int


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    original_filename: str
    file_hash: str
    file_size_bytes: int
    page_count: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    rulebook_id: Optional[UUID] = None
    violation_count: int = 0
    critical_count: int = 0
    high_count: int = 0


class DocumentListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    original_filename: str
    file_size_bytes: int
    page_count: int
    status: str
    created_at: datetime
    updated_at: datetime
    rulebook_id: Optional[UUID] = None
    violation_count: int = 0
