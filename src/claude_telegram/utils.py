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
