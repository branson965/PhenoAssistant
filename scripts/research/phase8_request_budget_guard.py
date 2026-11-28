"""Prospective transport guard: request count and serialized size, not tokenizer proof.

No scientific method change. No approval or network access on import.
The external dedicated non-resetting credit cap remains essential.
"""
from __future__ import annotations

import asyncio
import json
import httpx

MAX_REQUEST_BYTES = 24576
PLANNING_INPUT_TOKENS = 32768
MIN_TRIAL_RESERVE_USD = "0.07"

class RequestBudgetError(ValueError):
    pass

class RequestBudgetGuard(httpx.AsyncBaseTransport):
    def __init__(self, *, upstream: httpx.AsyncBaseTransport, max_requests: int):
        if type(max_requests) is not int or max_requests not in (2, 3):
            raise RequestBudgetError("invalid request allowance")
        self.upstream = upstream
        self.max_requests = max_requests
        self.attempts = 0
        self.blocked = False
        self._lock = asyncio.Lock()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        async with self._lock:
            try:
                if self.blocked or self.attempts >= self.max_requests:
                    raise RequestBudgetError("request allowance exhausted")
                if (request.method != "POST" or request.url.scheme != "https"
                        or request.url.host != "openrouter.ai"
                        or request.url.path != "/api/v1/chat/completions"):
                    raise RequestBudgetError("unexpected request destination")
                raw = request.content
                if len(raw) > MAX_REQUEST_BYTES:
                    raise RequestBudgetError("serialized request exceeds byte allowance")
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise RequestBudgetError("invalid request object")
                if any(body.get(k) for k in ("plugins", "web_search_options", "modalities", "audio")):
                    raise RequestBudgetError("additional billable feature not permitted")
                ceiling = body.get("max_tokens")
                if type(ceiling) is not int or not 1 <= ceiling <= 2048:
                    raise RequestBudgetError("output allowance invalid")
                messages = body.get("messages")
                if not isinstance(messages, list) or not messages:
                    raise RequestBudgetError("missing messages")
                for msg in messages:
                    if not isinstance(msg, dict):
                        raise RequestBudgetError("invalid message")
                    c = msg.get("content")
                    if c is not None and not isinstance(c, str):
                        if not isinstance(c, list) or not all(
                            isinstance(p, dict) and p.get("type") == "text"
                            and isinstance(p.get("text"), str)
                            for p in c
                        ):
                            raise RequestBudgetError("non-text message content")
            except Exception:
                self.blocked = True
                raise
            self.attempts += 1  # before network, including unknown-billing attempts
            try:
                response = await self.upstream.handle_async_request(request)
            except BaseException:
                self.blocked = True
                raise
            if response.status_code != 200:
                self.blocked = True
            return response

    async def aclose(self):
        await self.upstream.aclose()
