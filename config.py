import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
# Comma-separated Telegram user IDs allowed to use the bot (leave empty to allow all)
ALLOWED_USERS = [u.strip() for u in os.getenv("ALLOWED_USERS", "").split(",") if u.strip()]

DB_PATH = os.getenv("DB_PATH", "/root/grocery/grocery.db")
RECEIPTS_DIR = os.getenv("RECEIPTS_DIR", "/root/grocery/receipts")

FAMILY = {
    "description": "Two adults, one 4-year-old boy, one 7-year-old girl",
    "members": [
        {"type": "adult"},
        {"type": "adult"},
        {"type": "child", "age": 4, "gender": "boy"},
        {"type": "child", "age": 7, "gender": "girl"},
    ]
}
