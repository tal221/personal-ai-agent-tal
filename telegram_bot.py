
import os
import logging

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from main import run_agent

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = os.getenv("ALLOWED_TELEGRAM_USER_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    if not ALLOWED_USER_ID:
        await update.message.reply_text(
            f"מזהה Telegram שלך הוא: {user_id}\n"
            "הוסף אותו לקובץ .env בשורה:\n"
            f"ALLOWED_TELEGRAM_USER_ID={user_id}"
        )
        return

    if str(user_id) != ALLOWED_USER_ID:
        await update.message.reply_text("אין לך הרשאה להשתמש בבוט.")
        return

    await update.message.reply_text(
        "שלום! Personal AI Agent מחובר ומוכן לפעולה.\n"
        "אפשר לדבר איתי בעברית."
    )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    if not ALLOWED_USER_ID or str(user_id) != ALLOWED_USER_ID:
        await update.message.reply_text(
            "אין לך הרשאה להשתמש בבוט."
        )
        return

    user_text = update.message.text

    await update.message.chat.send_action("typing")

    try:
        answer = await __import__("asyncio").to_thread(
            run_agent,
            user_text
        )

        await update.message.reply_text(answer or "לא התקבלה תשובה.")

    except Exception as e:
        logging.exception("Agent error")
        await update.message.reply_text(
            f"אירעה שגיאה בעיבוד הבקשה: {e}"
        )


def main():

    if not TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN חסר בקובץ .env")

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    print("Telegram Agent is running...")

    application.run_polling()


if __name__ == "__main__":
    main()
    