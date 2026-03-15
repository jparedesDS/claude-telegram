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
