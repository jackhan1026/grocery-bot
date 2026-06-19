import os
import logging
from pathlib import Path
from datetime import datetime

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from config import TELEGRAM_TOKEN, ALLOWED_USERS, RECEIPTS_DIR
from database import init_db, save_receipt, get_receipt_count
from receipt_parser import parse_receipt
from query_handler import handle_query

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

Path(RECEIPTS_DIR).mkdir(parents=True, exist_ok=True)


def is_allowed(user_id: int) -> bool:
    if not ALLOWED_USERS:
        return True
    return str(user_id) in ALLOWED_USERS


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "家庭账本助手已就绪！\n\n"
        "📸 发送收据/发票照片即可自动记录\n"
        "支持：超市、餐厅、家装、花园、教育等各类消费\n\n"
        "💬 也可以直接问我：\n"
        "• 上周花了多少钱？\n"
        "• 这个月餐厅消费多少？\n"
        "• 最近买了哪些蔬菜？\n"
        "• 家装类支出汇总\n"
        "• 孩子教育费用统计"
    )


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update.effective_user.id):
        return
    count = get_receipt_count()
    await update.message.reply_text(f"Total receipts recorded: {count}")


def format_receipt_summary(data: dict, receipt_id: int, submitted_by: str | None = None) -> str:
    store = data.get("store") or "Unknown store"
    date = data.get("date") or "Unknown date"
    time_ = data.get("time") or ""
    subtotal = data.get("subtotal")
    tax = data.get("tax")
    total = data.get("total") or 0
    items = data.get("items") or []

    # Group items by category
    groups: dict[str, list] = {}
    for item in items:
        cat = (item.get("category") or "other").capitalize()
        groups.setdefault(cat, []).append(item)

    lines = []
    lines.append(f"<b>🧾 Receipt #{receipt_id} — {store}</b>")
    date_line = f"📅 {date}{'  🕐 ' + time_ if time_ else ''}"
    if submitted_by:
        date_line += f"  👤 {submitted_by}"
    lines.append(date_line)
    lines.append("")

    for category, cat_items in sorted(groups.items()):
        lines.append(f"<b>{category}</b>")
        for item in cat_items:
            name = item.get("name", "?")
            price = item.get("price") or 0
            qty = item.get("quantity") or 1
            if qty and qty != 1:
                lines.append(f"  • {name}  x{qty}  —  <b>${price:.2f}</b>")
            else:
                lines.append(f"  • {name}  —  <b>${price:.2f}</b>")

    lines.append("")
    lines.append("─" * 28)
    if subtotal is not None:
        lines.append(f"Subtotal:   ${subtotal:.2f}")
    if tax is not None:
        lines.append(f"Tax:        ${tax:.2f}")
    lines.append(f"<b>Total:      ${total:.2f}</b>")

    return "\n".join(lines)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text("Sorry, you are not authorized to use this bot.")
        return

    msg = await update.message.reply_text("Receipt received! Analyzing with Claude... (this may take 30-60 seconds)")

    # Download the highest-resolution version of the photo
    photo = update.message.photo[-1]
    tg_file = await context.bot.get_file(photo.file_id)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    image_path = os.path.join(RECEIPTS_DIR, f"receipt_{timestamp}.jpg")
    await tg_file.download_to_drive(image_path)
    logger.info(f"Saved receipt image: {image_path}")

    try:
        data = parse_receipt(image_path)
        user = update.effective_user
        submitted_by = user.full_name or user.username or str(user.id)
        receipt_id = save_receipt(data, image_path, submitted_by=submitted_by)

        reply = format_receipt_summary(data, receipt_id, submitted_by=submitted_by)
        await msg.edit_text(reply, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Receipt parsing failed: {e}", exc_info=True)
        await msg.edit_text(
            f"Could not parse receipt.\nError: {e}\n\n"
            f"The image was saved — you can retry or add items manually."
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update.effective_user.id):
        return

    user_message = update.message.text.strip()
    if not user_message or user_message.startswith("/"):
        return

    msg = await update.message.reply_text("Thinking...")

    try:
        response = handle_query(user_message)
        await msg.edit_text(response)
    except Exception as e:
        logger.error(f"Query failed: {e}", exc_info=True)
        await msg.edit_text(f"Error processing your question: {e}")


def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN is not set in .env")

    init_db()
    logger.info("Database initialized")

    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot polling started")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
