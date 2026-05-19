from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any

import structlog

from app.workers.celery_app import celery_app

log = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def run_document_evaluation(self, document_id: str, rulebook_id: str) -> dict:
    """Celery task that runs the full AI evaluation pipeline for a document."""
    try:
        return asyncio.run(_async_run_evaluation(self, document_id, rulebook_id))
    except Exception as exc:
        log.error(
            "celery_task_error",
            document_id=document_id,
            error=str(exc),
            attempt=self.request.retries,
        )
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            asyncio.run(_mark_document_error(document_id, str(exc)))
            return {"status": "error", "error": str(exc)}


async def _async_run_evaluation(task: Any, document_id: str, rulebook_id: str) -> dict:
    from app.config import settings
    from app.database import AsyncSessionLocal
    from app.models.document import Document
    from app.models.schema_rulebook import SchemaRulebook
    from app.services.agent_runner import AgentEvent, AgentRunner

    import redis.asyncio as aioredis

    redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    channel = f"eval:{document_id}"

    async with AsyncSessionLocal() as session:
        from sqlalchemy import select

        doc_result = await session.execute(
            select(Document).where(Document.id == document_id)
        )
        document = doc_result.scalar_one_or_none()
        if not document:
            raise ValueError(f"Document {document_id} not found")

        rb_result = await session.execute(
            select(SchemaRulebook).where(SchemaRulebook.id == rulebook_id)
        )
        rulebook = rb_result.scalar_one_or_none()
        if not rulebook:
            raise ValueError(f"Rulebook {rulebook_id} not found")

        document.status = "evaluating"
        session.add(document)
        await session.flush()

        async def publish_event(event: AgentEvent) -> None:
            try:
                await redis_client.publish(channel, event.to_json())
            except Exception as exc:
                log.warning("redis_publish_error", error=str(exc))

        runner = AgentRunner()
        summary = await runner.run_evaluation(document, rulebook, publish_event, session)

        document.status = "complete"
        session.add(document)
        await session.commit()

    await redis_client.aclose()
    return {
        "status": "complete",
        "document_id": document_id,
        "violations_found": summary.violations_found,
    }


async def _mark_document_error(document_id: str, error_message: str) -> None:
    from app.database import AsyncSessionLocal
    from app.models.document import Document
    from sqlalchemy import select

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        if document:
            document.status = "error"
            document.error_message = error_message[:1024]
            session.add(document)
            await session.commit()
