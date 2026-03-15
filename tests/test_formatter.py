from claude_telegram.formatter import Formatter

def test_format_approval():
    msg = Formatter.approval(project="polybot-arbitrage", tool_name="Bash", tool_input={"command": "pip install requests"})
    assert "🟠 Claude Code" in msg
    assert "📂 polybot-arbitrage" in msg
    assert "🔧 Bash" in msg
    assert "pip install requests" in msg

def test_format_approval_edit():
    msg = Formatter.approval(project="myproject", tool_name="Edit", tool_input={"file_path": "/src/main.py", "old_string": "foo", "new_string": "bar"})
    assert "🟠 Claude Code" in msg
    assert "📂 myproject" in msg
    assert "🔧 Edit" in msg
    assert "main.py" in msg

def test_format_error():
    msg = Formatter.error(project="arbitrage", tool_name="Bash", tool_input={"command": "npm test"}, error="Exit code 1")
    assert "🟠 Claude Code · Error" in msg
    assert "📂 arbitrage" in msg
    assert "⚠️" in msg
    assert "npm test" in msg

def test_format_session_complete():
    msg = Formatter.session_complete(project="polybot", duration_seconds=263, tool_count=8, approved=5, rejected=1, errors=0, summary="Implementé el endpoint de webhook.")
    assert "🟠 Claude Code · Listo ✨" in msg
    assert "📂 polybot" in msg
    assert "4m 23s" in msg
    assert "📝 8" in msg
    assert "✅ 5" in msg

def test_format_status_single():
    sessions = [{"project": "arbitrage", "duration": 120, "state": "working"}]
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
    msg = Formatter.approval(project="test", tool_name="Bash", tool_input={"command": "x" * 5000})
    assert len(msg) <= 4000

def test_format_notification():
    msg = Formatter.notification(project="myproject", notification_type="permission_prompt")
    assert "🟠 Claude Code" in msg
    assert "📂 myproject" in msg
