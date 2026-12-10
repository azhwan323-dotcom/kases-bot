import logging
import re
import sqlite3
import jdatetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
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

BOT_TOKEN = "8674486570:AAEM0zUhM7xNcMRCQ6pK-Yu2Ae22TsUCK1w"
BOT_USERNAME = "Cases_Ai_1_bot"  # یوزرنیم ربات بدون @ (در صورت تغییر، اینجا را به‌روز کن)
ADMIN_ID = 8218445560
MINI_APP_URL = "https://example.com/kases-miniapp"  # آدرس مینی‌اپ خودت را اینجا قرار بده

ADMIN_CARD = "6277601368307607"
ADMIN_CARD_NAME = "امینی"
ADMIN_PUBG_ID = "52192704109"

# لیست خرید یوسی (قیمت پایه از عکس * 1000 + سود پله‌به‌پله)
UC_ITEMS = {
    "uc_60": {"name": "60 UC", "price": 292000 + 5000},
    "uc_120": {"name": "120 UC", "price": 584000 + 15000},
    "uc_180": {"name": "180 UC", "price": 876000 + 35000},
    "uc_240": {"name": "240 UC", "price": 1168000 + 50000},
    "uc_325": {"name": "325 UC", "price": 1490000 + 70000},
    "uc_385": {"name": "385 UC", "price": 1780000 + 85000},
    "uc_660": {"name": "660 UC", "price": 2950000 + 120000},
    "uc_720": {"name": "720 UC", "price": 3245000 + 140000},
    "uc_985": {"name": "985 UC", "price": 4440000 + 180000},
    "uc_1320": {"name": "1320 UC", "price": 5900000 + 230000},
    "uc_1800": {"name": "1800 UC", "price": 7490000 + 290000},
    "uc_2460": {"name": "2460 UC", "price": 10440000 + 380000},
    "uc_3850": {"name": "3850 UC", "price": 14790000 + 520000},
    "uc_5650": {"name": "5650 UC", "price": 22280000 + 750000},
    "uc_8100": {"name": "8100 UC", "price": 29260000 + 950000},
    "uc_16200": {"name": "16200 UC", "price": 58520000 + 1800000},
}

# لیست خرید چیکن توسط کاربر (مبنای هر 1K = 13,000 تومان + سود پلکانی تا 200K)
CHICKEN_BUY_ITEMS = {
    "cb_1k": {"name": "1K Chicken", "price": 13000 + 2000},
    "cb_15k": {"name": "15K Chicken", "price": 195000 + 15000},
    "cb_35k": {"name": "35K Chicken", "price": 455000 + 30000},
    "cb_60k": {"name": "60K Chicken", "price": 780000 + 45000},
    "cb_100k": {"name": "100K Chicken", "price": 1300000 + 70000},
    "cb_150k": {"name": "150K Chicken", "price": 1950000 + 100000},
    "cb_200k": {"name": "200K Chicken", "price": 2600000 + 130000},
}

# لیست فروش چیکن به ما توسط کاربر (مبنای هر 1K = 12,000 تومان + افزایش پله‌به‌پله تا 300K)
CHICKEN_SELL_ITEMS = {
    "cs_1k": {"name": "1K Chicken", "price": 12000},
    "cs_15k": {"name": "15K Chicken", "price": 180000 + 5000},
    "cs_35k": {"name": "35K Chicken", "price": 420000},
    "cs_60k": {"name": "60K Chicken", "price": 720000 + 15000},
    "cs_100k": {"name": "100K Chicken", "price": 1200000 + 30000},
    "cs_150k": {"name": "150K Chicken", "price": 1800000 + 50000},
    "cs_220k": {"name": "220K Chicken", "price": 2640000 + 80000},
    "cs_300k": {"name": "300K Chicken", "price": 3600000 + 120000},
}

