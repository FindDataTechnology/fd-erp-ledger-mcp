"""工具边界的门 K 写闸（change enforce-line-token-scope-and-iat）。

判据对着**真实链路**：网关真实铸出的 `line:read` 票 → 中间件验票 → 身份进
ContextVar → 工具边界（`safe_tool`）按 annotations 判 → read 票调写工具被拒、
函数体不执行（不写库）。旧实现（中间件只挂身份、无人读 can_write）在第一条
用例上必红。
"""
from __future__ import annotations

import asyncio

import pytest

from fd_erp_ledger_mcp import auth
from fd_erp_ledger_mcp.line_token import (
    ENV_ISSUER,
    ENV_LINE,
    ENV_PEM,
    LINE_NAME,
    LineTokenIdentity,
)
from fd_erp_ledger_mcp.tooling import safe_tool
from tests.test_line_token import ISSUER, _PUB, mint

pytestmark = pytest.mark.no_db


def _ident(scope: tuple[str, ...]) -> LineTokenIdentity:
    return LineTokenIdentity(
        subject="caller-1", email=None, scope=scope, source=LINE_NAME,
        expires_at=1, jti="j-1",
    )


def _call_with(fn, identity):
    token = auth._IDENTITY.set(identity)
    try:
        return fn()
    finally:
        auth._IDENTITY.reset(token)


# --------------------------------------------------------- 工具边界本身


def test_write_tool_denied_for_read_token():
    calls: list[int] = []

    def post_event() -> dict:
        calls.append(1)
        return {"ok": True}

    result = _call_with(safe_tool(post_event), _ident(("line:read",)))
    assert calls == [], "read 票不得执行写工具函数体（不写库）"
    assert result["ok"] is False
    assert result["error"]["code"] == "WRITE_SCOPE_REQUIRED"


def test_write_tool_allowed_for_write_token():
    def post_event() -> dict:
        return {"ok": True}

    result = _call_with(safe_tool(post_event), _ident(("line:read", "line:write")))
    assert result["ok"] is True


def test_write_tool_allowed_without_line_identity():
    """共享钥匙 / 无门 / stdio 路径不带门 K 身份，行为不变。"""

    def post_event() -> dict:
        return {"ok": True}

    assert _call_with(safe_tool(post_event), None)["ok"] is True


def test_read_tool_still_allowed_for_read_token():
    def query_balance() -> dict:
        return {"ok": True}

    assert _call_with(safe_tool(query_balance), _ident(("line:read",)))["ok"] is True


# ------------------------------------------------- 真链路：中间件 → 工具边界


def _run_middleware(token: str, downstream):
    sent: list[dict] = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "path": "/mcp",
        "headers": [(b"authorization", f"Bearer {token}".encode())],
    }
    asyncio.run(auth.BearerAuthMiddleware(downstream)(scope, receive, send))
    return sent


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv(auth.ENV_TOKEN, raising=False)
    for env in (ENV_ISSUER, ENV_LINE, ENV_PEM):
        monkeypatch.delenv(env, raising=False)
    yield


def _enable_line_track(monkeypatch):
    monkeypatch.setenv(ENV_ISSUER, ISSUER)
    monkeypatch.setenv(ENV_LINE, LINE_NAME)
    monkeypatch.setenv(ENV_PEM, _PUB)


def test_real_read_ticket_is_denied_at_tool_boundary(monkeypatch):
    """端到端（去掉 HTTP 传输）：真实 line:read 票 → 写工具被拒。"""
    _enable_line_track(monkeypatch)
    calls: list[int] = []

    def post_event() -> dict:
        calls.append(1)
        return {"ok": True}

    wrapped = safe_tool(post_event)
    seen: dict = {}

    async def downstream(scope, receive, send):
        seen["identity"] = auth.current_identity()
        seen["result"] = wrapped()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    _run_middleware(mint(scope="line:read"), downstream)

    assert seen["identity"] is not None, "中间件没把身份交给工具边界 = 接线断"
    assert calls == []
    assert seen["result"]["error"]["code"] == "WRITE_SCOPE_REQUIRED"
