# tests/test_server.py
import asyncio
import json
import pytest
from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, TestClient
from claude_telegram.server import create_app
from claude_telegram.sessions import SessionManager


@pytest.fixture
def sessions():
    return SessionManager()


@pytest.fixture
def send_log():
    return []


@pytest.fixture
async def client(aiohttp_client, sessions, send_log):
    async def fake_send(msg, reply_markup=None, request_id=None):
        send_log.append({"msg": msg, "markup": reply_markup, "request_id": request_id})

    app = create_app(sessions, fake_send)
    return await aiohttp_client(app)


@pytest.mark.asyncio
async def test_session_start(client, sessions, send_log):
    resp = await client.post("/hooks/session-start", json={
        "session_id": "s1",
        "cwd": "/home/user/myproject",
        "hook_event_name": "SessionStart",
    })
    assert resp.status == 200
    assert sessions.get("s1") is not None
    assert sessions.get("s1")["project"] == "myproject"


@pytest.mark.asyncio
async def test_pre_tool_use_sends_message(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")

    async def approve_soon():
        await asyncio.sleep(0.1)
        for req_id, pending in sessions._pending.items():
            sessions.resolve_pending_approval(req_id, approved=True)

    asyncio.create_task(approve_soon())

    resp = await client.post("/hooks/pre-tool-use", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "echo hello"},
    })
    assert resp.status == 200
    body = await resp.json()
    assert body == {}
    assert len(send_log) >= 1
    assert "🟠 Claude Code" in send_log[0]["msg"]


@pytest.mark.asyncio
async def test_pre_tool_use_reject(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")

    async def reject_soon():
        await asyncio.sleep(0.1)
        for req_id in list(sessions._pending.keys()):
            sessions.resolve_pending_approval(req_id, approved=False)

    asyncio.create_task(reject_soon())

    resp = await client.post("/hooks/pre-tool-use", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "rm -rf /"},
    })
    assert resp.status == 200
    body = await resp.json()
    assert body["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.asyncio
async def test_post_tool_use_failure(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    resp = await client.post("/hooks/post-tool-use-failure", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "npm test"},
        "error_message": "Exit code 1",
    })
    assert resp.status == 200
    assert len(send_log) == 1
    assert "Error" in send_log[0]["msg"]


@pytest.mark.asyncio
async def test_stop_hook(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    resp = await client.post("/hooks/stop", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "hook_event_name": "Stop",
        "response_text": "Done implementing the feature.",
    })
    assert resp.status == 200
    assert len(send_log) == 1
    assert "Listo ✨" in send_log[0]["msg"]


@pytest.mark.asyncio
async def test_notification(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    resp = await client.post("/hooks/notification", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "notification_type": "permission_prompt",
    })
    assert resp.status == 200
    assert len(send_log) == 1


@pytest.mark.asyncio
async def test_muted_skips_notification(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    sessions.mute()
    resp = await client.post("/hooks/notification", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "notification_type": "idle_prompt",
    })
    assert resp.status == 200
    assert len(send_log) == 0


@pytest.mark.asyncio
async def test_muted_does_not_skip_approval(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    sessions.mute()

    async def approve_soon():
        await asyncio.sleep(0.1)
        for req_id in list(sessions._pending.keys()):
            sessions.resolve_pending_approval(req_id, approved=True)

    asyncio.create_task(approve_soon())

    resp = await client.post("/hooks/pre-tool-use", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "ls"},
    })
    assert resp.status == 200
    assert len(send_log) >= 1


@pytest.mark.asyncio
async def test_muted_does_not_skip_errors(client, sessions, send_log):
    sessions.register("s1", "/path/to/proj")
    sessions.mute()
    resp = await client.post("/hooks/post-tool-use-failure", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "npm test"},
        "error_message": "Exit code 1",
    })
    assert resp.status == 200
    assert len(send_log) == 1


@pytest.mark.asyncio
async def test_pre_tool_use_timeout(aiohttp_client, sessions, send_log):
    async def fake_send(msg, reply_markup=None, request_id=None):
        send_log.append({"msg": msg})

    app = create_app(sessions, fake_send, approval_timeout=1)
    client = await aiohttp_client(app)

    sessions.register("s1", "/path/to/proj")
    resp = await client.post("/hooks/pre-tool-use", json={
        "session_id": "s1",
        "cwd": "/path/to/proj",
        "tool_name": "Bash",
        "tool_input": {"command": "echo test"},
    })
    assert resp.status == 200
    body = await resp.json()
    assert body["hookSpecificOutput"]["permissionDecision"] == "ask"
