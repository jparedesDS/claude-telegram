"""Session tracking and pending approval management."""
from __future__ import annotations
import asyncio
import time
from claude_telegram.utils import project_name

class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[str, dict] = {}
        self._pending: dict[str, dict] = {}
        self._muted: bool = False
        self._mute_until: float | None = None

    def register(self, session_id: str, cwd: str) -> None:
        self._sessions[session_id] = {
            "session_id": session_id, "cwd": cwd,
            "project": project_name(cwd), "start_time": time.time(),
            "tool_count": 0, "approved": 0, "rejected": 0,
            "errors": 0, "state": "working",
        }

    def get(self, session_id: str) -> dict | None:
        return self._sessions.get(session_id)

    def _ensure_session(self, session_id: str, cwd: str | None = None) -> None:
        if session_id not in self._sessions:
            self.register(session_id, cwd or "unknown")

    def record_tool(self, session_id: str, cwd: str | None = None) -> None:
        self._ensure_session(session_id, cwd)
        self._sessions[session_id]["tool_count"] += 1

    def record_approval(self, session_id: str, approved: bool) -> None:
        self._ensure_session(session_id)
        if approved:
            self._sessions[session_id]["approved"] += 1
        else:
            self._sessions[session_id]["rejected"] += 1

    def record_error(self, session_id: str) -> None:
        self._ensure_session(session_id)
        self._sessions[session_id]["errors"] += 1
        self._sessions[session_id]["state"] = "error"

    def list_active(self) -> list[dict]:
        now = time.time()
        return [{
            "session_id": s["session_id"], "project": s["project"],
            "duration": int(now - s["start_time"]), "state": s["state"],
            "tool_count": s["tool_count"], "approved": s["approved"],
            "rejected": s["rejected"], "errors": s["errors"],
        } for s in self._sessions.values()]

    def remove(self, session_id: str) -> dict | None:
        return self._sessions.pop(session_id, None)

    def create_pending_approval(self, request_id: str, session_id: str) -> asyncio.Event:
        event = asyncio.Event()
        self._pending[request_id] = {"session_id": session_id, "event": event, "resolved": False, "approved": False}
        return event

    def get_pending_approval(self, request_id: str) -> dict | None:
        return self._pending.get(request_id)

    def resolve_pending_approval(self, request_id: str, approved: bool) -> None:
        pending = self._pending.get(request_id)
        if pending:
            pending["resolved"] = True
            pending["approved"] = approved
            pending["event"].set()

    def remove_pending_approval(self, request_id: str) -> None:
        self._pending.pop(request_id, None)

    @property
    def is_muted(self) -> bool:
        if self._mute_until and time.time() > self._mute_until:
            self._muted = False
            self._mute_until = None
        return self._muted

    def mute(self, duration_seconds: int | None = None) -> None:
        self._muted = True
        if duration_seconds:
            self._mute_until = time.time() + duration_seconds

    def unmute(self) -> None:
        self._muted = False
        self._mute_until = None