# لیست یوسی و چیکن رایگان (60 UC = 26 امتیاز، هر 1K چیکن = 2 امتیاز)
FREE_REWARD_ITEMS = {
    "free_uc_60": {"name": "60 UC رایگان", "points": 26},
    "free_chk_1k": {"name": "1K Chicken رایگان", "points": 2},
    "free_chk_5k": {"name": "5K Chicken رایگان", "points": 10},
    "free_chk_10k": {"name": "10K Chicken رایگان", "points": 20},
    "free_chk_15k": {"name": "15K Chicken رایگان", "points": 30},
}

REG_NAME, REG_PUBG_ID, WAITING_RECEIPT, SELL_CARD, SELL_VIDEO, SUPPORT_MSG = range(6)

logging.basicConfig(level=logging.INFO)


def validate_pubg_name(name: str):
    """بررسی صحت نام اکانت پابجی."""
    name = " ".join(name.strip().split())
    if len(name) < 2 or len(name) > 25:
        return False, "نام اکانت پابجی باید بین ۲ تا ۲۵ کاراکتر باشد. دوباره وارد کنید:"
    if name.isdigit():
        return False, "نام اکانت نمی‌تواند فقط عدد باشد. نام واقعی اکانت خود را وارد کنید:"
    if not re.fullmatch(r"[\w\u0600-\u06FF\s\.\-\_\|]+", name):
        return False, "نام اکانت حاوی کاراکتر نامعتبر است. فقط حروف، اعداد و علائم ساده (مثل _ - .) وارد کنید:"
    return True, name


def validate_pubg_id(pid: str):
    """بررسی صحت آیدی عددی اکانت پابجی."""
    pid = pid.strip()
    if not pid.isdigit():
        return False, "آیدی عددی پابجی باید فقط شامل رقم (0 تا 9) باشد. دوباره وارد کنید:"
    if len(pid) < 7 or len(pid) > 12:
        return False, "آیدی عددی پابجی معمولاً بین ۷ تا ۱۲ رقم است. آیدی خود را بررسی و دوباره وارد کنید:"
    if len(set(pid)) == 1:
        return False, "این آیدی عددی معتبر به نظر نمی‌رسد. آیدی عددی واقعی اکانت پابجی خود را وارد کنید:"
    return True, pid


