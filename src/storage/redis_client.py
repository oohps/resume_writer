from __future__ import annotations

import json
import logging
from typing import Any

import redis

from src.config import get_config

logger = logging.getLogger(__name__)

_client: redis.Redis | None = None
_available: bool | None = None


def _get_client() -> redis.Redis | None:
    global _client, _available
    if _available is False:
        return None
    if _client is not None:
        return _client

    cfg = get_config().redis
    try:
        _client = redis.Redis(
            host=cfg.host,
            port=cfg.port,
            db=cfg.db,
            password=cfg.password,
            decode_responses=True,
            socket_connect_timeout=2,
        )
        _client.ping()
        _available = True
        return _client
    except (redis.ConnectionError, redis.TimeoutError, OSError):
        logger.warning("Redis unavailable, state persistence disabled")
        _available = False
        _client = None
        return None


def is_available() -> bool:
    _get_client()
    return _available is True


def save_state(thread_id: str, state: dict[str, Any]) -> None:
    client = _get_client()
    if client is None:
        return

    key = f"resume:state:{thread_id}"
    cfg = get_config()
    serializable = {
        "thread_id": state.get("thread_id", thread_id),
        "current_stage": state.get("current_stage", ""),
        "mode": state.get("mode", "collecting"),
        "resume_data": state.get("resume_data", {}),
        "pending_data": state.get("pending_data"),
        "stage_status": state.get("stage_status", {}),
        "awaiting_more": state.get("awaiting_more", False),
    }
    try:
        client.set(key, json.dumps(serializable, ensure_ascii=False), ex=cfg.redis.state_ttl)
    except (redis.ConnectionError, redis.TimeoutError):
        logger.debug("Redis save failed", exc_info=True)


def load_state(thread_id: str) -> dict[str, Any] | None:
    client = _get_client()
    if client is None:
        return None

    key = f"resume:state:{thread_id}"
    try:
        data = client.get(key)
        if data is None:
            return None
        return json.loads(data)
    except (redis.ConnectionError, redis.TimeoutError):
        logger.debug("Redis load failed", exc_info=True)
        return None


def delete_state(thread_id: str) -> None:
    client = _get_client()
    if client is None:
        return
    key = f"resume:state:{thread_id}"
    try:
        client.delete(key)
    except (redis.ConnectionError, redis.TimeoutError):
        logger.debug("Redis delete failed", exc_info=True)
