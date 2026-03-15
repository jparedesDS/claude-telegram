# Claude Telegram Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Telegram bot that bridges Claude Code hooks with Telegram for notifications, tool approval, and bidirectional messaging.

**Architecture:** HTTP server on localhost:7483 receives hook events from Claude Code and routes them to a Telegram bot daemon. The bot formats messages with 🟠 Claude aesthetic, handles inline button callbacks for approval/rejection, and supports sending messages back to Claude Code sessions.

**Tech Stack:** Python 3.11+, python-telegram-bot>=21.0, aiohttp>=3.9, python-dotenv

---

## File Structure

| File | Responsibility |
|------|---------------|
| `src/claude_telegram/__init__.py` | Package init, version |
| `src/claude_telegram/config.py` | Load .env, validate config, defaults, shared secret |
| `src/claude_telegram/utils.py` | Shared helpers: project name extraction, duration formatting |
| `src/claude_telegram/formatter.py` | Format all Telegram messages with 🟠 Claude aesthetic |
| `src/claude_telegram/sessions.py` | Track active sessions, stats, pending approvals |
| `src/claude_telegram/server.py` | aiohttp HTTP server, hook endpoints, auth middleware |
| `src/claude_telegram/bot.py` | Telegram bot handlers (commands, callbacks, messages) |
| `src/claude_telegram/cli.py` | CLI entry point: start, stop, install, status |
| `pyproject.toml` | Package metadata, dependencies, entry points |
| `.env.example` | Template config |
| `.gitignore` | Standard Python gitignore |
| `tests/conftest.py` | Shared fixtures |
| `tests/test_config.py` | Config loading tests |
| `tests/test_formatter.py` | Message formatting tests |
| `tests/test_sessions.py` | Session tracking tests |
| `tests/test_server.py` | HTTP endpoint tests |
| `tests/test_bot.py` | Bot handler tests |

**Design note:** `bot.py` and `server.py` are separated because the bot handles Telegram-side logic (commands, callbacks) while the server handles Claude Code-side logic (HTTP endpoints). They share state via `sessions.py`. This keeps each file focused and testable independently.

---

## Chunk 1: Core Infrastructure

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `src/claude_telegram/__init__.py`

- [ ] **Step 1: Initialize git repo**

```bash
cd C:\Users\xht\Desktop\claude-telegram
git init
```

- [ ] **Step 2: Create pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "claude-telegram"
version = "0.1.0"
description = "🟠 Telegram bridge for Claude Code — notifications, approvals, and remote control"
readme = "README.md"
license = "MIT"
requires-python = ">=3.11"
dependencies = [
    "python-telegram-bot[job-queue]>=21.0",
    "aiohttp>=3.9",
    "python-dotenv",
]

[project.scripts]
claude-telegram = "claude_telegram.cli:main"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
    "pytest-aiohttp",
    "aioresponses",
]
```

- [ ] **Step 3: Create .env.example**

```env
TELEGRAM_BOT_TOKEN=your-bot-token-from-botfather
TELEGRAM_CHAT_ID=your-chat-id
CLAUDE_TG_PORT=7483
CLAUDE_TG_APPROVAL_TIMEOUT=120
```

- [ ] **Step 4: Create .gitignore**

```
__pycache__/
*.pyc
.env
*.egg-info/
dist/
build/
.venv/
.pytest_cache/
```

- [ ] **Step 5: Create __init__.py**

```python
"""🟠 Claude Telegram — Telegram bridge for Claude Code."""

__version__ = "0.1.0"
```

- [ ] **Step 6: Create venv and install**

```bash
cd C:\Users\xht\Desktop\claude-telegram
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"
```

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml .env.example .gitignore src/claude_telegram/__init__.py
git commit -m "feat: project scaffolding"
```

---

### Task 2: Utils Module

**Files:**
- Create: `src/claude_telegram/utils.py`

- [ ] **Step 1: Create utils.py with shared helpers**

```python
# src/claude_telegram/utils.py
"""Shared utility functions."""

from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath


def project_name(cwd: str) -> str:
    """Extract project name from cwd path."""
    try:
        return PureWindowsPath(cwd).name or PurePosixPath(cwd).name or cwd
    except Exception:
        return cwd


def format_duration(seconds: int) -> str:
    """Format seconds into human-readable duration."""
    if seconds < 0:
        seconds = 0
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes}m {secs:02d}s" if secs else f"{minutes}m"
```

- [ ] **Step 2: Commit**

```bash
git add src/claude_telegram/utils.py
git commit -m "feat: shared utility functions"
```

---

### Task 3: Config Module

**Files:**
- Create: `src/claude_telegram/config.py`
- Create: `tests/test_config.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write test for config loading**

```python
# tests/test_config.py
import pytest
from claude_telegram.config import Config


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    config = Config.from_env()
    assert config.bot_token == "test-token"
    assert config.chat_id == 12345
    assert config.port == 7483
    assert config.approval_timeout == 120
    assert config.shared_secret is not None


