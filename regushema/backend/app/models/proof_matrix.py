import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ProofMatrix(Base):
    __tablename__ = "proof_matrices"
    __table_args__ = (Index("ix_proof_matrices_composite_hash", "composite_hash", unique=True),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    violation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("violations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    rule_id: Mapped[str] = mapped_column(String(128), nullable=False)
    document_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    chunk_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    bbox_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    page_snapshot_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    composite_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    algorithm: Mapped[str] = mapped_column(String(64), nullable=False, default="HMAC-SHA256-v1")
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    signature: Mapped[str] = mapped_column(String(64), nullable=False)

    # ProofMatrix owns the FK; Violation.proof_matrix is the back-reference.
    violation: Mapped["Violation"] = relationship(  # noqa: F821
        "Violation",
        back_populates="proof_matrix",
        foreign_keys=[violation_id],
        primaryjoin="ProofMatrix.violation_id == Violation.id",
    )
