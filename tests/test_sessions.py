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
