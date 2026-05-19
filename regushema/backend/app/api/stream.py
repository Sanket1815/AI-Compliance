from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

import structlog
from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from app.config import settings

log = structlog.get_logger()
router = APIRouter(prefix="/api/stream", tags=["stream"])


@router.get("/{document_id}")
async def stream_evaluation(document_id: str, request: Request) -> EventSourceResponse:
    return EventSourceResponse(
        _event_generator(document_id, request),
        media_type="text/event-stream",
    )


async def _event_generator(
    document_id: str, request: Request
) -> AsyncGenerator[dict, None]:
    import redis.asyncio as aioredis

    redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    channel = f"eval:{document_id}"

    try:
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(channel)

        heartbeat_task = asyncio.create_task(_heartbeat())
        heartbeat_interval = 15

        while True:
            if await request.is_disconnected():
                log.info("sse_client_disconnected", document_id=document_id)
                break

            message = await asyncio.wait_for(pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0), timeout=2.0)

            if message and message["type"] == "message":
                raw_data = message["data"]
                yield {"data": raw_data}

                try:
                    event = json.loads(raw_data)
                    if event.get("event_type") in ("evaluation_complete", "error"):
                        break
                except (json.JSONDecodeError, KeyError):
                    pass
            else:
                # Send heartbeat to keep connection alive
                yield {"event": "heartbeat", "data": "ping"}

    except asyncio.CancelledError:
        pass
    except Exception as exc:
        log.error("sse_stream_error", document_id=document_id, error=str(exc))
        yield {"event": "error", "data": json.dumps({"message": str(exc)})}
    finally:
        try:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await redis_client.aclose()
        except Exception:
            pass


async def _heartbeat() -> None:
    while True:
        await asyncio.sleep(15)
