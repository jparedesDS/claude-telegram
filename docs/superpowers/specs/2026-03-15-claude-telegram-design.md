# Claude Telegram — Design Spec

## Resumen

Puente bidireccional entre Claude Code y Telegram. Permite recibir notificaciones, aprobar/rechazar herramientas, y enviar mensajes a sesiones de Claude Code desde el móvil.

## Problema

Claude Code no envía notificaciones push al móvil. Cuando una tarea termina, hay un error, o necesita aprobación, el usuario debe estar mirando la terminal.

## Solución

Un bot de Telegram + hooks de Claude Code. El bot corre como daemon con un servidor HTTP local. Los hooks de Claude Code envían POST requests al bot. El bot notifica por Telegram y recibe respuestas.

---

## Arquitectura

```
┌─────────────────┐         ┌──────────────────────┐         ┌──────────┐
│   Claude Code   │──hooks──▶  HTTP POST            │         │  Bot TG  │
│   (sesión CLI)  │◀─resp────  localhost:7483/hooks  │────────▶│ (daemon) │
└─────────────────┘         └──────────────────────┘         └────┬─────┘
                                                                   │
                                                              Telegram API
                                                                   │
                                                             ┌─────▼─────┐
                                                             │   Móvil   │
                                                             └───────────┘
```

### Componentes

1. **Bot daemon** (`src/claude_telegram/bot.py`) — Proceso Python con `python-telegram-bot>=21.0` + servidor HTTP (`aiohttp`). Escucha mensajes de Telegram y requests HTTP de los hooks.
2. **HTTP server** (integrado en `bot.py`) — `aiohttp` en `localhost:7483`. Endpoints REST que reciben eventos JSON de los hooks y los enrutan al bot.
3. **Formatter** (`src/claude_telegram/formatter.py`) — Formatea mensajes con estética 🟠 Claude.
4. **CLI** (`src/claude_telegram/cli.py`) — Entry point: `claude-telegram start|stop|install`.
5. **Config** (`src/claude_telegram/config.py`) — Lee `.env` para token, chat_id, puerto, timeouts.

**Sin hook scripts separados.** Los hooks de Claude Code se configuran como `"type": "http"` directamente en `settings.json`, eliminando la necesidad de scripts intermediarios.

### Comunicación: HTTP

- **Servidor:** `http://localhost:7483`
- **Endpoints:**
  - `POST /hooks/pre-tool-use` — aprobación (bloqueante, responde cuando el usuario decide)
  - `POST /hooks/post-tool-use-failure` — errores (async, responde inmediato)
  - `POST /hooks/notification` — notificaciones (async, responde inmediato)
  - `POST /hooks/stop` — sesión terminó (async, responde inmediato)
  - `POST /hooks/session-start` — nueva sesión (async, responde inmediato)
- **¿Por qué HTTP?** Elimina scripts intermediarios. Claude Code soporta `"type": "http"` nativo. El endpoint de aprobación mantiene la conexión abierta hasta que el usuario responda en Telegram (long-polling HTTP).

### Degradación graceful

Si el bot daemon no está corriendo cuando un hook se dispara:
- **`PreToolUse` (aprobación):** La request HTTP falla → Claude Code muestra el prompt de permiso normal en terminal (comportamiento por defecto)
- **Otros hooks:** La request falla silenciosamente, sin afectar a Claude Code

---

## Eventos y Hooks

