# Setting up your Telegram Bot

## Step 1: Create a bot with BotFather

1. Open Telegram and search for `@BotFather`
2. Send `/newbot`
3. Choose a name (e.g., "Claude Code Notifications")
4. Choose a username (e.g., "my_claude_code_bot")
5. Copy the **bot token** — you'll need it for setup

## Step 2: Get your Chat ID

1. Send any message to your new bot
2. Open this URL in your browser (replace TOKEN with your bot token):
   ```
   https://api.telegram.org/botTOKEN/getUpdates
   ```
3. Find `"chat":{"id":XXXXXXX}` — that number is your Chat ID

## Step 3: Install claude-telegram

See the main README for installation instructions.
