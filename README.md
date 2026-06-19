# Family Grocery & Expense Bot

A Telegram bot that lets your family photograph receipts and invoices. Claude AI reads and categorizes every item automatically, stores everything in a local SQLite database, and answers spending questions in plain language.

## Features

- **Photo → data**: send a receipt photo and get back a categorized summary in seconds
- **Broad categories**: groceries, restaurant/dining, home repair, garden, children's education, healthcare, clothing, electronics, and more — Claude infers the right category from the item name
- **Multi-user**: whitelist multiple Telegram accounts (e.g. both partners); each receipt is tagged with who submitted it
- **Date fallback**: if a receipt has no date, today's date is used automatically
- **Natural language queries**: ask things like "how much did we spend on restaurants last month?" or "summarize grocery spending this week"
- **Runs locally**: all data stays on your own server; images saved to disk, metadata in SQLite

## Requirements

- Python 3.10+
- [Claude Code CLI](https://claude.ai/code) installed and authenticated (`claude` must be on PATH)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- Linux server with systemd (for the service file)

## Setup

```bash
git clone https://github.com/your-username/grocery-bot.git
cd grocery-bot
sudo bash setup.sh
```

`setup.sh` will:
- install Python dependencies
- create `.env` from `.env.example` with paths pre-filled
- install and register the systemd service

Then fill in your credentials:

```bash
nano .env
```

```
TELEGRAM_TOKEN=your_bot_token_from_botfather
ALLOWED_USERS=123456789,987654321   # get IDs via @userinfobot
DB_PATH=/path/to/grocery.db
RECEIPTS_DIR=/path/to/receipts
```

Start the bot:

```bash
systemctl enable grocery-bot
systemctl start grocery-bot
journalctl -u grocery-bot -f   # watch logs
```

## Usage

1. Open Telegram and search for your bot by username
2. Send `/start`
3. Send a photo of any receipt or invoice
4. The bot replies with a categorized breakdown
5. Ask spending questions in plain text at any time

### Example questions

- *How much did I spend last week?*
- *Summarize restaurant spending this month*
- *What groceries did we buy recently?*
- *How much have we spent on home repair?*
- *What fruits should I buy for the kids?*

## Family profile

Edit `config.py` to match your household — family size and ages help Claude give better grocery recommendations:

```python
FAMILY = {
    "description": "Two adults, one 4-year-old boy, one 7-year-old girl",
    ...
}
```

## Categories

| Group | Categories |
|-------|-----------|
| Groceries | `vegetable` `fruit` `meat` `seafood` `dairy` `eggs` `bread` `beverage` `alcohol` `snack` `frozen` `canned` `condiment` |
| Household | `cleaning` `personal_care` `home_repair` `garden` `furniture` `appliance` |
| Dining | `restaurant` `takeout` `cafe` `bakery` |
| Children | `education` `kids_activity` `toys` `kids_clothing` |
| Health | `pharmacy` `healthcare` `supplement` |
| Other | `clothing` `electronics` `transportation` `other` |

## Project structure

```
bot.py              — Telegram bot, photo handler, query handler
receipt_parser.py   — calls Claude CLI to parse receipt images
query_handler.py    — calls Claude CLI to answer spending questions
database.py         — SQLite helpers (init, save, query)
config.py           — env vars and family profile
setup.sh            — one-shot install script
grocery-bot.service — systemd unit template
.env.example        — config template (copy to .env)
```

## Security

- Only Telegram user IDs listed in `ALLOWED_USERS` can interact with the bot
- `.env` and the database are excluded from version control via `.gitignore`
- Receipt images are stored locally and never sent to third parties (Claude runs via local CLI)

## License

MIT