### Hooks configurados en `~/.claude/settings.json`

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "http",
            "url": "http://localhost:7483/hooks/session-start",
            "timeout": 5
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
            "url": "http://localhost:7483/hooks/pre-tool-use",
            "timeout": 120
          }
        ]
      }
    ],
    "PostToolUseFailure": [
      {
        "hooks": [
          {
            "type": "http",
            "url": "http://localhost:7483/hooks/post-tool-use-failure",
            "timeout": 5
          }
        ]
      }
    ],
    "Notification": [
      {
        "hooks": [
          {
            "type": "http",
            "url": "http://localhost:7483/hooks/notification",
            "timeout": 5
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "http",
            "url": "http://localhost:7483/hooks/stop",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

**Decisiones de diseño:**
- `PreToolUse` tiene `matcher: "Bash|Edit|Write|NotebookEdit"` — solo herramientas destructivas requieren aprobación. Read, Glob, Grep, WebFetch pasan sin notificar (no spam).
- `PreToolUse` timeout de 120s (2 minutos) — suficiente para responder desde el móvil sin bloquear demasiado.
- Los demás hooks tienen timeout de 5s — son informativos, responden rápido.
- `SessionStart` registra sesiones nuevas para el tracking multi-sesión.

### Eventos del sistema

| Hook | Cuándo | Acción en Telegram | Bloqueante |
|------|--------|--------------------|------------|
| `SessionStart` | Nueva sesión de Claude Code | Registra sesión internamente | No |
| `PreToolUse` | Claude quiere usar Bash/Edit/Write | Mensaje con botones ✅/❌ | Sí — espera respuesta |
| `PostToolUseFailure` | Una herramienta falló | Notifica el error | No |
| `Notification` | Claude necesita atención | Notificación push | No |
| `Stop` | Claude terminó de responder | Resumen si es la última respuesta | No |

### Flujo de aprobación (PreToolUse)

1. Claude Code envía POST a `localhost:7483/hooks/pre-tool-use` con JSON:
   ```json
   {
     "session_id": "abc123",
     "cwd": "/home/user/polybot-arbitrage",
     "tool_name": "Bash",
     "tool_input": {"command": "pip install requests"}
   }
   ```
2. Bot formatea mensaje 🟠 Claude, envía a Telegram con botones inline
3. **HTTP connection queda abierta** esperando la decisión del usuario
4. Usuario toca ✅ Aprobar o ❌ Rechazar en Telegram
5. Bot responde al HTTP request con JSON:
   - Aprobar: `{}` (vacío, exit 0 implícito → permite)
   - Rechazar:
     ```json
     {
       "hookSpecificOutput": {
         "permissionDecision": "deny",
         "permissionDecisionReason": "Rechazado desde Telegram"
       }
     }
     ```
6. **Timeout:** 2 minutos → responde con `{"hookSpecificOutput": {"permissionDecision": "ask"}}` que devuelve el control al prompt normal de Claude Code en terminal

### Flujo de errores (PostToolUseFailure)

1. Claude Code envía POST con `tool_name`, `tool_input`, y `error_message`
2. Bot envía notificación a Telegram con el error
3. Responde HTTP inmediatamente (no bloquea)

### Flujo de sesión (SessionStart + Stop)

1. `SessionStart`: registra `session_id` + `cwd` + timestamp en memoria del bot
2. `Stop`: si la sesión está activa, envía resumen con stats acumuladas
3. Stats se acumulan contando eventos `PreToolUse` (aprobados/rechazados) y `PostToolUseFailure` por `session_id`

---

## Multi-sesión

### Registro de sesiones

- `SessionStart` hook registra: `{session_id: {cwd, start_time, tool_count, approved, rejected, errors}}`
- Cada evento posterior incrementa los contadores correspondientes
- El nombre del proyecto se extrae del último segmento de `cwd`

### Aprobaciones concurrentes

- Cada botón inline de Telegram lleva `session_id:action` en su `callback_data`
- Múltiples aprobaciones pendientes a la vez, cada una rutea a la sesión correcta
- Cada request HTTP pendiente se almacena en un dict `{request_id: asyncio.Event}`

### Enviar mensajes desde Telegram

- Si hay **1 sesión activa**: texto libre va directo a ella
- Si hay **varias sesiones**: el bot muestra selector con botones numerados
- El mensaje se envía ejecutando: `claude --resume --session-id <id> --print "<mensaje>"`
- **Limitación:** Esto crea una invocación separada que retoma el contexto de la sesión, pero no inyecta texto en la sesión interactiva en curso. La respuesta se envía de vuelta por Telegram.

### Estado de sesiones

Comando `/status` muestra todas las sesiones activas con su estado.

---

## Estética 🟠 Claude

### Formato de mensajes

Todos los mensajes siguen este patrón:

```
🟠 Claude Code [· Contexto]

📂 nombre-proyecto
[🔧|⚠️|⏱️] Contenido principal

💬 Descripción o resumen

━━━━━━━━━━━━━━━━━━━━

[Botones inline si aplica]
```

### Ejemplos

**Aprobación:**
```
🟠 Claude Code

📂 polybot-arbitrage
🔧 Bash › pip install requests

💬 Instala un paquete nuevo en tu entorno

━━━━━━━━━━━━━━━━━━━━

[✅ Aprobar]  [❌ Rechazar]  [🔍 Detalle]
```

**Sesión completada:**
```
🟠 Claude Code · Listo ✨

📂 polybot-arbitrage
⏱️ 4m 23s  ·  📝 8 archivos  ·  ✅ 5 aprobados

💬 Implementé el endpoint de webhook
   y actualicé los tests.
```

**Error:**
```
🟠 Claude Code · Error

📂 polybot-arbitrage
⚠️ Falló: Bash › npm test

💬 TypeError: 'NoneType' has no attribute 'get'
```

**Estado (multi-sesión):**
```
🟠 Claude Code · 3 sesiones activas

1️⃣ 📂 polybot-arbitrage · ⏱️ 2m · 🔄 trabajando
2️⃣ 📂 arbitrage · ⏱️ 8m · ⏸️ esperando aprobación
3️⃣ 📂 bts-army-hub · ⏱️ 1m · ✅ completado
```

---

## Comandos de Telegram

| Comando | Acción |
|---------|--------|
| `/start` | Bienvenida y verificación de conexión |
| `/help` | Lista de comandos disponibles |
| `/status` | Muestra sesiones activas con estado |
| `/mute` | Silencia notificaciones (no aprobaciones) |
| `/unmute` | Reactiva notificaciones |
| `/mute 30m` | Silencia por tiempo |
| `/ask <n> <msg>` | Envía mensaje a sesión N |
| Texto libre | Envía a la sesión activa (o muestra selector) |

---

## Estructura del proyecto

```
claude-telegram/
├── README.md
├── LICENSE (MIT)
├── pyproject.toml
├── .env.example
├── .gitignore
├── docs/
│   ├── images/
│   │   ├── approval.png
│   │   ├── session-complete.png
│   │   └── demo.gif
│   └── setup-telegram.md
├── src/
│   └── claude_telegram/
│       ├── __init__.py
│       ├── bot.py
│       ├── server.py
│       ├── config.py
│       ├── formatter.py
│       └── cli.py
└── tests/
    ├── test_formatter.py
    ├── test_server.py
    └── conftest.py
```

**Nota:** No hay directorio `hooks/` — los hooks son `"type": "http"` configurados en `settings.json`, sin scripts separados.

## Dependencias

```
python-telegram-bot[job-queue]>=21.0
aiohttp>=3.9
python-dotenv
```

## CLI

```bash
# Instalación
git clone https://github.com/<user>/claude-telegram
cd claude-telegram
pip install .

# Uso
claude-telegram install   # Configura hooks en ~/.claude/settings.json
claude-telegram start     # Arranca bot daemon en background
claude-telegram stop      # Para el bot
claude-telegram status    # Estado del bot
```

### `claude-telegram install`

1. Lee `~/.claude/settings.json` existente
2. Merge los hooks HTTP del bot (no sobrescribe hooks existentes del usuario)
3. Pide `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` si no están en `.env`
4. Guarda `.env` en `~/.claude/telegram/.env`

## Configuración

Archivo `.env` en `~/.claude/telegram/.env`:

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=987654321
CLAUDE_TG_PORT=7483
CLAUDE_TG_APPROVAL_TIMEOUT=120
```

## Seguridad

- **Chat ID validation:** Solo responde al `TELEGRAM_CHAT_ID` configurado
- **Localhost only:** HTTP server solo escucha en `127.0.0.1`
- **Timeout de aprobación:** 2 minutos → devuelve control a terminal (`"ask"`)
- **Shared secret:** Token generado en `install`, incluido en cada request HTTP via header. Previene que otros procesos locales envíen eventos falsos.
- **No se envían contenidos de archivos** por defecto en notificaciones (solo paths)
- El botón "Detalle" envía contenido bajo demanda
- **Rate limiting:** Respeta límites de Telegram (~30 msg/s). Cola de mensajes con backpressure.

## Limitaciones conocidas

- Telegram tiene límite de 4096 caracteres por mensaje — truncar con "..." si excede
- El hook de aprobación bloquea Claude Code hasta respuesta o timeout (2 min)
- Enviar mensajes desde Telegram usa `claude --resume --print` — no inyecta en sesión interactiva en curso, sino que crea una invocación separada con el mismo contexto
- Solo herramientas destructivas (Bash, Edit, Write, NotebookEdit) piden aprobación — Read/Glob/Grep pasan sin notificar