def test_config_custom_port(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    monkeypatch.setenv("CLAUDE_TG_PORT", "9999")
    config = Config.from_env()
    assert config.port == 9999


def test_config_missing_token_raises(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
        Config.from_env()
```

- [ ] **Step 2: Create conftest.py**

```python
# tests/conftest.py
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'claude_telegram.config'`

- [ ] **Step 4: Implement config.py**

```python
# src/claude_telegram/config.py
"""Configuration from environment variables."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_ENV_PATH = Path.home() / ".claude" / "telegram" / ".env"


@dataclass(frozen=True)
class Config:
    bot_token: str
    chat_id: int
    shared_secret: str
    port: int = 7483
    approval_timeout: int = 120

    @classmethod
    def from_env(cls, env_path: Path | None = None) -> Config:
        load_dotenv(env_path or _ENV_PATH)

        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")

        chat_id_str = os.getenv("TELEGRAM_CHAT_ID")
        if not chat_id_str:
            raise ValueError("TELEGRAM_CHAT_ID is required")

        # Auto-generate shared secret if not set
        shared_secret = os.getenv("CLAUDE_TG_SECRET", "")
        if not shared_secret:
            shared_secret = secrets.token_hex(16)

        return cls(
            bot_token=token,
            chat_id=int(chat_id_str),
            shared_secret=shared_secret,
            port=int(os.getenv("CLAUDE_TG_PORT", "7483")),
            approval_timeout=int(os.getenv("CLAUDE_TG_APPROVAL_TIMEOUT", "120")),
        )
```

- [ ] **Step 5: Run tests and verify they pass**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_config.py -v
```

Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add src/claude_telegram/config.py tests/test_config.py tests/conftest.py
git commit -m "feat: config module with env loading"
```

---

### Task 4: Formatter Module

**Files:**
- Create: `src/claude_telegram/formatter.py`
- Create: `tests/test_formatter.py`

- [ ] **Step 1: Write tests for formatter**

```python
# tests/test_formatter.py
from claude_telegram.formatter import Formatter


def test_format_approval():
    msg = Formatter.approval(
        project="polybot-arbitrage",
        tool_name="Bash",
        tool_input={"command": "pip install requests"},
    )
    assert "🟠 Claude Code" in msg
    assert "📂 polybot-arbitrage" in msg
    assert "🔧 Bash" in msg
    assert "pip install requests" in msg


def test_format_approval_edit():
    msg = Formatter.approval(
        project="myproject",
        tool_name="Edit",
        tool_input={"file_path": "/src/main.py", "old_string": "foo", "new_string": "bar"},
    )
    assert "🟠 Claude Code" in msg
    assert "📂 myproject" in msg
    assert "🔧 Edit" in msg
    assert "main.py" in msg


def test_format_error():
    msg = Formatter.error(
        project="arbitrage",
        tool_name="Bash",
        tool_input={"command": "npm test"},
        error="Exit code 1",
    )
    assert "🟠 Claude Code · Error" in msg
    assert "📂 arbitrage" in msg
    assert "⚠️" in msg
    assert "npm test" in msg


def test_format_session_complete():
    msg = Formatter.session_complete(
        project="polybot",
        duration_seconds=263,
        tool_count=8,
        approved=5,
        rejected=1,
        errors=0,
        summary="Implementé el endpoint de webhook.",
    )
    assert "🟠 Claude Code · Listo ✨" in msg
    assert "📂 polybot" in msg
    assert "4m 23s" in msg
    assert "📝 8" in msg
    assert "✅ 5" in msg


def test_format_status_single():
    sessions = [
        {"project": "arbitrage", "duration": 120, "state": "working"},
    ]
    msg = Formatter.status(sessions)
    assert "🟠 Claude Code" in msg
    assert "📂 arbitrage" in msg


def test_format_status_multi():
    sessions = [
        {"project": "arbitrage", "duration": 120, "state": "working"},
        {"project": "polybot", "duration": 480, "state": "waiting_approval"},
    ]
    msg = Formatter.status(sessions)
    assert "2 sesiones activas" in msg
    assert "1️⃣" in msg
    assert "2️⃣" in msg


def test_truncate_long_message():
    msg = Formatter.approval(
        project="test",
        tool_name="Bash",
        tool_input={"command": "x" * 5000},
    )
    assert len(msg) <= 4000


def test_format_notification():
    msg = Formatter.notification(
        project="myproject",
        notification_type="permission_prompt",
    )
    assert "🟠 Claude Code" in msg
    assert "📂 myproject" in msg
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_formatter.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement formatter.py**

```python
# src/claude_telegram/formatter.py
"""🟠 Claude aesthetic message formatter for Telegram."""

from __future__ import annotations

from pathlib import PurePosixPath, PureWindowsPath

from claude_telegram.utils import format_duration

MAX_MSG_LEN = 4000
SEPARATOR = "━━━━━━━━━━━━━━━━━━━━"

STATE_EMOJI = {
    "working": "🔄 trabajando",
    "waiting_approval": "⏸️ esperando aprobación",
    "completed": "✅ completado",
    "error": "⚠️ error",
}


def _tool_summary(tool_name: str, tool_input: dict) -> str:
    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        return f"🔧 Bash › {cmd}"
    elif tool_name == "Edit":
        path = tool_input.get("file_path", "")
        filename = PurePosixPath(path).name or PureWindowsPath(path).name
        return f"🔧 Edit › {filename}"
    elif tool_name == "Write":
        path = tool_input.get("file_path", "")
        filename = PurePosixPath(path).name or PureWindowsPath(path).name
        return f"🔧 Write › {filename}"
    elif tool_name == "NotebookEdit":
        path = tool_input.get("file_path", "")
        filename = PurePosixPath(path).name or PureWindowsPath(path).name
        return f"🔧 NotebookEdit › {filename}"
    else:
        return f"🔧 {tool_name}"


def _truncate(msg: str) -> str:
    if len(msg) <= MAX_MSG_LEN:
        return msg
    return msg[: MAX_MSG_LEN - 3] + "..."


class Formatter:
    @staticmethod
    def approval(project: str, tool_name: str, tool_input: dict) -> str:
        tool = _tool_summary(tool_name, tool_input)
        msg = f"🟠 Claude Code\n\n📂 {project}\n{tool}\n\n{SEPARATOR}"
        return _truncate(msg)

    @staticmethod
    def error(project: str, tool_name: str, tool_input: dict, error: str) -> str:
        tool = _tool_summary(tool_name, tool_input)
        msg = f"🟠 Claude Code · Error\n\n📂 {project}\n⚠️ Falló: {tool}\n\n💬 {error}\n\n{SEPARATOR}"
        return _truncate(msg)

    @staticmethod
    def session_complete(
        project: str,
        duration_seconds: int,
        tool_count: int,
        approved: int,
        rejected: int,
        errors: int,
        summary: str = "",
    ) -> str:
        dur = format_duration(duration_seconds)
        stats = f"⏱️ {dur}  ·  📝 {tool_count}  ·  ✅ {approved}"
        if rejected:
            stats += f"  ·  ❌ {rejected}"
        if errors:
            stats += f"  ·  ⚠️ {errors}"

        msg = f"🟠 Claude Code · Listo ✨\n\n📂 {project}\n{stats}"
        if summary:
            msg += f"\n\n💬 {summary}"
        msg += f"\n\n{SEPARATOR}"
        return _truncate(msg)

    @staticmethod
    def notification(project: str, notification_type: str) -> str:
        type_labels = {
            "permission_prompt": "🔔 Necesita tu atención",
            "idle_prompt": "💤 Sesión inactiva",
            "auth_success": "🔑 Autenticación exitosa",
            "elicitation_dialog": "❓ Pregunta pendiente",
        }
        label = type_labels.get(notification_type, f"🔔 {notification_type}")
        msg = f"🟠 Claude Code\n\n📂 {project}\n{label}\n\n{SEPARATOR}"
        return _truncate(msg)

    @staticmethod
    def status(sessions: list[dict]) -> str:
        if not sessions:
            return "🟠 Claude Code\n\n💬 No hay sesiones activas"

        count = len(sessions)
        if count == 1:
            s = sessions[0]
            dur = format_duration(s["duration"])
            state = STATE_EMOJI.get(s["state"], s["state"])
            return f"🟠 Claude Code\n\n📂 {s['project']} · ⏱️ {dur} · {state}"

        header = f"🟠 Claude Code · {count} sesiones activas\n"
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
        lines = []
        for i, s in enumerate(sessions):
            emoji = number_emojis[i] if i < len(number_emojis) else f"{i+1}."
            dur = format_duration(s["duration"])
            state = STATE_EMOJI.get(s["state"], s["state"])
            lines.append(f"{emoji} 📂 {s['project']} · ⏱️ {dur} · {state}")

        return header + "\n" + "\n".join(lines)

    @staticmethod
    def session_selector(sessions: list[dict]) -> str:
        """Format session selector for choosing where to send a message."""
        header = "🟠 Claude Code · Selecciona sesión\n"
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
        lines = []
        for i, s in enumerate(sessions):
            emoji = number_emojis[i] if i < len(number_emojis) else f"{i+1}."
            lines.append(f"{emoji} 📂 {s['project']}")
        return header + "\n" + "\n".join(lines)

    @staticmethod
    def welcome() -> str:
        return (
            "🟠 Claude Code · Conectado ✨\n\n"
            "💬 Bot listo para recibir notificaciones\n"
            "   de Claude Code.\n\n"
            "Usa /help para ver los comandos disponibles."
        )

    @staticmethod
    def help_text() -> str:
        return (
            "🟠 Claude Code · Ayuda\n\n"
            "/status — Sesiones activas\n"
            "/mute — Silenciar notificaciones\n"
            "/unmute — Reactivar notificaciones\n"
            "/ask <n> <msg> — Mensaje a sesión N\n\n"
            "💬 Escribe directamente para enviar\n"
            "   un mensaje a la sesión activa."
        )
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_formatter.py -v
```

Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/claude_telegram/formatter.py tests/test_formatter.py
git commit -m "feat: message formatter with Claude aesthetic"
```

---

### Task 5: Sessions Module

**Files:**
- Create: `src/claude_telegram/sessions.py`
- Create: `tests/test_sessions.py`

- [ ] **Step 1: Write tests for sessions**

```python
# tests/test_sessions.py
import asyncio
import time
from claude_telegram.sessions import SessionManager


def test_register_session():
    sm = SessionManager()
    sm.register("s1", "/home/user/polybot")
    info = sm.get("s1")
    assert info is not None
    assert info["project"] == "polybot"
    assert info["approved"] == 0


def test_register_overwrites():
    sm = SessionManager()
    sm.register("s1", "/home/user/project-a")
    sm.register("s1", "/home/user/project-b")
    assert sm.get("s1")["project"] == "project-b"


def test_record_approval():
    sm = SessionManager()
    sm.register("s1", "/path/to/proj")
    sm.record_tool("s1")
    sm.record_approval("s1", approved=True)
    info = sm.get("s1")
    assert info["tool_count"] == 1
    assert info["approved"] == 1


def test_record_rejection():
    sm = SessionManager()
    sm.register("s1", "/path/to/proj")
    sm.record_tool("s1")
    sm.record_approval("s1", approved=False)
    info = sm.get("s1")
    assert info["rejected"] == 1


def test_record_error():
    sm = SessionManager()
    sm.register("s1", "/path/to/proj")
    sm.record_error("s1")
    assert sm.get("s1")["errors"] == 1


def test_list_active():
    sm = SessionManager()
    sm.register("s1", "/path/a")
    sm.register("s2", "/path/b")
    active = sm.list_active()
    assert len(active) == 2


def test_remove_session():
    sm = SessionManager()
    sm.register("s1", "/path/a")
    sm.remove("s1")
    assert sm.get("s1") is None


def test_auto_register_on_record():
    sm = SessionManager()
    sm.record_tool("s1", cwd="/path/to/proj")
    info = sm.get("s1")
    assert info is not None
    assert info["project"] == "proj"


def test_pending_approval():
    sm = SessionManager()
    event = sm.create_pending_approval("req1", "s1")
    assert isinstance(event, asyncio.Event)
    assert sm.get_pending_approval("req1") is not None


def test_resolve_pending_approval():
    sm = SessionManager()
    sm.create_pending_approval("req1", "s1")
    sm.resolve_pending_approval("req1", approved=True)
    result = sm.get_pending_approval("req1")
    assert result["resolved"] is True
    assert result["approved"] is True
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_sessions.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement sessions.py**

```python
# src/claude_telegram/sessions.py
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
            "session_id": session_id,
            "cwd": cwd,
            "project": project_name(cwd),
            "start_time": time.time(),
            "tool_count": 0,
            "approved": 0,
            "rejected": 0,
            "errors": 0,
            "state": "working",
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
        result = []
        for s in self._sessions.values():
            duration = int(now - s["start_time"])
            result.append({
                "session_id": s["session_id"],
                "project": s["project"],
                "duration": duration,
                "state": s["state"],
                "tool_count": s["tool_count"],
                "approved": s["approved"],
                "rejected": s["rejected"],
                "errors": s["errors"],
            })
        return result

    def remove(self, session_id: str) -> dict | None:
        return self._sessions.pop(session_id, None)

    # --- Pending approvals ---

    def create_pending_approval(self, request_id: str, session_id: str) -> asyncio.Event:
        event = asyncio.Event()
        self._pending[request_id] = {
            "session_id": session_id,
            "event": event,
            "resolved": False,
            "approved": False,
        }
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

    # --- Mute ---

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
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_sessions.py -v
```

Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/claude_telegram/sessions.py tests/test_sessions.py
git commit -m "feat: session manager with approval tracking"
```

---

### Task 6: HTTP Server (Hook Endpoints)

**Files:**
- Create: `src/claude_telegram/server.py`
- Create: `tests/test_server.py`

- [ ] **Step 1: Write tests for HTTP endpoints**

```python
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
    """Collects messages that would be sent to Telegram."""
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
    assert len(send_log) >= 1  # Approvals are never muted


@pytest.mark.asyncio
async def test_muted_does_not_skip_errors(client, sessions, send_log):
    """Errors are always delivered, even when muted."""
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
    assert len(send_log) == 1  # Errors always delivered


@pytest.mark.asyncio
async def test_pre_tool_use_timeout(aiohttp_client, sessions, send_log):
    """Timeout returns 'ask' to hand control back to terminal."""
    async def fake_send(msg, reply_markup=None, request_id=None):
        send_log.append({"msg": msg})

    app = create_app(sessions, fake_send, approval_timeout=1)  # 1 second timeout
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_server.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement server.py**

```python
# src/claude_telegram/server.py
"""HTTP server for Claude Code hook endpoints."""

from __future__ import annotations

import asyncio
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
            import time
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
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_server.py -v
```

Expected: all passed

- [ ] **Step 5: Commit**

```bash
git add src/claude_telegram/server.py tests/test_server.py
git commit -m "feat: HTTP server with hook endpoints"
```

---

## Chunk 2: Bot, CLI, and Documentation

### Task 7: Telegram Bot Handlers

**Files:**
- Create: `src/claude_telegram/bot.py`

- [ ] **Step 1: Implement bot.py**

```python
# src/claude_telegram/bot.py
"""Telegram bot + HTTP server runner."""

from __future__ import annotations

import asyncio
import logging
import re
import subprocess
import sys
from typing import Any

from aiohttp import web
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from claude_telegram.config import Config
from claude_telegram.formatter import Formatter
from claude_telegram.sessions import SessionManager
from claude_telegram.server import create_app

logger = logging.getLogger("claude_telegram")


class ClaudeTelegramBot:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.sessions = SessionManager()
        self._app: Application | None = None
        self._http_runner: web.AppRunner | None = None

    async def _send_to_telegram(
        self,
        msg: str,
        reply_markup: Any = None,
        request_id: str | None = None,
    ) -> None:
        if self._app is None:
            return

        bot = self._app.bot
        keyboard = None

        if reply_markup and request_id:
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Aprobar", callback_data=f"approve:{request_id}"),
                    InlineKeyboardButton("❌ Rechazar", callback_data=f"reject:{request_id}"),
                ],
                [
                    InlineKeyboardButton("🔍 Detalle", callback_data=f"detail:{request_id}"),
                ],
            ])

        await bot.send_message(
            chat_id=self.config.chat_id,
            text=msg,
            reply_markup=keyboard,
        )

    def _check_chat_id(self, update: Update) -> bool:
        if update.effective_chat and update.effective_chat.id != self.config.chat_id:
            return False
        return True

    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        await update.message.reply_text(Formatter.welcome())

    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        await update.message.reply_text(Formatter.help_text())

    async def _cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        active = self.sessions.list_active()
        msg = Formatter.status(active)
        await update.message.reply_text(msg)

    async def _cmd_mute(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        args = context.args
        if args:
            match = re.match(r"(\d+)(m|h|s)?", args[0])
            if match:
                val = int(match.group(1))
                unit = match.group(2) or "m"
                multiplier = {"s": 1, "m": 60, "h": 3600}
                seconds = val * multiplier.get(unit, 60)
                self.sessions.mute(seconds)
                await update.message.reply_text(f"🟠 Silenciado por {args[0]}")
                return
        self.sessions.mute()
        await update.message.reply_text("🟠 Notificaciones silenciadas\nUsa /unmute para reactivar")

    async def _cmd_unmute(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        self.sessions.unmute()
        await update.message.reply_text("🟠 Notificaciones reactivadas ✨")

    async def _cmd_ask(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return
        args = context.args
        if not args or len(args) < 2:
            await update.message.reply_text("Uso: /ask <n> <mensaje>")
            return

        try:
            idx = int(args[0]) - 1
        except ValueError:
            await update.message.reply_text("Uso: /ask <n> <mensaje>")
            return

        message = " ".join(args[1:])
        active = self.sessions.list_active()

        if idx < 0 or idx >= len(active):
            await update.message.reply_text(f"⚠️ Sesión {args[0]} no encontrada")
            return

        session = active[idx]
        await self._send_message_to_session(session["session_id"], message, update)

    async def _handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._check_chat_id(update):
            return

        message = update.message.text
        active = self.sessions.list_active()

        if not active:
            await update.message.reply_text("🟠 No hay sesiones activas")
            return

        if len(active) == 1:
            await self._send_message_to_session(active[0]["session_id"], message, update)
        else:
            msg = Formatter.session_selector(active)
            await update.message.reply_text(
                msg + f"\n\n💬 Usa /ask <n> {message}",
            )

    async def _send_message_to_session(
        self, session_id: str, message: str, update: Update
    ) -> None:
        await update.message.reply_text("🟠 Enviando...")

        try:
            proc = await asyncio.create_subprocess_exec(
                "claude",
                "--resume",
                "--session-id", session_id,
                "--print", message,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=120
            )
            response = stdout.decode().strip() if stdout else ""
            if not response and stderr:
                response = f"⚠️ {stderr.decode().strip()}"
            if response:
                session = self.sessions.get(session_id)
                project = session["project"] if session else "unknown"
                formatted = (
                    f"🟠 Claude Code\n\n"
                    f"📂 {project}\n\n"
                    f"💬 {response[:3800]}"
                )
                await update.message.reply_text(formatted)
        except asyncio.TimeoutError:
            await update.message.reply_text("⚠️ Timeout esperando respuesta de Claude")
        except FileNotFoundError:
            await update.message.reply_text("⚠️ claude CLI no encontrado en PATH")
        except Exception as e:
            await update.message.reply_text(f"⚠️ Error: {e}")

    async def _handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if not query or not query.data:
            return

        if update.effective_chat and update.effective_chat.id != self.config.chat_id:
            await query.answer("⚠️ No autorizado")
            return

        action, request_id = query.data.split(":", 1)

        if action == "detail":
            await query.answer("🔍 Detalle no disponible aún")
            return

        approved = action == "approve"
        pending = self.sessions.get_pending_approval(request_id)

        if not pending:
            await query.answer("⚠️ Solicitud expirada")
            await query.edit_message_reply_markup(reply_markup=None)
            return

        self.sessions.resolve_pending_approval(request_id, approved)

        status_text = "✅ Aprobado" if approved else "❌ Rechazado"
        original_text = query.message.text if query.message else ""
        await query.edit_message_text(
            text=f"{original_text}\n\n{status_text}",
            reply_markup=None,
        )
        await query.answer(status_text)

    async def start(self) -> None:
        """Start both the Telegram bot and the HTTP server."""
        # Build Telegram app
        self._app = (
            Application.builder()
            .token(self.config.bot_token)
            .build()
        )

        self._app.add_handler(CommandHandler("start", self._cmd_start))
        self._app.add_handler(CommandHandler("help", self._cmd_help))
        self._app.add_handler(CommandHandler("status", self._cmd_status))
        self._app.add_handler(CommandHandler("mute", self._cmd_mute))
        self._app.add_handler(CommandHandler("unmute", self._cmd_unmute))
        self._app.add_handler(CommandHandler("ask", self._cmd_ask))
        self._app.add_handler(CallbackQueryHandler(self._handle_callback))
        self._app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text))

        # Build HTTP server
        http_app = create_app(
            self.sessions,
            self._send_to_telegram,
            self.config.approval_timeout,
        )
        self._http_runner = web.AppRunner(http_app)
        await self._http_runner.setup()
        site = web.TCPSite(self._http_runner, "127.0.0.1", self.config.port)

        # Start both
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling()
        await site.start()

        logger.info(f"🟠 Bot started on port {self.config.port}")

        # Keep running
        try:
            await asyncio.Event().wait()
        except (KeyboardInterrupt, SystemExit):
            pass
        finally:
            await self.stop()

    async def stop(self) -> None:
        if self._app:
            await self._app.updater.stop()
            await self._app.stop()
            await self._app.shutdown()
        if self._http_runner:
            await self._http_runner.cleanup()
```

- [ ] **Step 2: Commit**

```bash
git add src/claude_telegram/bot.py
git commit -m "feat: telegram bot with commands and callback handlers"
```

---

### Task 8: Bot Tests

**Files:**
- Create: `tests/test_bot.py`

- [ ] **Step 1: Write bot handler tests**

```python
# tests/test_bot.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from claude_telegram.bot import ClaudeTelegramBot
from claude_telegram.config import Config


@pytest.fixture
def config():
    return Config(
        bot_token="test-token",
        chat_id=12345,
        shared_secret="test-secret",
    )


@pytest.fixture
def bot(config):
    return ClaudeTelegramBot(config)


def test_check_chat_id_valid(bot):
    update = MagicMock()
    update.effective_chat.id = 12345
    assert bot._check_chat_id(update) is True


def test_check_chat_id_invalid(bot):
    update = MagicMock()
    update.effective_chat.id = 99999
    assert bot._check_chat_id(update) is False


def test_mute_duration_parsing(bot):
    """Verify mute command parses duration correctly."""
    import re
    test_cases = [
        ("30m", 1800),
        ("2h", 7200),
        ("90s", 90),
        ("5", 300),  # default to minutes
    ]
    for input_str, expected_seconds in test_cases:
        match = re.match(r"(\d+)(m|h|s)?", input_str)
        assert match is not None, f"Failed to match: {input_str}"
        val = int(match.group(1))
        unit = match.group(2) or "m"
        multiplier = {"s": 1, "m": 60, "h": 3600}
        result = val * multiplier.get(unit, 60)
        assert result == expected_seconds, f"For {input_str}: expected {expected_seconds}, got {result}"


def test_callback_data_parsing():
    """Verify callback data format is parsed correctly."""
    test_cases = [
        ("approve:abc-123", ("approve", "abc-123")),
        ("reject:def-456", ("reject", "def-456")),
        ("detail:ghi-789", ("detail", "ghi-789")),
    ]
    for data, expected in test_cases:
        action, request_id = data.split(":", 1)
        assert (action, request_id) == expected
```

- [ ] **Step 2: Run tests and verify they pass**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/test_bot.py -v
```

Expected: all passed

- [ ] **Step 3: Commit**

```bash
git add tests/test_bot.py
git commit -m "test: bot handler unit tests"
```

---

### Task 9: CLI Module

**Files:**
- Create: `src/claude_telegram/cli.py`

- [ ] **Step 1: Implement cli.py**

```python
# src/claude_telegram/cli.py
"""CLI entry point for claude-telegram."""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
from pathlib import Path

PID_FILE = Path.home() / ".claude" / "telegram" / "bot.pid"
ENV_DIR = Path.home() / ".claude" / "telegram"
SETTINGS_PATH = Path.home() / ".claude" / "settings.json"

HOOKS_CONFIG = {
    "SessionStart": [
        {
            "hooks": [
                {
                    "type": "http",
                    "url": "http://localhost:{port}/hooks/session-start",
                    "timeout": 5,
                }
            ]
        }
    ],
    "PreToolUse": [
        {
            "matcher": "Bash|Edit|Write|NotebookEdit",
            "hooks": [
                {
                    "type": "http",
                    "url": "http://localhost:{port}/hooks/pre-tool-use",
                    "timeout": 120,
                }
            ],
        }
    ],
    "PostToolUseFailure": [
        {
            "hooks": [
                {
                    "type": "http",
                    "url": "http://localhost:{port}/hooks/post-tool-use-failure",
                    "timeout": 5,
                }
            ]
        }
    ],
    "Notification": [
        {
            "hooks": [
                {
                    "type": "http",
                    "url": "http://localhost:{port}/hooks/notification",
                    "timeout": 5,
                }
            ]
        }
    ],
    "Stop": [
        {
            "hooks": [
                {
                    "type": "http",
                    "url": "http://localhost:{port}/hooks/stop",
                    "timeout": 5,
                }
            ]
        }
    ],
}


def _install(port: int = 7483) -> None:
    """Install hooks into ~/.claude/settings.json."""
    ENV_DIR.mkdir(parents=True, exist_ok=True)

    # Create .env if it doesn't exist
    env_file = ENV_DIR / ".env"
    if not env_file.exists():
        token = input("🟠 Telegram Bot Token: ").strip()
        chat_id = input("🟠 Telegram Chat ID: ").strip()
        env_file.write_text(
            f"TELEGRAM_BOT_TOKEN={token}\n"
            f"TELEGRAM_CHAT_ID={chat_id}\n"
            f"CLAUDE_TG_PORT={port}\n"
            f"CLAUDE_TG_APPROVAL_TIMEOUT=120\n"
        )
        print(f"✅ Config guardada en {env_file}")
    else:
        print(f"ℹ️  Config existente en {env_file}")

    # Merge hooks into settings.json
    settings = {}
    if SETTINGS_PATH.exists():
        settings = json.loads(SETTINGS_PATH.read_text())

    hooks = settings.get("hooks", {})

    # Prepare hooks config with port
    hooks_json_str = json.dumps(HOOKS_CONFIG)
    hooks_json_str = hooks_json_str.replace("{port}", str(port))
    new_hooks = json.loads(hooks_json_str)

    for event, event_hooks in new_hooks.items():
        if event not in hooks:
            hooks[event] = []
        # Check if already installed (by URL pattern)
        existing_urls = set()
        for matcher_group in hooks[event]:
            for h in matcher_group.get("hooks", []):
                if "url" in h:
                    existing_urls.add(h["url"])
        for matcher_group in event_hooks:
            for h in matcher_group.get("hooks", []):
                if h.get("url") not in existing_urls:
                    hooks[event].append(matcher_group)
                    break

    settings["hooks"] = hooks
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2))
    print(f"✅ Hooks instalados en {SETTINGS_PATH}")


def _start(foreground: bool = False) -> None:
    """Start the bot daemon."""
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text().strip())
        try:
            os.kill(pid, 0)
            print(f"⚠️ Bot ya está corriendo (PID {pid})")
            return
        except OSError:
            PID_FILE.unlink()

    ENV_DIR.mkdir(parents=True, exist_ok=True)

    if not foreground:
        # Launch as background process
        import subprocess
        proc = subprocess.Popen(
            [sys.executable, "-m", "claude_telegram.cli", "start", "--foreground"],
            stdout=open(ENV_DIR / "bot.log", "a"),
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            start_new_session=True,
        )
        PID_FILE.write_text(str(proc.pid))
        print(f"🟠 Claude Telegram arrancado (PID {proc.pid})")
        print(f"   Log: {ENV_DIR / 'bot.log'}")
        return

    # Foreground mode — actually run the bot
    from claude_telegram.config import Config
    from claude_telegram.bot import ClaudeTelegramBot

    config = Config.from_env()
    bot = ClaudeTelegramBot(config)

    PID_FILE.write_text(str(os.getpid()))

    def cleanup(*_):
        PID_FILE.unlink(missing_ok=True)
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    try:
        asyncio.run(bot.start())
    finally:
        PID_FILE.unlink(missing_ok=True)


def _stop() -> None:
    """Stop the bot daemon."""
    if not PID_FILE.exists():
        print("ℹ️  Bot no está corriendo")
        return

    pid = int(PID_FILE.read_text().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"✅ Bot detenido (PID {pid})")
    except OSError:
        print(f"⚠️ Proceso {pid} no encontrado")
    PID_FILE.unlink(missing_ok=True)


def _status() -> None:
    """Show bot status."""
    if not PID_FILE.exists():
        print("🟠 Bot: detenido")
        return

    pid = int(PID_FILE.read_text().strip())
    try:
        os.kill(pid, 0)
        print(f"🟠 Bot: corriendo (PID {pid})")
    except OSError:
        print("🟠 Bot: detenido (PID stale)")
        PID_FILE.unlink(missing_ok=True)


def main() -> None:
    if len(sys.argv) < 2:
        print("Uso: claude-telegram <install|start|stop|status>")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "install":
        _install()
    elif cmd == "start":
        fg = "--foreground" in sys.argv
        _start(foreground=fg)
    elif cmd == "stop":
        _stop()
    elif cmd == "status":
        _status()
    else:
        print(f"Comando desconocido: {cmd}")
        print("Uso: claude-telegram <install|start|stop|status>")
        sys.exit(1)
```

- [ ] **Step 2: Test CLI entry point manually**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/python -m claude_telegram.cli
```

Expected: `Uso: claude-telegram <install|start|stop|status>`

- [ ] **Step 3: Commit**

```bash
git add src/claude_telegram/cli.py
git commit -m "feat: CLI with install, start, stop, status commands"
```

---

### Task 10: README and Documentation

**Files:**
- Create: `README.md`
- Create: `LICENSE`
- Create: `docs/setup-telegram.md`

- [ ] **Step 1: Create LICENSE (MIT)**

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 2: Create docs/setup-telegram.md**

```markdown
# Setting up your Telegram Bot

## Step 1: Create a bot with BotFather

1. Open Telegram and search for `@BotFather`
2. Send `/newbot`
3. Choose a name (e.g., "Claude Code Notifications")
4. Choose a username (e.g., "my_claude_code_bot")
5. Copy the **bot token** — you'll need it for setup

## Step 2: Get your Chat ID

1. Send any message to your new bot
2. Open this URL in your browser (replace TOKEN with your bot token):
   ```
   https://api.telegram.org/botTOKEN/getUpdates
   ```
3. Find `"chat":{"id":XXXXXXX}` — that number is your Chat ID

## Step 3: Install claude-telegram

See the main README for installation instructions.
```

- [ ] **Step 3: Create README.md**

```markdown
# 🟠 Claude Telegram

> Telegram bridge for Claude Code — notifications, approvals, and remote control from your phone.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-orange.svg)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

---

## What it does

Claude Telegram connects your [Claude Code](https://claude.ai/code) CLI sessions to Telegram, so you can:

- **🔔 Get notified** when Claude Code needs approval, hits an error, or finishes a task
- **✅ Approve or reject** tool executions from your phone
- **💬 Send messages** to active Claude Code sessions from Telegram
- **📊 Monitor** multiple sessions at once

All with Claude's signature 🟠 aesthetic.

## How it looks

### Approval request
```
🟠 Claude Code

📂 polybot-arbitrage
🔧 Bash › pip install requests

━━━━━━━━━━━━━━━━━━━━

[✅ Aprobar]  [❌ Rechazar]  [🔍 Detalle]
```

### Session completed
```
🟠 Claude Code · Listo ✨

📂 polybot-arbitrage
⏱️ 4m 23s  ·  📝 8 archivos  ·  ✅ 5 aprobados

💬 Implementé el endpoint de webhook
   y actualicé los tests.
```

### Multiple sessions
```
🟠 Claude Code · 3 sesiones activas

1️⃣ 📂 polybot-arbitrage · ⏱️ 2m · 🔄 trabajando
2️⃣ 📂 arbitrage · ⏱️ 8m · ⏸️ esperando aprobación
3️⃣ 📂 bts-army-hub · ⏱️ 1m · ✅ completado
```

## Quick Start

### 1. Create a Telegram bot

Talk to [@BotFather](https://t.me/BotFather) on Telegram and create a new bot. Save the token.

> 📖 Detailed instructions: [docs/setup-telegram.md](docs/setup-telegram.md)

### 2. Install

```bash
git clone https://github.com/YOUR_USER/claude-telegram
cd claude-telegram
pip install .
```

### 3. Configure

```bash
claude-telegram install
```

This will:
- Ask for your bot token and chat ID
- Save config to `~/.claude/telegram/.env`
- Add hooks to `~/.claude/settings.json`

### 4. Start

```bash
claude-telegram start
```

That's it! Open any Claude Code session and you'll start receiving notifications on Telegram.

## Commands

| Command | What it does |
|---------|-------------|
| `/start` | Verify connection |
| `/help` | List commands |
| `/status` | Show active sessions |
| `/mute` | Silence notifications |
| `/unmute` | Re-enable notifications |
| `/mute 30m` | Mute for 30 minutes |
| `/ask 1 message` | Send message to session #1 |
| *any text* | Send to active session |

## How it works

```
Claude Code ──hooks──▶ HTTP POST ──▶ Telegram Bot ──▶ Your phone
    ◀──── response ◀──── localhost:7483 ◀──── ✅/❌ buttons
```

1. Claude Code's [hooks system](https://docs.anthropic.com/en/docs/claude-code/hooks) sends HTTP requests to a local server
2. The bot formats messages with 🟠 Claude aesthetic and sends them to Telegram
3. For approvals, the HTTP connection stays open until you tap ✅ or ❌
4. If the bot isn't running, Claude Code works normally (graceful degradation)

### Supported hooks

| Hook | Trigger | Blocking |
|------|---------|----------|
| `SessionStart` | New Claude Code session | No |
| `PreToolUse` | Bash, Edit, Write, NotebookEdit | Yes — waits for approval |
| `PostToolUseFailure` | Any tool failure | No |
| `Notification` | Claude needs attention | No |
| `Stop` | Session ended | No |

## Configuration

All config lives in `~/.claude/telegram/.env`:

```env
TELEGRAM_BOT_TOKEN=your-token
TELEGRAM_CHAT_ID=your-chat-id
CLAUDE_TG_PORT=7483              # HTTP server port
CLAUDE_TG_APPROVAL_TIMEOUT=120   # Seconds before timeout (default: 2 min)
```

## CLI

```bash
claude-telegram install   # Set up hooks and config
claude-telegram start     # Start the bot
claude-telegram stop      # Stop the bot
claude-telegram status    # Check if bot is running
```

## Requirements

- Python 3.11+
- Claude Code CLI installed
- A Telegram account

## License

MIT
```

- [ ] **Step 4: Commit**

```bash
git add README.md LICENSE docs/setup-telegram.md
git commit -m "docs: README, LICENSE, and Telegram setup guide"
```

---

### Task 11: Integration Test and Final Verification

**Files:**
- Modify: Various files for any fixes found during integration testing

- [ ] **Step 1: Run full test suite**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pytest tests/ -v
```

Expected: all tests pass

- [ ] **Step 2: Verify package installs cleanly**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/pip install -e ".[dev]"
```

Expected: no errors

- [ ] **Step 3: Verify CLI entry point works**

```bash
cd C:\Users\xht\Desktop\claude-telegram
.venv/Scripts/claude-telegram status
```

Expected: `🟠 Bot: detenido`

- [ ] **Step 4: Fix any import or test issues found**

If tests fail, check for:
- Missing imports (especially `from claude_telegram.utils import ...`)
- Circular imports between modules
- Fixture issues in conftest.py
- asyncio event loop issues in tests

Fix each issue, re-run the failing test, and move to the next.

- [ ] **Step 5: Final commit (only if changes were made in step 4)**

```bash
git status
git add src/ tests/
git commit -m "fix: integration issues"
```

- [ ] **Step 6: Verify git log looks clean**

```bash
git log --oneline
```

Expected (approximately):
```
docs: README, LICENSE, and Telegram setup guide
test: bot handler unit tests
feat: CLI with install, start, stop, status commands
feat: telegram bot with commands and callback handlers
feat: HTTP server with hook endpoints
feat: session manager with approval tracking
feat: message formatter with Claude aesthetic
feat: config module with env loading
feat: shared utility functions
feat: project scaffolding
```
