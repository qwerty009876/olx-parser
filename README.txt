OLX Parser Telegram Bot

A Telegram bot that monitors OLX listings and notifies users whenever new ads matching their search queries are published.

Features

- Add multiple search queries
- Receive notifications about new listings every minute
- View and manage your active search subscriptions

Getting Started

1. Clone the repository

```bash
git clone https://github.com/qwerty009876/olx-parser.git
cd olx-parser
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Create a `.env` file

```env
BOT_TOKEN=your_bot_token
```

4. Run the bot

```bash
python bot.py
```

Project Structure

```
├── bot.py             # Entry point
├── config.py          # Configuration
├── database.py        # Database operations
├── parser.py          # OLX page parser
└── handlers/
    └── user.py        # User command handlers
```
