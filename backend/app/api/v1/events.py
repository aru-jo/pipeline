"""Server-Sent Events endpoint.

Clients connect to /api/v1/events/stream and receive real-time job notifications
via Redis pub/sub.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator

import structlog
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.notifications.sse_publisher import _CHANNEL

logger = structlog.get_logger(__name__)
router = APIRouter()


async def _event_generator() -> AsyncGenerator[str, None]:
    from app.redis_client import get_redis

    redis = get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(_CHANNEL)

    try:
        # Send a keep-alive immediately so the client knows we're connected
        yield "data: {\"type\": \"connected\"}\n\n"

        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=30.0)
            if message and message.get("type") == "message":
                data = message.get("data", "")
                yield f"data: {data}\n\n"
            else:
                # Keep-alive heartbeat every 30s
                yield ": heartbeat\n\n"
            await asyncio.sleep(0.1)
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(_CHANNEL)
        await pubsub.aclose()


@router.get("/stream")
async def sse_stream() -> StreamingResponse:
    """Server-Sent Events stream for real-time job notifications."""
    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
