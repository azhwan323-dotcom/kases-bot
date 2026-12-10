from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = "8674486570:AAEM0zUhM7xNcMRCQ6pK-Yu2Ae22TsUCK1w"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ربات کاسس روشن شد و کار می‌کند!")


def main():
    print("در حال اتصال به تلگرام...", flush=True)
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    print("ربات آماده دریافت پیام است.", flush=True)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
