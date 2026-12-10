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

# ================= تنظیمات اصلی ربات =================
BOT_TOKEN = "8674486570:AAEM0zUhM7xNcMRCQ6pK-Yu2Ae22TsUCK1w"
ADMIN_ID = 8218445560

ADMIN_CARD = "6277601368307607"
ADMIN_CARD_NAME = "امینی"
ADMIN_PUBG_ID = "52192704109"

# ================= لیست قیمت‌ها =================
UC_ITEMS = {
    "uc_60": {"name": "۶۰ یوسی", "price": 297000},
    "uc_120": {"name": "۱۲۰ یوسی", "price": 594000},
    "uc_180": {"name": "۱۸۰ یوسی", "price": 891000},
    "uc_240": {"name": "۲۴۰ یوسی", "price": 1188000},
    "uc_325": {"name": "۳۲۵ یوسی", "price": 1515000},
    "uc_385": {"name": "۳۸۵ یوسی", "price": 1810000},
    "uc_660": {"name": "۶۶۰ یوسی", "price": 2985000},
    "uc_720": {"name": "۷۲۰ یوسی", "price": 3285000},
    "uc_985": {"name": "۹۸۵ یوسی", "price": 4485000},
    "uc_1320": {"name": "۱۳۲۰ یوسی", "price": 5950000},
    "uc_1800": {"name": "۱۸۰۰ یوسی", "price": 7550000},
    "uc_2460": {"name": "۲۴۶۰ یوسی", "price": 10510000},
    "uc_3850": {"name": "۳۸۵۰ یوسی", "price": 14870000},
    "uc_5650": {"name": "۵۶۵۰ یوسی", "price": 22370000},
    "uc_8100": {"name": "۸۱۰۰ یوسی", "price": 29360000},
    "uc_16200": {"name": "۱۶۲۰۰ یوسی", "price": 58620000},
}

CHICKEN_BUY_ITEMS = {
    "cb_1k": {"name": "۱ کا چیکن", "price": 15000},
    "cb_10k": {"name": "۱۰ کا چیکن", "price": 150000},
    "cb_25k": {"name": "۲۵ کا چیکن", "price": 375000},
    "cb_45k": {"name": "۴۵ کا چیکن", "price": 675000},
    "cb_75k": {"name": "۷۵ کا چیکن", "price": 1150000},
    "cb_100k": {"name": "۱۰۰ کا چیکن", "price": 1600000},
}

CHICKEN_SELL_ITEMS = {
    "cs_1k": {"name": "۱ کا چیکن", "price": 12000},
    "cs_5k": {"name": "۵ کا چیکن", "price": 60000},
    "cs_15k": {"name": "۱۵ کا چیکن", "price": 180000},
    "cs_40k": {"name": "۴۰ کا چیکن", "price": 470000},
    "cs_55k": {"name": "۵۵ کا چیکن", "price": 650000},
}

(
    REG_NAME,
    REG_PUBG_ID,
    WAITING_RECEIPT,
    SELL_CARD,
    SELL_VIDEO,
    SUPPORT_MSG,
) = range(6)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

def init_db():
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        """CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            pubg_name TEXT,
            pubg_id TEXT
        )"""
    )
    c.execute(
        """CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            order_type TEXT,
            item_name TEXT,
            price INTEGER,
            user_card TEXT,
            status TEXT
        )"""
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
        "INSERT INTO orders (user_id, order_type, item_name, price, user_card, status) VALUES (?, ?, ?, ?, ?, 'pending')",
        (user_id, order_type, item_name, price, user_card),
    )
    order_id = c.lastrowid
    conn.commit()
    conn.close()
    return order_id

