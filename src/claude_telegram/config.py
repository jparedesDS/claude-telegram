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
