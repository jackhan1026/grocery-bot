import sqlite3
import json
from datetime import datetime
from config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS receipts (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        store        TEXT,
        date         TEXT,
        time         TEXT,
        subtotal     REAL,
        tax          REAL,
        total        REAL,
        image_path   TEXT,
        created_at   TEXT,
        raw_json     TEXT,
        submitted_by TEXT
    )''')
    # migrate existing databases that lack submitted_by
    cols = [r[1] for r in c.execute("PRAGMA table_info(receipts)").fetchall()]
    if "submitted_by" not in cols:
        c.execute("ALTER TABLE receipts ADD COLUMN submitted_by TEXT")
    c.execute('''CREATE TABLE IF NOT EXISTS items (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_id  INTEGER,
        name        TEXT,
        price       REAL,
        quantity    REAL DEFAULT 1,
        category    TEXT,
        FOREIGN KEY (receipt_id) REFERENCES receipts(id)
    )''')
    conn.commit()
    conn.close()


def save_receipt(data: dict, image_path: str, submitted_by: str | None = None) -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        '''INSERT INTO receipts (store, date, time, subtotal, tax, total, image_path, created_at, raw_json, submitted_by)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (
            data.get("store"), data.get("date"), data.get("time"),
            data.get("subtotal"), data.get("tax"), data.get("total"),
            image_path, datetime.now().isoformat(), json.dumps(data), submitted_by,
        ),
    )
    receipt_id = c.lastrowid
    for item in data.get("items", []):
        c.execute(
            '''INSERT INTO items (receipt_id, name, price, quantity, category)
               VALUES (?, ?, ?, ?, ?)''',
            (receipt_id, item.get("name"), item.get("price"),
             item.get("quantity", 1), item.get("category")),
        )
    conn.commit()
    conn.close()
    return receipt_id


def get_grocery_data(days: int | None = None) -> str:
    """Return formatted purchase history for Claude to analyze."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if days:
        c.execute(
            '''SELECT r.store, r.date, r.time, r.total,
                      i.name, i.price, i.quantity, i.category
               FROM receipts r
               JOIN items i ON r.id = i.receipt_id
               WHERE r.date >= date('now', ?)
               ORDER BY r.date DESC''',
            (f"-{days} days",),
        )
    else:
        c.execute(
            '''SELECT r.store, r.date, r.time, r.total,
                      i.name, i.price, i.quantity, i.category
               FROM receipts r
               JOIN items i ON r.id = i.receipt_id
               ORDER BY r.date DESC
               LIMIT 1000''',
        )
    rows = c.fetchall()
    conn.close()

    if not rows:
        return "No grocery purchase history recorded yet."

    receipts: dict[str, list[str]] = {}
    for store, date, time_, total, name, price, qty, category in rows:
        key = f"{date} {time_ or ''} | {store or 'Unknown store'} | Total: ${total or 0:.2f}"
        receipts.setdefault(key, []).append(
            f"  - {name}: ${price or 0:.2f} x{qty or 1} [{category or 'other'}]"
        )

    lines = []
    for header, items in receipts.items():
        lines.append(header)
        lines.extend(items)
    return "\n".join(lines)


def get_receipt_count() -> int:
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    conn.close()
    return count
