"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enums
    document_status_enum = sa.Enum(
        "uploaded", "parsing", "ready", "evaluating", "complete", "error",
        name="document_status"
    )
    violation_severity_enum = sa.Enum(
        "critical", "high", "medium", "low", "info",
        name="violation_severity"
    )

    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # schema_rulebooks
    op.create_table(
        "schema_rulebooks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("rules", postgresql.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # documents
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("original_filename", sa.String(512), nullable=False),
        sa.Column("file_path", sa.String(1024), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", document_status_enum, nullable=False, server_default="uploaded"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("rulebook_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["rulebook_id"], ["schema_rulebooks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documents_status", "documents", ["status"])
    op.create_index("ix_documents_file_hash", "documents", ["file_hash"])

    # proof_matrices created before violations; violations FK references proof_matrices NOT needed
    # since Violation no longer has proof_matrix_id column (ProofMatrix owns the FK).
    op.create_table(
        "proof_matrices",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("violation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_id", sa.String(128), nullable=False),
        sa.Column("document_hash", sa.String(64), nullable=False),
        sa.Column("chunk_hash", sa.String(64), nullable=False),
        sa.Column("rule_snapshot", postgresql.JSON(), nullable=False),
        sa.Column("bbox_snapshot", postgresql.JSON(), nullable=False),
        sa.Column("page_snapshot_hash", sa.String(64), nullable=False),
        sa.Column("composite_hash", sa.String(64), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("algorithm", sa.String(64), nullable=False, server_default="HMAC-SHA256-v1"),
        sa.Column("nonce", sa.String(64), nullable=False),
        sa.Column("signature", sa.String(64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_proof_matrices_composite_hash", "proof_matrices", ["composite_hash"], unique=True)

    # violations
    op.create_table(
        "violations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_id", sa.String(128), nullable=False),
        sa.Column("rule_name", sa.String(256), nullable=False),
        sa.Column("severity", violation_severity_enum, nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("bbox", postgresql.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_violations_document_severity", "violations", ["document_id", "severity"])
    op.create_index("ix_violations_document_rule", "violations", ["document_id", "rule_id"])
    op.create_index("ix_violations_page_number", "violations", ["page_number"])

    # FK from proof_matrices to violations and documents
    op.create_foreign_key(
        "fk_proof_matrices_violation_id",
        "proof_matrices", "violations",
        ["violation_id"], ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_proof_matrices_document_id",
        "proof_matrices", "documents",
        ["document_id"], ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_proof_matrices_document_id", "proof_matrices", type_="foreignkey")
    op.drop_constraint("fk_proof_matrices_violation_id", "proof_matrices", type_="foreignkey")
    op.drop_table("violations")
    op.drop_table("proof_matrices")
    op.drop_table("documents")
    op.drop_table("schema_rulebooks")
    op.execute("DROP TYPE IF EXISTS document_status")
    op.execute("DROP TYPE IF EXISTS violation_severity")
