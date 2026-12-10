# SPDX-License-Identifier: Apache-2.0
"""Mac mini telemetry -- proxies the Mac mini's own read-only telemetry server (scripts repo,
docling/mini/telemetry.py, port 5009 on the LAN): chip, CPU load, memory, Apple GPU load, and a per-core
CPU history in the same shape as this app's /api/cpu-history.

The Mac mini serves the three Granite document models (rack M5). Its address stays in .env
(MAC_MINI_TELEMETRY_URL) and never reaches the page. Never fabricates a reading: unset or unreachable
reports {"error": ...}, and the page says so.
"""

from __future__ import annotations

import os
import time
from typing import Dict, Tuple

import requests

_CACHE_TTL_SECONDS = 2.0
_cache: Dict[str, Tuple[float, dict]] = {}


def _get(path: str) -> dict:
    base = os.getenv("MAC_MINI_TELEMETRY_URL", "").strip().rstrip("/")
    if not base:
        return {"error": "MAC_MINI_TELEMETRY_URL is not set"}
    now = time.monotonic()
    hit = _cache.get(path)
    if hit and now - hit[0] < _CACHE_TTL_SECONDS:
        return hit[1]
    try:
        resp = requests.get(base + path, timeout=3)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        data = {"error": str(exc)}
    _cache[path] = (now, data)
    return data


def telemetry() -> dict:
    return _get("/telemetry")


def cpu_history() -> dict:
    data = _get("/cpu-history")
    if "error" in data:
        return {"available": False, "reason": "Mac mini telemetry unreachable"}
    return data
