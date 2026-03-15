"""CLI entry point for claude-telegram."""

from __future__ import annotations

import asyncio
import io
import json
import os
import signal
import sys
from pathlib import Path

# Fix Windows emoji output
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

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
