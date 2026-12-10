import logging
import sqlite3
import jdatetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = "8674486570:AAFk14aI21wqOFJrbiiGKdOYLCc22OgKvI8"
ADMIN_ID = 8218445560

ADMIN_CARD = "6277601368307607"
ADMIN_CARD_NAME = "امینی"
ADMIN_PUBG_ID = "52192704109"

UC_ITEMS = {
    "uc_60": {"name": "60 UC", "price": 297000},
    "uc_180": {"name": "180 UC", "price": 891000},
    "uc_325": {"name": "325 UC", "price": 1515000},
    "uc_660": {"name": "660 UC", "price": 2985000},
}

CHICKEN_BUY_ITEMS = {
    "cb_1k": {"name": "1K Chicken", "price": 15000},
    "cb_10k": {"name": "10K Chicken", "price": 150000},
}

CHICKEN_SELL_ITEMS = {
    "cs_1k": {"name": "1K Chicken", "price": 12000},
    "cs_5k": {"name": "5K Chicken", "price": 60000},
}

REG_NAME, REG_PUBG_ID, WAITING_RECEIPT, SELL_CARD, SELL_VIDEO, SUPPORT_MSG = range(6)

logging.basicConfig(level=logging.INFO)


def init_db():
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "user_id INTEGER PRIMARY KEY, pubg_name TEXT, pubg_id TEXT)"
    )
    c.execute(
        "CREATE TABLE IF NOT EXISTS orders ("
        "order_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
        "order_type TEXT, item_name TEXT, price INTEGER, user_card TEXT, status TEXT)"
    )
    conn.commit()
    conn.close()