def build_two_col_keyboard(items: dict, prefix: str):
    buttons = [
        InlineKeyboardButton(f"{v['name']} | {v['price']:,} ت", callback_data=f"{prefix}{k}")
        for k, v in items.items()
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(rows)


def build_free_rewards_keyboard():
    buttons = [
        InlineKeyboardButton(
            f"{v['name']} ({v['points']} امتیاز)", callback_data=f"freereq_{k}"
        )
        for k, v in FREE_REWARD_ITEMS.items()
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(rows)


def init_db():
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "user_id INTEGER PRIMARY KEY, pubg_name TEXT, pubg_id TEXT, "
        "points INTEGER DEFAULT 0, referrals INTEGER DEFAULT 0, invited_by INTEGER)"
    )
    # مهاجرت ایمن ستون‌های امتیازی اگر جدول قدیمی وجود داشت
    c.execute("PRAGMA table_info(users)")
    existing_cols = {col[1] for col in c.fetchall()}
    if "points" not in existing_cols:
        c.execute("ALTER TABLE users ADD COLUMN points INTEGER DEFAULT 0")
    if "referrals" not in existing_cols:
        c.execute("ALTER TABLE users ADD COLUMN referrals INTEGER DEFAULT 0")
    if "invited_by" not in existing_cols:
        c.execute("ALTER TABLE users ADD COLUMN invited_by INTEGER")

    c.execute(
        "CREATE TABLE IF NOT EXISTS orders ("
        "order_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
        "order_type TEXT, item_name TEXT, price INTEGER, user_card TEXT, status TEXT, "
        "points_used INTEGER DEFAULT 0)"
    )
    c.execute("PRAGMA table_info(orders)")
    order_cols = {col[1] for col in c.fetchall()}
    if "points_used" not in order_cols:
        c.execute("ALTER TABLE orders ADD COLUMN points_used INTEGER DEFAULT 0")

    conn.commit()
    conn.close()


def get_user(user_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "SELECT pubg_name, pubg_id, COALESCE(points, 0), COALESCE(referrals, 0), invited_by "
        "FROM users WHERE user_id = ?",
        (user_id,),
    )
    row = c.fetchone()
    conn.close()
    return row


def save_user(user_id, pubg_name, pubg_id, invited_by=None):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    existing = get_user(user_id)
    if existing:
        final_inviter = existing[4] if existing[4] is not None else invited_by
        c.execute(
            "UPDATE users SET pubg_name = ?, pubg_id = ?, invited_by = ? WHERE user_id = ?",
            (pubg_name, pubg_id, final_inviter, user_id),
        )
        conn.commit()
        conn.close()
        return False
    c.execute(
        "INSERT INTO users (user_id, pubg_name, pubg_id, points, referrals, invited_by) "
        "VALUES (?, ?, ?, 0, 0, ?)",
        (user_id, pubg_name, pubg_id, invited_by),
    )
    conn.commit()
    conn.close()
    return True


def award_referral_point(inviter_id: int, new_user_id: int):
    if not inviter_id or inviter_id == new_user_id:
        return False
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE user_id = ?", (inviter_id,))
    if not c.fetchone():
        conn.close()
        return False
    c.execute(
        "UPDATE users SET points = COALESCE(points, 0) + 1, "
        "referrals = COALESCE(referrals, 0) + 1 WHERE user_id = ?",
        (inviter_id,),
    )
    conn.commit()
    conn.close()
    return True


def spend_points(user_id: int, amount: int) -> bool:
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute("SELECT COALESCE(points, 0) FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row or row[0] < amount:
        conn.close()
        return False
    c.execute(
        "UPDATE users SET points = COALESCE(points, 0) - ? WHERE user_id = ?",
        (amount, user_id),
    )
    conn.commit()
    conn.close()
    return True


def refund_points(user_id: int, amount: int):
    if amount <= 0:
        return
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "UPDATE users SET points = COALESCE(points, 0) + ? WHERE user_id = ?",
        (amount, user_id),
    )
    conn.commit()
    conn.close()


def create_order(user_id, order_type, item_name, price, user_card="", points_used=0):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO orders (user_id, order_type, item_name, price, user_card, status, points_used) "
        "VALUES (?, ?, ?, ?, ?, 'pending', ?)",
        (user_id, order_type, item_name, price, user_card, points_used),
    )
    oid = c.lastrowid
    conn.commit()
    conn.close()
    return oid


def get_order(order_id):
    conn = sqlite3.connect("kases_bot.db")
    c = conn.cursor()
    c.execute(
        "SELECT order_id, user_id, order_type, item_name, price, user_card, status, "
        "COALESCE(points_used, 0) FROM orders WHERE order_id = ?",
        (order_id,),
    )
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


def get_referral_link(user_id: int) -> str:
    return f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"


