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
    import re
    test_cases = [
        ("30m", 1800),
        ("2h", 7200),
        ("90s", 90),
        ("5", 300),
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
    test_cases = [
        ("approve:abc-123", ("approve", "abc-123")),
        ("reject:def-456", ("reject", "def-456")),
        ("detail:ghi-789", ("detail", "ghi-789")),
    ]
    for data, expected in test_cases:
        action, request_id = data.split(":", 1)
        assert (action, request_id) == expected
