from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, computed_field


class BBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float
    page: int


class ViolationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    rule_id: str
    rule_name: str
    severity: str
    description: str
    page_number: int
    chunk_index: int
    raw_text: str
    bbox: Dict[str, Any]
    confidence: float
    # Derived from the proof_matrix relationship (ProofMatrix.id)
    proof_matrix_id: Optional[UUID] = None
    created_at: datetime


class ProofMatrixResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    violation_id: UUID
    document_id: UUID
    rule_id: str
    document_hash: str
    chunk_hash: str
    rule_snapshot: Dict[str, Any]
    bbox_snapshot: Dict[str, Any]
    page_snapshot_hash: str
    composite_hash: str
    timestamp: datetime
    algorithm: str
    nonce: str
    signature: str


class ViolationWithProofResponse(ViolationResponse):
    proof_matrix: Optional[ProofMatrixResponse] = None


class ProofVerificationResponse(BaseModel):
    valid: bool
    checked_at: datetime
    violation_id: UUID
    message: str


class AgentEventPayload(BaseModel):
    id: Optional[UUID] = None
    document_id: Optional[UUID] = None
    rule_id: Optional[str] = None
    rule_name: Optional[str] = None
    severity: Optional[str] = None
    description: Optional[str] = None
    page_number: Optional[int] = None
    chunk_index: Optional[int] = None
    raw_text: Optional[str] = None
    bbox: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = None
    proof_matrix_id: Optional[UUID] = None
    created_at: Optional[datetime] = None
