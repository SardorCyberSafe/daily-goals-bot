# Daily Goals Telegram Bot

📋 Telegram bot for managing daily goals with **Uzbek** and **Russian** language support.

## Features

- ➕ Add daily goals
- ✅ Check/uncheck with checkboxes
- ✏️ Edit goals
- 🗑️ Delete goals
- 🧹 Clear all goals
- 🔔 Reminders at specified time
- 🌐 Uzbek / Russian language
- 📊 Progress tracking
- 💾 Data persists on your PC

## Setup

1. Get token from [@BotFather](https://t.me/BotFather) in Telegram
2. Edit `goals_bot.py` and replace `YOUR_BOT_TOKEN_HERE` with your token
3. Install dependencies:
   ```bash
   pip install python-telegram-bot
   ```
4. Run bot:
   ```bash
   python goals_bot.py
   ```
   Or on Windows, double-click `run_bot.bat`

## Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Start the bot |
| `/goals` | Show today's goals |
| `/add` | Add new goal |
| `/settings` | Open settings |

## Auto-start on Windows

The bot automatically adds itself to Windows startup. It will:
- Run when PC starts
- Restart automatically if closed
- Keep running indefinitely

## Files

```
.
├── goals_bot.py        # Main bot code
├── run_bot.bat         # Windows launcher
├── goals_settings.json # User settings
└── .gitignore
```

## Language

The bot supports:
- 🇺🇿 O'zbekcha (default)
- 🇷🇺 Русский

Change language in `/settings` menu.

## License

MIT
