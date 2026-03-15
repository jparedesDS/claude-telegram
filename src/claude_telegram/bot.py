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

        http_app = create_app(
            self.sessions,
            self._send_to_telegram,
            self.config.approval_timeout,
        )
        self._http_runner = web.AppRunner(http_app)
        await self._http_runner.setup()
        site = web.TCPSite(self._http_runner, "127.0.0.1", self.config.port)

        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling()
        await site.start()

        logger.info(f"🟠 Bot started on port {self.config.port}")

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
