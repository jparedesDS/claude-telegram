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
    elif tool_name in ("Edit", "Write", "NotebookEdit"):
        path = tool_input.get("file_path", "")
        filename = PurePosixPath(path).name or PureWindowsPath(path).name
        return f"🔧 {tool_name} › {filename}"
    else:
        return f"🔧 {tool_name}"

def _truncate(msg: str) -> str:
    if len(msg) <= MAX_MSG_LEN:
        return msg
    return msg[:MAX_MSG_LEN - 3] + "..."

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
    def session_complete(project: str, duration_seconds: int, tool_count: int, approved: int, rejected: int, errors: int, summary: str = "") -> str:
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
        header = "🟠 Claude Code · Selecciona sesión\n"
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
        lines = []
        for i, s in enumerate(sessions):
            emoji = number_emojis[i] if i < len(number_emojis) else f"{i+1}."
            lines.append(f"{emoji} 📂 {s['project']}")
        return header + "\n" + "\n".join(lines)

    @staticmethod
    def welcome() -> str:
        return "🟠 Claude Code · Conectado ✨\n\n💬 Bot listo para recibir notificaciones\n   de Claude Code.\n\nUsa /help para ver los comandos disponibles."

    @staticmethod
    def help_text() -> str:
        return "🟠 Claude Code · Ayuda\n\n/status — Sesiones activas\n/mute — Silenciar notificaciones\n/unmute — Reactivar notificaciones\n/ask <n> <msg> — Mensaje a sesión N\n\n💬 Escribe directamente para enviar\n   un mensaje a la sesión activa."