def get_user(user_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("SELECT pubg_name, pubg_id FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row


def save_user(user_id, pubg_name, pubg_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO users (user_id, pubg_name, pubg_id) VALUES (?, ?, ?)",
        (user_id, pubg_name, pubg_id),
    )
    conn.commit()
    conn.close()


def create_order(user_id, order_type, item_name, price, user_card=""):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO orders (user_id, order_type, item_name, price, user_card, status) "
        "VALUES (?, ?, ?, ?, ?, 'pending')",
        (user_id, order_type, item_name, price, user_card),
    )
    oid = c.lastrowid
    conn.commit()
    conn.close()
    return oid


def get_order(order_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
    row = c.fetchone()
    conn.close()
    return row


def set_status(order_id, status):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    conn.commit()
    conn.close()


def jalali_now():
    return jdatetime.datetime.now().strftime("%Y/%m/%d - %H:%M")


def main_kb():
    return ReplyKeyboardMarkup(
        [
            ["خرید یوسی", "خرید چیکن"],
            ["فروش چیکن به ما"],
            ["پروفایل من / ویرایش", "پشتیبانی"],
        ],
        resize_keyboard=True,
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user(update.effective_user.id)
    if user:
        await update.message.reply_text(
            f"سلام {user[0]} عزیز! به ربات کاسس خوش آمدید.\nآیدی پابجی: {user[1]}",
            reply_markup=main_kb(),
        )
        return ConversationHandler.END
    await update.message.reply_text(
        "سلام! به ربات کاسس خوش آمدید.\nلطفاً نام اکانت پابجی خود را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME


async def reg_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["pubg_name"] = update.message.text.strip()
    await update.message.reply_text("حالا آیدی عددی پابجی خود را وارد کنید:")
    return REG_PUBG_ID


async def reg_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pid = update.message.text.strip()
    if not pid.isdigit():
        await update.message.reply_text("آیدی پابجی باید فقط عدد باشد. دوباره وارد کنید:")
        return REG_PUBG_ID
    name = context.user_data["pubg_name"]
    save_user(update.effective_user.id, name, pid)
    await update.message.reply_text(
        f"ثبت‌نام انجام شد.\nنام: {name}\nآیدی: {pid}",
        reply_markup=main_kb(),
    )
    return ConversationHandler.END


async def edit_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "نام جدید اکانت پابجی را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME


async def uc_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    rows = [
        [InlineKeyboardButton(f"{v['name']} - {v['price']:,} ت", callback_data=f"buy_{k}")]
        for k, v in UC_ITEMS.items()
    ]
    await update.message.reply_text("لیست یوسی:", reply_markup=InlineKeyboardMarkup(rows))


async def chicken_buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    rows = [
        [InlineKeyboardButton(f"{v['name']} - {v['price']:,} ت", callback_data=f"buy_{k}")]
        for k, v in CHICKEN_BUY_ITEMS.items()
    ]
    await update.message.reply_text("خرید چیکن:", reply_markup=InlineKeyboardMarkup(rows))


async def buy_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    key = q.data.replace("buy_", "")
    if key in UC_ITEMS:
        item, otype = UC_ITEMS[key], "خرید یوسی"
    else:
        item, otype = CHICKEN_BUY_ITEMS[key], "خرید چیکن"
    context.user_data["pending_buy"] = {
        "order_type": otype,
        "item_name": item["name"],
        "price": item["price"],
    }
    await q.message.reply_text(
        f"محصول: {item['name']}\n"
        f"مبلغ: {item['price']:,} تومان\n"
        f"کارت: {ADMIN_CARD} ({ADMIN_CARD_NAME})\n"
        f"عکس فیش را بفرستید (یا /cancel):"
    )
    return WAITING_RECEIPT


async def receipt_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("لطفاً عکس فیش بفرستید:")
        return WAITING_RECEIPT
    uid = update.effective_user.id
    user = get_user(uid)
    p = context.user_data["pending_buy"]
    oid = create_order(uid, p["order_type"], p["item_name"], p["price"])
    kb = [
        [
            InlineKeyboardButton("ثبت کردن", callback_data=f"approve_buy_{oid}"),
            InlineKeyboardButton("رد کردن", callback_data=f"reject_buy_{oid}"),
        ]
    ]
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=(
            f"سفارش #{oid} ({p['order_type']})\n"
            f"آیتم: {p['item_name']} - {p['price']:,} ت\n"
            f"کاربر: {user[0]} ({user[1]})\n"
            f"آیدی تلگرام: {uid}"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await update.message.reply_text("رسید ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def chicken_sell_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    rows = [
        [InlineKeyboardButton(f"{v['name']} - {v['price']:,} ت", callback_data=f"sell_{k}")]
        for k, v in CHICKEN_SELL_ITEMS.items()
    ]
    await update.message.reply_text("فروش چیکن:", reply_markup=InlineKeyboardMarkup(rows))


async def sell_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    item = CHICKEN_SELL_ITEMS[q.data.replace("sell_", "")]
    context.user_data["pending_sell"] = {
        "item_name": item["name"],
        "price": item["price"],
    }
    await q.message.reply_text(
        f"فروش {item['name']} ({item['price']:,} ت)\nشماره کارت خود را بفرستید:"
    )
    return SELL_CARD


async def sell_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["pending_sell"]["user_card"] = update.message.text.strip()
    p = context.user_data["pending_sell"]
    await update.message.reply_text(
        f"1. {p['item_name']} را به آیدی {ADMIN_PUBG_ID} در بازی بفرستید.\n"
        f"2. از کل ارسال فیلم بگیرید و ویدیو را بفرستید:"
    )
    return SELL_VIDEO


async def sell_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.video:
        await update.message.reply_text("لطفاً ویدیو بفرستید:")
        return SELL_VIDEO
    uid = update.effective_user.id
    user = get_user(uid)
    p = context.user_data["pending_sell"]
    oid = create_order(uid, "فروش چیکن", p["item_name"], p["price"], p["user_card"])
    kb = [
        [
            InlineKeyboardButton("ثبت کردن", callback_data=f"approve_sell_{oid}"),
            InlineKeyboardButton("رد کردن", callback_data=f"reject_sell_{oid}"),
        ]
    ]
    await context.bot.send_video(
        chat_id=ADMIN_ID,
        video=update.message.video.file_id,
        caption=(
            f"فروش چیکن #{oid}\n"
            f"آیتم: {p['item_name']} - {p['price']:,} ت\n"
            f"کارت: {p['user_card']}\n"
            f"کاربر: {user[0]} ({user[1]})"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await update.message.reply_text("ویدیو ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    action, ocat, oid_s = q.data.split("_")
    oid = int(oid_s)
    order = get_order(oid)
    if not order:
        return
    _, uid, _, item_name, price, user_card, status = order
    if status != "pending":
        return
    dt = jalali_now()
    if action == "approve":
        set_status(oid, "approved")
        if ocat == "buy":
            msg = (
                f"سفارش شما ثبت شد.\n"
                f"محصول: {item_name}\n"
                f"مبلغ: {price:,} تومان\n"
                f"تاریخ: {dt}\n"
                f"کد پیگیری: #{oid}"
            )
        else:
            msg = (
                f"مبلغ فروش چیکن واریز شد.\n"
                f"آیتم: {item_name}\n"
                f"مبلغ: {price:,} تومان\n"
                f"کارت: {user_card}\n"
                f"تاریخ: {dt}\n"
                f"کد پیگیری: #{oid}"
            )
        await context.bot.send_message(chat_id=uid, text=msg)
        await q.edit_message_caption(caption=(q.message.caption or "") + f"\nتایید شد ({dt})")
    else:
        set_status(oid, "rejected")
        await context.bot.send_message(chat_id=uid, text=f"سفارش #{oid} رد شد.")
        await q.edit_message_caption(caption=(q.message.caption or "") + "\nرد شد")


async def support_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "پیام پشتیبانی را بنویسید (یا /cancel):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return SUPPORT_MSG


async def support_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"پشتیبانی از {u.full_name} ({u.id}):\n{update.message.text}",
    )
    await update.message.reply_text("پیام شما ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("لغو شد.", reply_markup=main_kb())
    return ConversationHandler.END


def main():
    try:
        init_db()
        app = Application.builder().token(BOT_TOKEN).build()

        conv_handler = ConversationHandler(
            entry_points=[
                CommandHandler("start", start),
                MessageHandler(filters.Regex("^پروفایل من / ویرایش$"), edit_profile),
                CallbackQueryHandler(buy_select, pattern="^buy_"),
                CallbackQueryHandler(sell_select, pattern="^sell_"),
                MessageHandler(filters.Regex("^پشتیبانی$"), support_start),
            ],
            states={
                REG_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_name)],
                REG_PUBG_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_id)],
                WAITING_RECEIPT: [MessageHandler(filters.PHOTO, receipt_photo)],
                SELL_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, sell_card)],
                SELL_VIDEO: [MessageHandler(filters.VIDEO, sell_video)],
                SUPPORT_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, support_recv)],
            },
            fallbacks=[CommandHandler("cancel", cancel)],
        )

        app.add_handler(conv_handler)
        app.add_handler(MessageHandler(filters.Regex("^خرید یوسی$"), uc_menu))
        app.add_handler(MessageHandler(filters.Regex("^خرید چیکن$"), chicken_buy_menu))
        app.add_handler(MessageHandler(filters.Regex("^فروش چیکن به ما$"), chicken_sell_menu))
        app.add_handler(CallbackQueryHandler(admin_decision, pattern="^(approve|reject)_"))

        print("ربات کاسس روشن شد...", flush=True)
        app.run_polling(drop_pending_updates=True)
    except Exception as e:
        print(f"خطای حیاتی در اجرای ربات: {e}", flush=True)
        raise


if __name__ == "__main__":
    main()
