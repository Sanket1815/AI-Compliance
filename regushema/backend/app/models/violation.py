import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional

from app.database import Base


class Violation(Base):
    __tablename__ = "violations"
    __table_args__ = (
        Index("ix_violations_document_severity", "document_id", "severity"),
        Index("ix_violations_document_rule", "document_id", "rule_id"),
        Index("ix_violations_page_number", "page_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    rule_id: Mapped[str] = mapped_column(String(128), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(256), nullable=False)
    severity: Mapped[str] = mapped_column(
        Enum("critical", "high", "medium", "low", "info", name="violation_severity"),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    bbox: Mapped[dict] = mapped_column(JSON, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship(  # noqa: F821
        "Document", back_populates="violations"
    )
    # One-to-one back-reference; ProofMatrix owns the FK (violation_id).
    proof_matrix: Mapped[Optional["ProofMatrix"]] = relationship(  # noqa: F821
        "ProofMatrix",
        back_populates="violation",
        uselist=False,
        foreign_keys="[ProofMatrix.violation_id]",
        primaryjoin="Violation.id == ProofMatrix.violation_id",
    )
