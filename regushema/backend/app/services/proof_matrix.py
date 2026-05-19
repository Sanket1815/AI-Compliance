from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timezone

import structlog

from app.config import settings
from app.models.document import Document
from app.models.proof_matrix import ProofMatrix
from app.models.violation import Violation
from app.utils.crypto import sha256_bytes, sha256_str

log = structlog.get_logger()


class ProofMatrixService:
    def generate(
        self,
        document: Document,
        violation: Violation,
        rule: "RuleDefinition",  # type: ignore[name-defined]  # noqa: F821
        file_bytes: bytes,
        page_image_bytes: bytes,
    ) -> ProofMatrix:
        document_hash = sha256_bytes(file_bytes)
        chunk_hash = sha256_bytes(violation.raw_text.encode("utf-8"))
        rule_snapshot_str = json.dumps(rule.model_dump(), sort_keys=True)
        bbox_snapshot_str = json.dumps(violation.bbox, sort_keys=True)
        page_snapshot_hash = sha256_bytes(page_image_bytes)
        nonce = secrets.token_hex(32)

        composite_parts = "|".join(
            [
                document_hash,
                chunk_hash,
                sha256_str(rule_snapshot_str),
                sha256_str(bbox_snapshot_str),
                page_snapshot_hash,
            ]
        )
        composite_hash = sha256_str(composite_parts)

        signature = hmac.new(
            key=settings.PROOF_MATRIX_SECRET.encode("utf-8"),
            msg=(composite_hash + nonce).encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        proof = ProofMatrix(
            id=uuid.uuid4(),
            violation_id=violation.id,
            document_id=document.id,
            rule_id=rule.id,
            document_hash=document_hash,
            chunk_hash=chunk_hash,
            rule_snapshot=rule.model_dump(),
            bbox_snapshot=violation.bbox,
            page_snapshot_hash=page_snapshot_hash,
            composite_hash=composite_hash,
            timestamp=datetime.now(timezone.utc),
            algorithm="HMAC-SHA256-v1",
            nonce=nonce,
            signature=signature,
        )
        return proof

    def verify(self, proof: ProofMatrix) -> bool:
        try:
            rule_snapshot_str = json.dumps(proof.rule_snapshot, sort_keys=True)
            bbox_snapshot_str = json.dumps(proof.bbox_snapshot, sort_keys=True)

            composite_parts = "|".join(
                [
                    proof.document_hash,
                    proof.chunk_hash,
                    sha256_str(rule_snapshot_str),
                    sha256_str(bbox_snapshot_str),
                    proof.page_snapshot_hash,
                ]
            )
            expected_composite = sha256_str(composite_parts)
            if expected_composite != proof.composite_hash:
                return False

            expected_sig = hmac.new(
                key=settings.PROOF_MATRIX_SECRET.encode("utf-8"),
                msg=(proof.composite_hash + proof.nonce).encode("utf-8"),
                digestmod=hashlib.sha256,
            ).hexdigest()

            return hmac.compare_digest(expected_sig, proof.signature)
        except Exception as exc:
            log.error("proof_verify_error", proof_id=str(proof.id), error=str(exc))
            return False
