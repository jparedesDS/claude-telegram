"""HTTP server for Claude Code hook endpoints."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Callable, Awaitable

from aiohttp import web

from claude_telegram.formatter import Formatter
from claude_telegram.sessions import SessionManager
from claude_telegram.utils import project_name


def create_app(
    sessions: SessionManager,
    send_to_telegram: Callable[..., Awaitable[None]],
    approval_timeout: int = 120,
) -> web.Application:
    app = web.Application()

    async def handle_session_start(request: web.Request) -> web.Response:
        body = await request.json()
        session_id = body.get("session_id", "unknown")
        cwd = body.get("cwd", "unknown")
        sessions.register(session_id, cwd)
        return web.json_response({})

    async def handle_pre_tool_use(request: web.Request) -> web.Response:
        body = await request.json()
        session_id = body.get("session_id", "unknown")
        cwd = body.get("cwd", "unknown")
        tool_name = body.get("tool_name", "unknown")
        tool_input = body.get("tool_input", {})
        project = project_name(cwd)

        sessions._ensure_session(session_id, cwd)
        sessions.record_tool(session_id, cwd)
        sessions.get(session_id)["state"] = "waiting_approval"

        request_id = str(uuid.uuid4())
        event = sessions.create_pending_approval(request_id, session_id)

        msg = Formatter.approval(project, tool_name, tool_input)
        await send_to_telegram(msg, reply_markup=True, request_id=request_id)

        try:
            await asyncio.wait_for(event.wait(), timeout=approval_timeout)
        except asyncio.TimeoutError:
            sessions.remove_pending_approval(request_id)
            sessions.get(session_id)["state"] = "working"
            return web.json_response({
                "hookSpecificOutput": {
                    "permissionDecision": "ask",
                }
            })

        pending = sessions.get_pending_approval(request_id)
        approved = pending["approved"] if pending else False
        sessions.remove_pending_approval(request_id)
        sessions.record_approval(session_id, approved)

        session = sessions.get(session_id)
        if session:
            session["state"] = "working"

        if approved:
            return web.json_response({})
        else:
            return web.json_response({
                "hookSpecificOutput": {
                    "permissionDecision": "deny",
                    "permissionDecisionReason": "Rechazado desde Telegram",
                }
            })

    async def handle_post_tool_use_failure(request: web.Request) -> web.Response:
        body = await request.json()
        session_id = body.get("session_id", "unknown")
        cwd = body.get("cwd", "unknown")
        tool_name = body.get("tool_name", "unknown")
        tool_input = body.get("tool_input", {})
        error = body.get("error_message", "Unknown error")
        project = project_name(cwd)

        sessions._ensure_session(session_id, cwd)
        sessions.record_error(session_id)

        # Errors are always delivered, even when muted
        msg = Formatter.error(project, tool_name, tool_input, error)
        await send_to_telegram(msg)

        return web.json_response({})

    async def handle_notification(request: web.Request) -> web.Response:
        body = await request.json()
        session_id = body.get("session_id", "unknown")
        cwd = body.get("cwd", "unknown")
        notification_type = body.get("notification_type", "unknown")
        project = project_name(cwd)

        sessions._ensure_session(session_id, cwd)

        if not sessions.is_muted:
            msg = Formatter.notification(project, notification_type)
            await send_to_telegram(msg)

        return web.json_response({})

    async def handle_stop(request: web.Request) -> web.Response:
        body = await request.json()
        session_id = body.get("session_id", "unknown")
        cwd = body.get("cwd", "unknown")
        response_text = body.get("response_text", "")
        project = project_name(cwd)

        session = sessions.get(session_id)
        if session:
            duration = int(time.time() - session["start_time"])
            msg = Formatter.session_complete(
                project=project,
                duration_seconds=duration,
                tool_count=session["tool_count"],
                approved=session["approved"],
                rejected=session["rejected"],
                errors=session["errors"],
                summary=response_text[:200] if response_text else "",
            )
            if not sessions.is_muted:
                await send_to_telegram(msg)
            sessions.remove(session_id)

        return web.json_response({})

    app.router.add_post("/hooks/session-start", handle_session_start)
    app.router.add_post("/hooks/pre-tool-use", handle_pre_tool_use)
    app.router.add_post("/hooks/post-tool-use-failure", handle_post_tool_use_failure)
    app.router.add_post("/hooks/notification", handle_notification)
    app.router.add_post("/hooks/stop", handle_stop)

    return app
