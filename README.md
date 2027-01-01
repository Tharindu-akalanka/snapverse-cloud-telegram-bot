# Snapverse Cloud Telegram Bot

A Telegram bot for organizing and browsing personal files in category and folder
collections. Files are stored by Telegram file ID, with their organization
metadata kept locally in `storage.json`.

## Features

- Upload photos, videos, and documents to a category or folder
- Create folders and browse uploaded files
- View category and file counts
- Keep storage metadata in a local JSON file

## Tech stack

- Python
- `python-telegram-bot`
- `python-dotenv` for optional local `.env` loading
- Telegram Bot API

## Run locally

1. Install Python 3.10 or later.
2. Create and activate a virtual environment:

   ```sh
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\Scripts\activate`.
3. Install dependencies:

   ```sh
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and set `TELEGRAM_BOT_TOKEN` to your bot's
   token. Alternatively, export that environment variable directly.
5. Start the bot:

   ```sh
   python Drive_bot.py
   ```

The bot creates `storage.json` on first run. Both `.env` and `storage.json`
are intentionally excluded from Git; do not commit real credentials or
personal storage metadata.