def get_order(order_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
    row = c.fetchone()
    conn.close()
    return row

def update_order_status(order_id, status):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    conn.commit()
    conn.close()

def get_jalali_date():
    now = jdatetime.datetime.now()
    return now.strftime("%Y/%m/%d - %H:%M")

def main_menu_keyboard():
    keyboard = [
        ["💎 خرید یوسی", "🍗 خرید چیکن"],
        ["💰 فروش چیکن به ما"],
        ["👤 پروفایل من / ویرایش", "🎧 پشتیبانی"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    if user:
        await update.message.reply_text(
            f"سلام {user[0]} عزیز! به ربات **کاسِس** خوش آمدید 🌹\n"
            f"آیدی پابجی ثبت شده شما: `{user[1]}`\n\n"
            "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:",
            reply_markup=main_menu_keyboard(),
            parse_mode="Markdown",
        )
        return ConversationHandler.END
    else:
        await update.message.reply_text(
            "سلام! به ربات **کاسِس** خوش آمدید 🌹\n\n"
            "برای استفاده از خدمات ربات، ابتدا باید ثبت‌نام کنید.\n"
            "لطفاً **نام اکانت پابجی (Pubg Name)** خود را وارد کنید:",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )
        return REG_NAME

async def register_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["pubg_name"] = update.message.text.strip()
    await update.message.reply_text(
        "عالی! حالا لطفاً **آیدی عددی پابجی (Pubg ID)** خود را وارد کنید:"
    )
    return REG_PUBG_ID

async def register_pubg_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pubg_id = update.message.text.strip()
    if not pubg_id.isdigit():
        await update.message.reply_text("❌ آیدی پابجی باید فقط شامل اعداد باشد. لطفاً دوباره وارد کنید:")
        return REG_PUBG_ID

    pubg_name = context.user_data["pubg_name"]
    save_user(update.effective_user.id, pubg_name, pubg_id)
    await update.message.reply_text(
        f"✅ ثبت‌نام شما با موفقیت انجام شد!\n\n"
        f"👤 نام پابجی: **{pubg_name}**\n"
        f"🆔 آیدی عددی: `{pubg_id}`\n\n"
        "حالا می‌توانید سفارش خود را ثبت کنید:",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown",
    )
    return ConversationHandler.END

async def edit_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "برای ویرایش اطلاعات، لطفاً **نام جدید اکانت پابجی** خود را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME

async def show_uc_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)

    keyboard = []
    row = []
    for key, val in UC_ITEMS.items():
        btn_text = f"{val['name']} - {val['price']:,} ت"
        row.append(InlineKeyboardButton(btn_text, callback_data=f"buy_{key}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    await update.message.reply_text(
        "💎 **لیست قیمت بسته‌های یوسی:**\nبسته مورد نظر خود را انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

async def show_chicken_buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)

    keyboard = []
    for key, val in CHICKEN_BUY_ITEMS.items():
        btn_text = f"{val['name']} - {val['price']:,} تومان"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"buy_{key}")])

    await update.message.reply_text(
        "🍗 **لیست قیمت خرید چیکن:**\nتعداد مورد نظر خود را انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

async def handle_buy_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    item_key = query.data.replace("buy_", "")

    if item_key in UC_ITEMS:
        item = UC_ITEMS[item_key]
        order_type = "خرید یوسی"
    else:
        item = CHICKEN_BUY_ITEMS[item_key]
        order_type = "خرید چیکن"

    context.user_data["pending_buy"] = {
        "order_type": order_type,
        "item_name": item["name"],
        "price": item["price"],
    }

    text = (
        f"🛒 **فاکتور سفارش شما:**\n\n"
        f"📦 محصول: **{item['name']}**\n"
        f"💳 مبلغ قابل پرداخت: **{item['price']:,} تومان**\n\n"
        f"لطفاً مبلغ فوق را به شماره کارت زیر واریز کرده و **عکس فیش واریزی** را همینجا ارسال کنید:\n\n"
        f"💳 شماره کارت: `{ADMIN_CARD}`\n"
        f"👤 به نام: **{ADMIN_CARD_NAME}**\n\n"
        "❌ برای انصراف /cancel را بزنید."
    )
    await query.message.reply_text(text, parse_mode="Markdown")
    return WAITING_RECEIPT

async def receive_receipt_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("⚠️ لطفاً فقط **عکس** رسید واریزی را ارسال کنید:")
        return WAITING_RECEIPT

    user_id = update.effective_user.id
    user = get_user(user_id)
    pending = context.user_data.get("pending_buy")

    order_id = create_order(
        user_id, pending["order_type"], pending["item_name"], pending["price"]
    )

    photo_file_id = update.message.photo[-1].file_id
    admin_caption = (
        f"🔔 **سفارش جدید ({pending['order_type']})**\n\n"
        f"🔢 کد سفارش: `#{order_id}`\n"
        f"📦 آیتم: **{pending['item_name']}**\n"
        f"💰 مبلغ: **{pending['price']:,} تومان**\n"
        f"👤 نام پابجی: **{user[0]}**\n"
        f"🆔 آیدی عددی پابجی: `{user[1]}`\n"
        f"📱 آیدی تلگرام کاربر: `{user_id}`"
    )

    keyboard = [
        [
            InlineKeyboardButton("✅ ثبت کردن", callback_data=f"approve_buy_{order_id}"),
            InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_buy_{order_id}"),
        ]
    ]

    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=photo_file_id,
        caption=admin_caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

    await update.message.reply_text(
        "✅ رسید شما با موفقیت دریافت شد و برای ادمین ارسال گردید.\n"
        "پس از بررسی و واریز به اکانت شما، پیام تایید برایتان ارسال خواهد شد.",
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END

async def show_chicken_sell_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)

    keyboard = []
    for key, val in CHICKEN_SELL_ITEMS.items():
        btn_text = f"{val['name']} - خرید ما: {val['price']:,} تومان"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"sell_{key}")])

    await update.message.reply_text(
        "💰 **فروش چیکن به ربات کاسِس:**\n"
        "تعداد چیکنی که قصد فروش دارید را انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

async def handle_sell_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    item_key = query.data.replace("sell_", "")
    item = CHICKEN_SELL_ITEMS[item_key]

    context.user_data["pending_sell"] = {
        "item_name": item["name"],
        "price": item["price"],
    }

    await query.message.reply_text(
        f"شما قصد فروش **{item['name']}** به مبلغ **{item['price']:,} تومان** را دارید.\n\n"
        "لطفاً ابتدا **شماره کارت بانکی** خود را جهت واریز وجه وارد کنید:",
        parse_mode="Markdown",
    )
    return SELL_CARD

async def receive_sell_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    card = update.message.text.strip()
    context.user_data["pending_sell"]["user_card"] = card
    pending = context.user_data["pending_sell"]

    await update.message.reply_text(
        f"✅ شماره کارت `{card}` ثبت شد.\n\n"
        f"⚠️ **مراحل ارسال چیکن:**\n"
        f"۱. وارد بازی شوید و **{pending['item_name']}** را به آیدی عددی زیر ارسال کنید:\n"
        f"🆔 آیدی پابجی ما: `{ADMIN_PUBG_ID}`\n\n"
        f"۲. **از لحظه شروع ارسال چیکن تا اتمام آن، اسکرین‌رکورد (فیلم) بگیرید.**\n"
        f"۳. فیلم ضبط شده را همینجا برای ربات ارسال کنید:",
        parse_mode="Markdown",
    )
    return SELL_VIDEO

async def receive_sell_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.video:
        await update.message.reply_text("⚠️ لطفاً **ویدیو (فیلم)** ارسال چیکن را آپلود کنید:")
        return SELL_VIDEO

    user_id = update.effective_user.id
    user = get_user(user_id)
    pending = context.user_data.get("pending_sell")

    order_id = create_order(
        user_id,
        "فروش چیکن",
        pending["item_name"],
        pending["price"],
        pending["user_card"],
    )

    video_file_id = update.message.video.file_id
    admin_caption = (
        f"📥 **درخواست فروش چیکن کاربر**\n\n"
        f"🔢 کد سفارش: `#{order_id}`\n"
        f"🍗 تعداد چیکن: **{pending['item_name']}**\n"
        f"💵 مبلغ قابل واریز به کاربر: **{pending['price']:,} تومان**\n"
        f"💳 شماره کارت کاربر: `{pending['user_card']}`\n"
        f"👤 نام پابجی کاربر: **{user[0]}**\n"
        f"🆔 آیدی پابجی کاربر: `{user[1]}`"
    )

    keyboard = [
        [
            InlineKeyboardButton("✅ ثبت کردن (واریز شد)", callback_data=f"approve_sell_{order_id}"),
            InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_sell_{order_id}"),
        ]
    ]

    await context.bot.send_video(
        chat_id=ADMIN_ID,
        video=video_file_id,
        caption=admin_caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
    )

    await update.message.reply_text(
        "✅ ویدیو شما با موفقیت برای ادمین ارسال شد.\n"
        "پس از بررسی ویدیو، مبلغ به شماره کارت شما واریز و رسید آن برایتان ارسال می‌شود.",
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END

async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    parts = data.split("_")
    action = parts[0]
    order_cat = parts[1]
    order_id = int(parts[2])

    order = get_order(order_id)
    if not order:
        await query.edit_message_caption(caption="❌ سفارش یافت نشد.")
        return

    _, user_id, order_type, item_name, price, user_card, status = order
    if status != "pending":
        await query.answer("این سفارش قبلاً بررسی شده است!", show_alert=True)
        return

    date_str = get_jalali_date()

    if action == "approve":
        update_order_status(order_id, "approved")
        if order_cat == "buy":
            user_msg = (
                f"سلام، ممنون که از **ربات کاسِس** خرید کردید! 🌹\n\n"
                f"✅ سفارش شما با موفقیت تکمیل شد.\n"
                f"📦 محصول: **{item_name}**\n"
                f"💰 مبلغ پرداختی: **{price:,} تومان**\n"
                f"📅 تاریخ: `{date_str}`\n"
                f"🔢 کد پیگیری: `#{order_id}`"
            )
        else:
            user_msg = (
                f"✅ **تاییدیه واریز وجه از طرف ربات کاسِس** 🌹\n\n"
                f"مبلغ فروش چیکن به حساب شما واریز شد:\n"
                f"🍗 تعداد چیکن: **{item_name}**\n"
                f"💵 مبلغ واریزی: **{price:,} تومان**\n"
                f"💳 به کارت: `{user_card}`\n"
                f"📅 تاریخ: `{date_str}`\n"
                f"🔢 کد پیگیری: `#{order_id}`"
            )

        await context.bot.send_message(chat_id=user_id, text=user_msg, parse_mode="Markdown")
        await query.edit_message_caption(
            caption=query.message.caption + f"\n\n✅ **تایید و ثبت شد در {date_str}**",
            parse_mode="Markdown",
        )

    elif action == "reject":
        update_order_status(order_id, "rejected")
        user_msg = (
            f"❌ متأسفانه سفارش شما با کد پیگیری `#{order_id}` ({item_name}) توسط مدیریت رد شد.\n"
            "در صورت وجود هرگونه سوال یا مشکل، از بخش **پشتیبانی** با ما در ارتباط باشید."
        )
        await context.bot.send_message(chat_id=user_id, text=user_msg, parse_mode="Markdown")
        await query.edit_message_caption(
            caption=query.message.caption + "\n\n❌ **رد شد**",
            parse_mode="Markdown",
        )

async def support_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎧 **پشتیبانی ربات کاسِس**\n"
        "لطفاً پیام، سوال یا مشکل خود را بنویسید تا مستقیماً برای ادمین ارسال شود:\n\n"
        "(برای بازگشت /cancel را بزنید)",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )
    return SUPPORT_MSG

async def support_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = get_user(user.id)
    pubg_info = f"{db_user[0]} (`{db_user[1]}`)" if db_user else "ثبت‌نام نشده"

    admin_text = (
        f"📩 **پیام جدید پشتیبانی**\n"
        f"👤 کاربر: {user.full_name} (`{user.id}`)\n"
        f"🎮 اکانت پابجی: {pubg_info}\n\n"
        f"📝 متن پیام:\n{update.message.text}\n\n"
        f"💡 *برای پاسخ به این پیام، روی همین پیام Reply بزنید.*"
    )
    await context.bot.send_message(chat_id=ADMIN_ID, text=admin_text, parse_mode="Markdown")
    await update.message.reply_text(
        "✅ پیام شما به پشتیبانی ارسال شد. به زودی پاسخ داده خواهد شد.",
        reply_markup=main_menu_keyboard(),
    )
    return ConversationHandler.END

async def admin_reply_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not update.message.reply_to_message:
        return

    orig_text = update.message.reply_to_message.text or ""
    if "پیام جدید پشتیبانی" in orig_text:
        try:
            user_id_str = orig_text.split("(`")[1].split("`)")[0]
            target_user_id = int(user_id_str)
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"🎧 **پاسخ پشتیبانی ربات کاسِس:**\n\n{update.message.text}",
                parse_mode="Markdown",
            )
            await update.message.reply_text("✅ پاسخ شما برای کاربر ارسال شد.")
        except Exception as e:
            await update.message.reply_text(f"❌ خطا در ارسال پاسخ: {e}")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "عملیات لغو شد.", reply_markup=main_menu_keyboard()
    )
    return ConversationHandler.END

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex("^👤 پروفایل من / ویرایش$"), edit_profile),
            CallbackQueryHandler(handle_buy_selection, pattern="^buy_"),
            CallbackQueryHandler(handle_sell_selection, pattern="^sell_"),
            MessageHandler(filters.Regex("^🎧 پشتیبانی$"), support_start),
        ],
        states={
            REG_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, register_name)],
            REG_PUBG_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, register_pubg_id)],
            WAITING_RECEIPT: [MessageHandler(filters.PHOTO, receive_receipt_photo)],
            SELL_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_sell_card)],
            SELL_VIDEO: [MessageHandler(filters.VIDEO, receive_sell_video)],
            SUPPORT_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, support_receive)],
        },
        