def main_kb():
    return ReplyKeyboardMarkup(
        [
            ["خرید یوسی", "خرید چیکن"],
            ["فروش چیکن به ما", "یوسی و چیکن رایگان"],
            ["بنر تبلیغاتی", "موجودی امتیاز"],
            ["مینی‌اپ هوشمند"],
            ["پروفایل من / ویرایش", "پشتیبانی"],
        ],
        resize_keyboard=True,
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args or []
    for arg in args:
        if arg.startswith("ref_"):
            raw_id = arg.replace("ref_", "", 1)
            if raw_id.isdigit():
                inviter_id = int(raw_id)
                if inviter_id != update.effective_user.id:
                    context.user_data["pending_inviter"] = inviter_id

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
    ok, result = validate_pubg_name(update.message.text)
    if not ok:
        await update.message.reply_text(result)
        return REG_NAME
    context.user_data["pubg_name"] = result
    await update.message.reply_text("عالیه! حالا آیدی عددی پابجی خود را وارد کنید:")
    return REG_PUBG_ID


async def reg_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok, result = validate_pubg_id(update.message.text)
    if not ok:
        await update.message.reply_text(result)
        return REG_PUBG_ID

    uid = update.effective_user.id
    name = context.user_data["pubg_name"]
    inviter_id = context.user_data.pop("pending_inviter", None)
    is_new_user = save_user(uid, name, result, invited_by=inviter_id)

    if is_new_user and inviter_id:
        if award_referral_point(inviter_id, uid):
            try:
                await context.bot.send_message(
                    chat_id=inviter_id,
                    text=(
                        f"تبریک! کاربر {name} با لینک دعوت اختصاصی شما وارد ربات شد و ثبت‌نام کرد.\n"
                        f"۱ امتیاز به موجودی شما اضافه شد."
                    ),
                )
            except Exception:
                pass

    await update.message.reply_text(
        f"ثبت‌نام با موفقیت انجام شد.\nنام اکانت: {name}\nآیدی عددی: {result}",
        reply_markup=main_kb(),
    )
    return ConversationHandler.END


async def edit_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "نام جدید اکانت پابجی را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME


async def referral_banner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not get_user(uid):
        return await start(update, context)
    ref_link = get_referral_link(uid)
    banner_text = (
        "🔥 فروشگاه هوشمند پابجی موبایل | کاسس (Cases) 🔥\n\n"
        "💎 خرید و فروش چیکن با بهترین نرخ\n"
        "⚡ خرید یوسی مطمئن و سریع\n"
        "🎁 دریافت یوسی و چیکن رایگان با جمع‌آوری امتیاز!\n"
        "• 60 UC رایگان = ۲۶ امتیاز\n"
        "• هر 1K چیکن رایگان = ۲ امتیاز\n"
        "• به ازای هر دعوت موفق = ۱ امتیاز\n\n"
        f"🔗 لینک دعوت اختصاصی شما:\n{ref_link}"
    )
    await update.message.reply_text(banner_text, reply_markup=main_kb())


async def points_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = get_user(uid)
    if not user:
        return await start(update, context)
    points = user[2]
    referrals = user[3]
    ref_link = get_referral_link(uid)
    await update.message.reply_text(
        f"⭐ موجودی امتیاز شما: {points} امتیاز\n"
        f"👥 تعداد دعوت‌های موفق: {referrals} نفر\n"
        f"🎯 60 UC رایگان: ۲۶ امتیاز | هر 1K چیکن: ۲ امتیاز\n\n"
        f"🔗 لینک دعوت شما:\n{ref_link}",
        reply_markup=main_kb(),
    )


async def free_rewards_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = get_user(uid)
    if not user:
        return await start(update, context)
    await update.message.reply_text(
        f"🎁 بخش یوسی و چیکن رایگان\n"
        f"⭐ امتیاز فعلی شما: {user[2]} امتیاز\n"
        f"• 60 UC = ۲۶ امتیاز\n"
        f"• هر 1K چیکن = ۲ امتیاز\n\n"
        f"پک مورد نظر خود را انتخاب کنید تا سفارش برای ادمین ثبت شود:",
        reply_markup=build_free_rewards_keyboard(),
    )


async def free_reward_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    key = q.data.replace("freereq_", "")
    item = FREE_REWARD_ITEMS.get(key)
    if not item:
        return

    uid = update.effective_user.id
    user = get_user(uid)
    if not user:
        await q.message.reply_text("ابتدا با /start ثبت‌نام کنید.")
        return

    needed = item["points"]
    if user[2] < needed:
        await q.message.reply_text(
            f"امتیاز شما کافی نیست!\n"
            f"امتیاز مورد نیاز برای {item['name']}: {needed} امتیاز\n"
            f"امتیاز فعلی شما: {user[2]} امتیاز"
        )
        return

    if not spend_points(uid, needed):
        await q.message.reply_text("خطا در کسر امتیاز. دوباره تلاش کنید.")
        return

    oid = create_order(
        uid,
        "جایزه رایگان امتیازی",
        item["name"],
        0,
        user_card="",
        points_used=needed,
    )
    kb = [
        [
            InlineKeyboardButton("ثبت کردن", callback_data=f"approve_free_{oid}"),
            InlineKeyboardButton("رد کردن", callback_data=f"reject_free_{oid}"),
        ]
    ]
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"🎁 درخواست جایزه رایگان #{oid}\n"
            f"آیتم: {item['name']}\n"
            f"امتیاز کسرشده: {needed} امتیاز\n"
            f"کاربر: {user[0]} | آیدی پابجی: {user[1]}\n"
            f"آیدی تلگرام: {uid}\n"
            f"لطفاً آیتم را در بازی ارسال و ثبت کنید:"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await q.message.reply_text(
        f"✅ درخواست {item['name']} ({needed} امتیاز) ثبت شد و برای ادمین ارسال گردید.\n"
        f"کد پیگیری: #{oid}"
    )


async def open_mini_app(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🚀 ورود به مینی‌اپ هوشمند کاسس",
                    web_app=WebAppInfo(url=MINI_APP_URL),
                )
            ]
        ]
    )
    await update.message.reply_text(
        "✨ مینی‌اپ هوشمند کاسس (Cases)\n"
        "برای باز کردن محیط گرافیکی هوشمند، روی دکمه زیر بزنید:",
        reply_markup=kb,
    )


