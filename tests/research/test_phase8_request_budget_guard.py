"""Offline transport tests; no provider credentials or GPU."""
import asyncio
import httpx
import pytest
from scripts.research.phase8_request_budget_guard import (
    RequestBudgetGuard, RequestBudgetError, MAX_REQUEST_BYTES,
)

def req(**changes):
    body={"messages":[{"role":"user","content":"test"}],"max_tokens":2048}
    body.update(changes)
    return httpx.Request("POST","https://openrouter.ai/api/v1/chat/completions",json=body)

@pytest.mark.parametrize("limit",[2,3])
def test_request_count(limit):
    sent=[]
    async def go():
        guard=RequestBudgetGuard(upstream=httpx.MockTransport(lambda r:(sent.append(r),httpx.Response(200))[1]),max_requests=limit)
        try:
            for _ in range(limit):
                await guard.handle_async_request(req())
            with pytest.raises(RequestBudgetError):
                await guard.handle_async_request(req())
            assert guard.attempts==limit
        finally:
            await guard.aclose()
    asyncio.run(go())
    assert len(sent)==limit

@pytest.mark.parametrize("changes",[
    {"max_tokens":2049},
    {"messages":[{"role":"user","content":"x"*MAX_REQUEST_BYTES}]},
    {"messages":[{"role":"user","content":[{"type":"image_url","image_url":{"url":"private"}}]}]},
    {"plugins":[{"id":"web"}]},
])
def test_rejected_requests_never_reach_upstream(changes):
    sent=[]
    async def go():
        guard=RequestBudgetGuard(upstream=httpx.MockTransport(lambda r:(sent.append(r),httpx.Response(200))[1]),max_requests=2)
        try:
            with pytest.raises(RequestBudgetError):
                await guard.handle_async_request(req(**changes))
            with pytest.raises(RequestBudgetError):
                await guard.handle_async_request(req())
        finally:
            await guard.aclose()
    asyncio.run(go())
    assert not sent

def test_network_failure_consumes_attempt_and_stops():
    sent=[]
    def fail(r):
        sent.append(r)
        raise httpx.ConnectError("mock only")
    async def go():
        guard=RequestBudgetGuard(upstream=httpx.MockTransport(fail),max_requests=2)
        try:
            with pytest.raises(httpx.ConnectError):
                await guard.handle_async_request(req())
            with pytest.raises(RequestBudgetError):
                await guard.handle_async_request(req())
            assert guard.attempts==1
        finally:
            await guard.aclose()
    asyncio.run(go())
    assert len(sent)==1
