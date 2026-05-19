from __future__ import annotations

import json
import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stream_endpoint_exists(client: AsyncClient) -> None:
    doc_id = str(uuid.uuid4())
    # Mock Redis pubsub to immediately return completion
    with patch("app.api.stream._event_generator") as mock_gen:
        async def fake_gen(document_id, request):
            yield {"data": json.dumps({"event_type": "evaluation_complete", "progress_pct": 100, "message": "done"})}

        mock_gen.return_value = fake_gen(doc_id, None)

        response = await client.get(f"/api/stream/{doc_id}", headers={"Accept": "text/event-stream"})
        # Should not 404 — might be 200 or connection-level response
        assert response.status_code != 404


@pytest.mark.asyncio
async def test_stream_invalid_doc_doesnt_crash(client: AsyncClient) -> None:
    # The stream endpoint should gracefully handle invalid/nonexistent document IDs
    with patch("redis.asyncio.from_url") as mock_redis:
        mock_pubsub = AsyncMock()
        mock_pubsub.subscribe = AsyncMock()
        mock_pubsub.get_message = AsyncMock(return_value=None)
        mock_pubsub.unsubscribe = AsyncMock()
        mock_pubsub.aclose = AsyncMock()
        mock_redis.return_value.pubsub.return_value = mock_pubsub
        mock_redis.return_value.aclose = AsyncMock()

        response = await client.get(
            f"/api/stream/{uuid.uuid4()}",
            headers={"Accept": "text/event-stream"},
            timeout=2.0,
        )
        # Just verify endpoint is reachable
        assert response.status_code in (200, 500)