async def uc_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    await update.message.reply_text(
        "لیست پک‌های یوسی (قیمت‌ها با احتساب سود پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(UC_ITEMS, "buy_"),
    )


async def chicken_buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not get_user(update.effective_user.id):
        return await start(update, context)
    await update.message.reply_text(
        "لیست خرید چیکن (مبنای هر 1K برابر 13,000 تومان + سود پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(CHICKEN_BUY_ITEMS, "buy_"),
    )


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
    await update.message.reply_text(
        "لیست فروش چیکن به ما (مبنای هر 1K برابر 12,000 تومان + افزایش پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(CHICKEN_SELL_ITEMS, "sell_"),
    )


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
    _, uid, _, item_name, price, user_card, status, points_used = order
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
        elif ocat == "free":
            msg = (
                f"جایزه رایگان شما ثبت و ارسال شد.\n"
                f"آیتم: {item_name}\n"
                f"امتیاز مصرف‌شده: {points_used}\n"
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
        if q.message.photo or q.message.video:
            await q.edit_message_caption(caption=(q.message.caption or "") + f"\nتایید شد ({dt})")
        else:
            await q.edit_message_text(text=(q.message.text or "") + f"\n\n✅ تایید شد ({dt})")
    else:
        set_status(oid, "rejected")
        if ocat == "free" and points_used > 0:
            refund_points(uid, points_used)
            await context.bot.send_message(
                chat_id=uid,
                text=f"سفارش #{oid} رد شد و {points_used} امتیاز به حساب شما بازگشت داده شد.",
            )
        else:
            await context.bot.send_message(chat_id=uid, text=f"سفارش #{oid} رد شد.")
        if q.message.photo or q.message.video:
            await q.edit_message_caption(caption=(q.message.caption or "") + "\nرد شد")
        else:
            await q.edit_message_text(text=(q.message.text or "") + "\n\n❌ رد شد")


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
    app.add_handler(MessageHandler(filters.Regex("^یوسی و چیکن رایگان$"), free_rewards_menu))
    app.add_handler(MessageHandler(filters.Regex("^بنر تبلیغاتی$"), referral_banner))
    app.add_handler(MessageHandler(filters.Regex("^موجودی امتیاز$"), points_balance))
    app.add_handler(MessageHandler(filters.Regex("^مینی‌اپ هوشمند$"), open_mini_app))
    app.add_handler(CallbackQueryHandler(free_reward_request, pattern="^freereq_"))
    app.add_handler(CallbackQueryHandler(admin_decision, pattern="^(approve|reject)_"))

    print("ربات کاسس روشن شد...", flush=True)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
