import hashlib
import json
import logging
import os
import re
import sqlite3
import tempfile
import jdatetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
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

BOT_TOKEN = os.getenv("BOT_TOKEN", "8674486570:AAFk14aI21wqOFJrbiiGKdOYLCc22OgKvI8")
BOT_USERNAME = os.getenv("BOT_USERNAME", "CASES_US_BOT")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8218445560"))

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = os.getenv("DB_PATH", "kases_bot.db")

USE_POSTGRES = False
if DATABASE_URL:
    try:
        import psycopg2  # type: ignore
        USE_POSTGRES = True
    except ImportError:
        logging.warning("DATABASE_URL set but psycopg2 not installed; falling back to SQLite.")

ADMIN_CARD = "6277601368307607"
ADMIN_CARD_NAME = "امینی"
ADMIN_PUBG_ID = "52192704109"

UC_ITEMS = {
    "uc_10": {"name": "10 UC", "price": 60000},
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

CHICKEN_BUY_ITEMS = {
    "cb_1k": {"name": "1K Chicken", "price": 13000 + 2000},
    "cb_15k": {"name": "15K Chicken", "price": 195000 + 15000},
    "cb_35k": {"name": "35K Chicken", "price": 455000 + 30000},
    "cb_60k": {"name": "60K Chicken", "price": 780000 + 45000},
    "cb_100k": {"name": "100K Chicken", "price": 1300000 + 70000},
    "cb_150k": {"name": "150K Chicken", "price": 1950000 + 100000},
    "cb_200k": {"name": "200K Chicken", "price": 2600000 + 130000},
}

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

FREE_REWARD_ITEMS = {
    "free_uc_10": {"name": "10 UC رایگان", "points": 6},
    "free_uc_60": {"name": "60 UC رایگان", "points": 26},
    "free_chk_1k": {"name": "1K Chicken رایگان", "points": 2},
    "free_chk_5k": {"name": "5K Chicken رایگان", "points": 10},
    "free_chk_10k": {"name": "10K Chicken رایگان", "points": 20},
    "free_chk_15k": {"name": "15K Chicken رایگان", "points": 30},
}

WITHDRAW_TIERS = {
    "wd_10k": {"name": "برداشت 10,000 تومان", "amount": 10000, "points": 3},
    "wd_30k": {"name": "برداشت 30,000 تومان", "amount": 30000, "points": 9},
    "wd_50k": {"name": "برداشت 50,000 تومان", "amount": 50000, "points": 15},
    "wd_100k": {"name": "برداشت 100,000 تومان", "amount": 100000, "points": 30},
    "wd_200k": {"name": "برداشت 200,000 تومان", "amount": 200000, "points": 60},
}

(
    AUTH_CHOICE,
    REG_PHONE,
    REG_NAME,
    REG_PUBG_ID,
    REG_PASSWORD,
    LOGIN_PHONE,
    LOGIN_PASSWORD,
    WAITING_RECEIPT,
    SELL_CARD,
    SELL_VIDEO,
    SUPPORT_MSG,
    WITHDRAW_CARD,
) = range(12)

logging.basicConfig(level=logging.INFO)


class DBConnection:
    def __init__(self):
        self.is_pg = USE_POSTGRES
        if self.is_pg:
            import psycopg2  # type: ignore
            self.conn = psycopg2.connect(DATABASE_URL)
        else:
            parent = os.path.dirname(DB_PATH)
            if parent:
                os.makedirs(parent, exist_ok=True)
            self.conn = sqlite3.connect(DB_PATH)

    def cursor(self):
        return DBCursor(self.conn.cursor(), self.is_pg)

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()


class DBCursor:
    def __init__(self, cur, is_pg: bool):
        self.cur = cur
        self.is_pg = is_pg

    def _adapt(self, sql: str) -> str:
        if not self.is_pg:
            return sql
        sql = sql.replace("?", "%s")
        sql = sql.replace("INSERT OR IGNORE INTO", "INSERT INTO")
        sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        if "INSERT INTO admins" in sql and "ON CONFLICT" not in sql:
            sql += " ON CONFLICT (user_id) DO NOTHING"
        if "INSERT INTO settings" in sql and "ON CONFLICT" not in sql:
            sql += " ON CONFLICT (key) DO NOTHING"
        if "INSERT INTO users" in sql and "ON CONFLICT" not in sql:
            sql += " ON CONFLICT (user_id) DO NOTHING"
        if "INSERT INTO started_users" in sql and "ON CONFLICT" not in sql:
            sql += " ON CONFLICT (user_id) DO NOTHING"
        return sql

    def execute(self, sql: str, params=()):
        adapted = self._adapt(sql)
        if self.is_pg and adapted.strip().upper().startswith("INSERT INTO orders") and "RETURNING" not in adapted.upper():
            adapted += " RETURNING order_id"
        self.cur.execute(adapted, params)
        return self

    def fetchone(self):
        return self.cur.fetchone()

    def fetchall(self):
        return self.cur.fetchall()

    @property
    def lastrowid(self):
        if self.is_pg:
            row = self.cur.fetchone()
            return row[0] if row else None
        return self.cur.lastrowid


def normalize_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if digits.startswith("98") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif len(digits) == 10 and digits.startswith("9"):
        digits = "0" + digits
    return digits


def hash_password(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()


def validate_pubg_name(name: str):
    name = " ".join(name.strip().split())
    if len(name) < 2 or len(name) > 25:
        return False, "نام اکانت پابجی باید بین ۲ تا ۲۵ کاراکتر باشد. دوباره وارد کنید:"
    if name.isdigit():
        return False, "نام اکانت نمی‌تواند فقط عدد باشد. نام واقعی اکانت خود را وارد کنید:"
    if not re.fullmatch(r"[\w\u0600-\u06FF\s\.\-\_\|]+", name):
        return False, "نام اکانت حاوی کاراکتر نامعتبر است. فقط حروف، اعداد و علائم ساده (مثل _ - .) وارد کنید:"
    return True, name


def validate_pubg_id(pid: str):
    pid = pid.strip()
    if not pid.isdigit():
        return False, "آیدی عددی پابجی باید فقط شامل رقم (0 تا 9) باشد. دوباره وارد کنید:"
    if len(pid) < 7 or len(pid) > 12:
        return False, "آیدی عددی پابجی معمولاً بین ۷ تا ۱۲ رقم است. آیدی خود را بررسی و دوباره وارد کنید:"
    if len(set(pid)) == 1:
        return False, "این آیدی عددی معتبر به نظر نمی‌رسد. آیدی عددی واقعی اکانت پابجی خود را وارد کنید:"
    return True, pid


def validate_card_number(card: str):
    digits = re.sub(r"[\s\-]", "", card.strip())
    if not digits.isdigit() or len(digits) != 16:
        return False, "شماره کارت باید دقیقاً ۱۶ رقم باشد. دوباره وارد کنید:"
    return True, digits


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
            f"{v['name']} ({get_reward_points(k, v['points'])} امتیاز)", callback_data=f"freereq_{k}"
        )
        for k, v in FREE_REWARD_ITEMS.items()
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(rows)


def build_withdraw_keyboard():
    buttons = [
        InlineKeyboardButton(
            f"{v['amount']:,} ت ({v['points']} امتیاز)", callback_data=f"wdreq_{k}"
        )
        for k, v in WITHDRAW_TIERS.items()
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(rows)


def init_db():
    conn = DBConnection()
    c = conn.cursor()
    pk = "SERIAL PRIMARY KEY" if conn.is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"

    c.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "user_id BIGINT PRIMARY KEY, pubg_name TEXT, pubg_id TEXT, "
        "phone TEXT, password_hash TEXT, is_verified INTEGER DEFAULT 0, "
        "points INTEGER DEFAULT 0, referrals INTEGER DEFAULT 0, invited_by BIGINT)"
    )

    if conn.is_pg:
        for col_ddl in [
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone TEXT",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS points INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS referrals INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS invited_by BIGINT",
        ]:
            c.execute(col_ddl)
    else:
        c.execute("PRAGMA table_info(users)")
        cols = {r[1] for r in c.fetchall()}
        for col, ddl in [
            ("phone", "ALTER TABLE users ADD COLUMN phone TEXT"),
            ("password_hash", "ALTER TABLE users ADD COLUMN password_hash TEXT"),
            ("is_verified", "ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0"),
            ("points", "ALTER TABLE users ADD COLUMN points INTEGER DEFAULT 0"),
            ("referrals", "ALTER TABLE users ADD COLUMN referrals INTEGER DEFAULT 0"),
            ("invited_by", "ALTER TABLE users ADD COLUMN invited_by BIGINT"),
        ]:
            if col not in cols:
                c.execute(ddl)

    c.execute(
        "CREATE TABLE IF NOT EXISTS started_users ("
        "user_id BIGINT PRIMARY KEY, start_count INTEGER DEFAULT 1, last_start TEXT)"
    )

    c.execute(
        f"CREATE TABLE IF NOT EXISTS orders ("
        f"order_id {pk}, user_id BIGINT, "
        f"order_type TEXT, item_name TEXT, price BIGINT, user_card TEXT, status TEXT, "
        f"points_used INTEGER DEFAULT 0)"
    )
    c.execute("CREATE TABLE IF NOT EXISTS admins (user_id BIGINT PRIMARY KEY)")
    c.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (ADMIN_ID,))

    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    defaults = {
        "admin_card": ADMIN_CARD,
        "admin_card_name": ADMIN_CARD_NAME,
        "admin_pubg_id": ADMIN_PUBG_ID,
        "ref_points": "1",
        "free_uc_60_pts": "26",
        "free_chk_1k_pts": "2",
        "maintenance": "0",
        "force_join_enabled": "0",
        "force_join_channel": "",
        "welcome_msg": "",
        "banner_msg": "",
        "support_msg": "",
        "total_merged_accounts": "0",
        "total_starts": "0",
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    c.execute(
        f"CREATE TABLE IF NOT EXISTS inline_buttons ("
        f"id {pk}, title TEXT, url_or_text TEXT, kind TEXT DEFAULT 'url')"
    )
    conn.commit()
    conn.close()


def is_admin(user_id: int) -> bool:
    if user_id == ADMIN_ID:
        return True
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
    ok = c.fetchone() is not None
    conn.close()
    return ok


def get_setting(key: str, fallback: str = "") -> str:
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else fallback


def set_setting(key: str, value: str):
    conn = DBConnection()
    c = conn.cursor()
    if conn.is_pg:
        c.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            (key, value),
        )
    else:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()


def record_start_event(user_id: int):
    now_str = jalali_now()
    conn = DBConnection()
    c = conn.cursor()

    c.execute("SELECT value FROM settings WHERE key = 'total_starts'")
    row = c.fetchone()
    cur_starts = int(row[0]) if row and str(row[0]).isdigit() else 0
    nxt_starts = str(cur_starts + 1)
    if conn.is_pg:
        c.execute(
            "INSERT INTO settings (key, value) VALUES ('total_starts', ?) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            (nxt_starts,),
        )
    else:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('total_starts', ?)", (nxt_starts,))

    c.execute("SELECT start_count FROM started_users WHERE user_id = ?", (user_id,))
    u_row = c.fetchone()
    if u_row:
        c.execute(
            "UPDATE started_users SET start_count = COALESCE(start_count, 0) + 1, last_start = ? WHERE user_id = ?",
            (now_str, user_id),
        )
    else:
        c.execute(
            "INSERT INTO started_users (user_id, start_count, last_start) VALUES (?, 1, ?)",
            (user_id, now_str),
        )

    conn.commit()
    conn.close()


def get_start_stats():
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*), COALESCE(SUM(start_count), 0) FROM started_users")
    unique_starts, sum_starts = c.fetchone()
    c.execute("SELECT value FROM settings WHERE key = 'total_starts'")
    row = c.fetchone()
    total_starts = int(row[0]) if row and str(row[0]).isdigit() else int(sum_starts or 0)
    conn.close()
    return max(total_starts, int(sum_starts or 0)), int(unique_starts or 0)


def increment_merged_counter():
    cur = int(get_setting("total_merged_accounts", "0") or "0")
    set_setting("total_merged_accounts", str(cur + 1))


def get_reward_points(key: str, default_pts: int) -> int:
    if key == "free_uc_60":
        return int(get_setting("free_uc_60_pts", str(default_pts)) or default_pts)
    if key == "free_chk_1k":
        return int(get_setting("free_chk_1k_pts", str(default_pts)) or default_pts)
    return default_pts


def get_user(user_id):
    conn = DBConnection()
    c = conn.cursor()
    c.execute(
        "SELECT pubg_name, pubg_id, COALESCE(points, 0), COALESCE(referrals, 0), invited_by, "
        "COALESCE(phone, ''), COALESCE(password_hash, ''), COALESCE(is_verified, 0) "
        "FROM users WHERE user_id = ?",
        (user_id,),
    )
    row = c.fetchone()
    conn.close()
    return row


def is_user_verified(user_id: int) -> bool:
    u = get_user(user_id)
    if not u:
        return False
    return bool(u[7] == 1 and u[0] and u[1] and u[5] and u[6])


def get_user_by_phone(phone: str):
    norm = normalize_phone(phone)
    conn = DBConnection()
    c = conn.cursor()
    c.execute(
        "SELECT user_id, pubg_name, pubg_id, COALESCE(points, 0), COALESCE(referrals, 0), "
        "COALESCE(password_hash, ''), COALESCE(is_verified, 0) "
        "FROM users WHERE phone = ?",
        (norm,),
    )
    row = c.fetchone()
    conn.close()
    return row


def _safe_transfer_user_record(c, old_uid: int, new_uid: int, pubg_name: str, pubg_id: str, phone: str, pw_hash: str, pts: int, refs: int, inviter):
    if old_uid == new_uid:
        c.execute(
            "UPDATE users SET pubg_name=?, pubg_id=?, phone=?, password_hash=?, is_verified=1, "
            "points=?, referrals=?, invited_by=? WHERE user_id=?",
            (pubg_name, pubg_id, phone, pw_hash, pts, refs, inviter, new_uid),
        )
        return
    c.execute("UPDATE orders SET user_id = ? WHERE user_id = ?", (new_uid, old_uid))
    c.execute("UPDATE users SET invited_by = ? WHERE invited_by = ?", (new_uid, old_uid))
    c.execute("SELECT user_id FROM users WHERE user_id = ?", (new_uid,))
    exists = c.fetchone() is not None
    if exists:
        c.execute(
            "UPDATE users SET pubg_name=?, pubg_id=?, phone=?, password_hash=?, is_verified=1, "
            "points=?, referrals=?, invited_by=? WHERE user_id=?",
            (pubg_name, pubg_id, phone, pw_hash, pts, refs, inviter, new_uid),
        )
        c.execute("DELETE FROM users WHERE user_id = ?", (old_uid,))
    else:
        c.execute(
            "INSERT INTO users (user_id, pubg_name, pubg_id, phone, password_hash, is_verified, points, referrals, invited_by) "
            "VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)",
            (new_uid, pubg_name, pubg_id, phone, pw_hash, pts, refs, inviter),
        )
        c.execute("DELETE FROM users WHERE user_id = ?", (old_uid,))


def complete_user_registration(
    tg_user_id: int,
    phone: str,
    pubg_name: str,
    pubg_id: str,
    password: str,
    inviter_id: int | None = None,
):
    norm_phone = normalize_phone(phone)
    pw_hash = hash_password(password)
    ref_pts = int(get_setting("ref_points", "1") or "1")

    conn = DBConnection()
    c = conn.cursor()

    c.execute("SELECT user_id, COALESCE(points, 0), COALESCE(referrals, 0), invited_by FROM users WHERE phone = ?", (norm_phone,))
    phone_owner = c.fetchone()

    c.execute("SELECT user_id, COALESCE(points, 0), COALESCE(referrals, 0), invited_by, COALESCE(is_verified, 0) FROM users WHERE user_id = ?", (tg_user_id,))
    current_row = c.fetchone()

    referral_awarded = False

    if phone_owner and phone_owner[0] != tg_user_id:
        old_uid, old_pts, old_refs, old_inviter = phone_owner
        cur_pts = current_row[1] if current_row else 0
        cur_refs = current_row[2] if current_row else 0
        merged_pts = old_pts + cur_pts
        merged_refs = old_refs + cur_refs
        final_inviter = old_inviter or inviter_id
        _safe_transfer_user_record(c, old_uid, tg_user_id, pubg_name, pubg_id, norm_phone, pw_hash, merged_pts, merged_refs, final_inviter)
        increment_merged_counter()
    else:
        existing_inviter = current_row[3] if current_row else None
        was_verified = current_row[4] if current_row else 0
        final_inviter = existing_inviter or inviter_id

        if current_row:
            c.execute(
                "UPDATE users SET pubg_name=?, pubg_id=?, phone=?, password_hash=?, is_verified=1, invited_by=? "
                "WHERE user_id=?",
                (pubg_name, pubg_id, norm_phone, pw_hash, final_inviter, tg_user_id),
            )
        else:
            c.execute(
                "INSERT INTO users (user_id, pubg_name, pubg_id, phone, password_hash, is_verified, points, referrals, invited_by) "
                "VALUES (?, ?, ?, ?, ?, 1, 0, 0, ?)",
                (tg_user_id, pubg_name, pubg_id, norm_phone, pw_hash, final_inviter),
            )

        if not was_verified and final_inviter and final_inviter != tg_user_id:
            c.execute("SELECT user_id FROM users WHERE user_id = ?", (final_inviter,))
            if not c.fetchone():
                c.execute(
                    "INSERT INTO users (user_id, pubg_name, pubg_id, phone, password_hash, is_verified, points, referrals, invited_by) "
                    "VALUES (?, 'دعوت‌کننده', '', '', '', 0, 0, 0, NULL)",
                    (final_inviter,),
                )
            c.execute(
                "UPDATE users SET points = COALESCE(points, 0) + ?, "
                "referrals = COALESCE(referrals, 0) + 1 WHERE user_id = ?",
                (ref_pts, final_inviter),
            )
            referral_awarded = True

    conn.commit()
    conn.close()
    return referral_awarded


def login_with_phone_and_password(new_tg_uid: int, phone: str, password: str):
    norm_phone = normalize_phone(phone)
    pw_hash = hash_password(password)

    conn = DBConnection()
    c = conn.cursor()
    c.execute(
        "SELECT user_id, pubg_name, pubg_id, COALESCE(points, 0), COALESCE(referrals, 0), "
        "invited_by, COALESCE(password_hash, ''), COALESCE(is_verified, 0) "
        "FROM users WHERE phone = ?",
        (norm_phone,),
    )
    row = c.fetchone()
    if not row:
        conn.close()
        return False, "شماره موبایل در سیستم یافت نشد."

    old_uid, pubg_name, pubg_id, pts, refs, inviter, stored_hash, verified = row
    if not verified or not stored_hash:
        conn.close()
        return False, "این شماره هنوز ثبت‌نام کامل ندارد. لطفاً گزینه ثبت‌نام را بزنید."
    if stored_hash != pw_hash:
        conn.close()
        return False, "رمز عبور اشتباه است! دوباره تلاش کنید:"

    total_pts = pts
    total_refs = refs
    if old_uid != new_tg_uid:
        c.execute("SELECT COALESCE(points, 0), COALESCE(referrals, 0) FROM users WHERE user_id = ?", (new_tg_uid,))
        cur = c.fetchone()
        if cur:
            total_pts += cur[0]
            total_refs += cur[1]
        _safe_transfer_user_record(c, old_uid, new_tg_uid, pubg_name, pubg_id, norm_phone, stored_hash, total_pts, total_refs, inviter)
        increment_merged_counter()
        conn.commit()

    conn.close()
    return True, {
        "pubg_name": pubg_name,
        "pubg_id": pubg_id,
        "points": total_pts,
        "referrals": total_refs,
        "phone": norm_phone,
    }


def spend_points(user_id: int, amount: int) -> bool:
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT COALESCE(points, 0) FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row or row[0] < amount:
        conn.close()
        return False
    c.execute("UPDATE users SET points = COALESCE(points, 0) - ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()
    return True


def refund_points(user_id: int, amount: int):
    if amount <= 0:
        return
    conn = DBConnection()
    c = conn.cursor()
    c.execute("UPDATE users SET points = COALESCE(points, 0) + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()


def create_order(user_id, order_type, item_name, price, user_card="", points_used=0):
    conn = DBConnection()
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
    conn = DBConnection()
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
    conn = DBConnection()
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
            ["پروفایل من / ویرایش", "پشتیبانی"],
            ["درآمدزایی", "ورود به حساب دیگر"],
        ],
        resize_keyboard=True,
    )


def auth_choice_kb():
    return ReplyKeyboardMarkup(
        [
            ["ثبت‌نام و احراز هویت جدید"],
            ["ورود به حساب قبلی (شماره و رمز)"],
        ],
        resize_keyboard=True,
    )


def contact_share_kb():
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("📱 اشتراک‌گذاری شماره موبایل من", request_contact=True)],
            ["ورود به حساب قبلی (شماره و رمز)"],
        ],
        resize_keyboard=True,
    )


def admin_panel_kb(page: int = 1):
    if page == 1:
        rows = [
            [InlineKeyboardButton("1. آمار کاربران", callback_data="adm_1"), InlineKeyboardButton("2. آمار سفارش‌ها", callback_data="adm_2")],
            [InlineKeyboardButton("3. آمار مالی/امتیاز", callback_data="adm_3"), InlineKeyboardButton("4. افزودن ادمین", callback_data="adm_4")],
            [InlineKeyboardButton("5. حذف ادمین", callback_data="adm_5"), InlineKeyboardButton("6. لیست ادمین‌ها", callback_data="adm_6")],
            [InlineKeyboardButton("7. افزودن عضو", callback_data="adm_7"), InlineKeyboardButton("8. افزایش امتیاز", callback_data="adm_8")],
            [InlineKeyboardButton("9. کسر امتیاز", callback_data="adm_9"), InlineKeyboardButton("10. امتیاز مستقیم", callback_data="adm_10")],
            [InlineKeyboardButton("11. پیام به کاربر", callback_data="adm_11"), InlineKeyboardButton("12. پیام همگانی", callback_data="adm_12")],
            [InlineKeyboardButton("13. کپی همگانی", callback_data="adm_13"), InlineKeyboardButton("14. افزودن کلید شیشه‌ای", callback_data="adm_14")],
            [InlineKeyboardButton("15. حذف کلید شیشه‌ای", callback_data="adm_15"), InlineKeyboardButton("صفحه ۲ ▶", callback_data="adm_page_2")],
        ]
    else:
        rows = [
            [InlineKeyboardButton("16. ویرایش کلید شیشه‌ای", callback_data="adm_16"), InlineKeyboardButton("17. لیست کلیدها", callback_data="adm_17")],
            [InlineKeyboardButton("18. متن خوش‌آمد", callback_data="adm_18"), InlineKeyboardButton("19. متن بنر", callback_data="adm_19")],
            [InlineKeyboardButton("20. متن پشتیبانی", callback_data="adm_20"), InlineKeyboardButton("21. کارت ادمین", callback_data="adm_21")],
            [InlineKeyboardButton("22. نام کارت", callback_data="adm_22"), InlineKeyboardButton("23. آیدی پابجی", callback_data="adm_23")],
            [InlineKeyboardButton("24. امتیاز 60 UC", callback_data="adm_24"), InlineKeyboardButton("25. امتیاز 1K چیکن", callback_data="adm_25")],
            [InlineKeyboardButton("26. امتیاز دعوت", callback_data="adm_26"), InlineKeyboardButton("27. جوین اجباری", callback_data="adm_27")],
            [InlineKeyboardButton("28. تعمیرات ربات", callback_data="adm_28"), InlineKeyboardButton("29. جستجوی کاربر", callback_data="adm_29")],
            [InlineKeyboardButton("30. سفارش‌ها/بک‌آپ", callback_data="adm_30"), InlineKeyboardButton("◀ صفحه ۱", callback_data="adm_page_1")],
        ]
    return InlineKeyboardMarkup(rows)


async def backup_db_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT user_id, pubg_name, pubg_id, phone, is_verified, points, referrals, invited_by FROM users")
    users = c.fetchall()
    c.execute("SELECT user_id, start_count, last_start FROM started_users")
    started_users = c.fetchall()
    c.execute("SELECT order_id, user_id, order_type, item_name, price, user_card, status, points_used FROM orders")
    orders = c.fetchall()
    c.execute("SELECT key, value FROM settings")
    settings = c.fetchall()
    conn.close()

    payload = {
        "users": users,
        "started_users": started_users,
        "orders": orders,
        "settings": settings,
    }
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(payload, tmp, ensure_ascii=False, indent=2)
    tmp.close()
    try:
        with open(tmp.name, "rb") as f:
            await update.message.reply_document(document=f, filename="kases_backup.json", caption="بک‌آپ کامل دیتابیس کاسس")
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)


async def starts_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    total_starts, unique_starts = get_start_stats()
    await update.message.reply_text(
        f"📊 آمار استارت‌های ربات:\n"
        f"• کل دفعات استارت: {total_starts}\n"
        f"• کاربران یکتای استارت‌زده: {unique_starts}"
    )


async def check_maintenance_and_join(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    uid = update.effective_user.id
    if is_admin(uid):
        return True
    if get_setting("maintenance", "0") == "1":
        if update.message:
            await update.message.reply_text("ربات موقتاً در حال بروزرسانی است.")
        return False
    if get_setting("force_join_enabled", "0") == "1":
        ch = get_setting("force_join_channel", "").strip()
        if ch:
            ch_norm = ch if ch.startswith("@") else f"@{ch}"
            try:
                member = await context.bot.get_chat_member(ch_norm, uid)
                if member.status in ("left", "kicked"):
                    if update.message:
                        await update.message.reply_text(f"ابتدا در کانال {ch_norm} عضو شوید.")
                    return False
            except Exception:
                pass
    return True


async def require_verified(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    uid = update.effective_user.id
    if is_user_verified(uid):
        return True
    if update.message:
        await update.message.reply_text(
            "🔒 برای استفاده از ربات، ابتدا باید احراز هویت و ثبت‌نام کنید (یا با شماره و رمز عبور وارد شوید):",
            reply_markup=auth_choice_kb(),
        )
    elif update.callback_query:
        await update.callback_query.answer("ابتدا با /start ثبت‌نام یا ورود کنید.", show_alert=True)
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return ConversationHandler.END

    uid = update.effective_user.id
    record_start_event(uid)

    for arg in (context.args or []):
        if arg.startswith("ref_"):
            raw_id = arg.replace("ref_", "", 1)
            if raw_id.isdigit() and int(raw_id) != uid:
                context.user_data["pending_inviter"] = int(raw_id)
                break

    if is_user_verified(uid):
        user = get_user(uid)
        custom_welcome = get_setting("welcome_msg", "").strip()
        base_text = custom_welcome or (
            f"سلام {user[0]} عزیز! خوش آمدید.\n"
            f"🎮 نام اکانت: {user[0]}\n"
            f"🆔 آیدی پابجی: {user[1]}\n"
            f"📱 شماره تاییدشده: {user[5]}\n"
            f"⭐ امتیاز فعلی: {user[2]} امتیاز"
        )
        conn = DBConnection()
        c = conn.cursor()
        c.execute("SELECT id, title, url_or_text, kind FROM inline_buttons ORDER BY id ASC")
        btns = c.fetchall()
        conn.close()

        await update.message.reply_text(base_text, reply_markup=main_kb())
        if btns:
            rows = []
            for bid, title, target, kind in btns:
                if kind == "url":
                    rows.append([InlineKeyboardButton(title, url=target)])
                else:
                    rows.append([InlineKeyboardButton(title, callback_data=f"cbtn_{bid}")])
            await update.message.reply_text("کلیدهای شیشه‌ای:", reply_markup=InlineKeyboardMarkup(rows))
        return ConversationHandler.END

    await update.message.reply_text(
        "👋 به ربات کاسس خوش آمدید!\n\n"
        "برای استفاده از امکانات ربات، ابتدا باید احراز هویت کنید (اشتراک‌گذاری شماره موبایل + نام و آیدی پابجی + رمز عبور).\n"
        "اگر قبلاً ثبت‌نام کرده‌اید، با شماره و رمز عبور وارد شوید تا امتیازها و اطلاعات قبلی شما نمایش داده شود:",
        reply_markup=auth_choice_kb(),
    )
    return AUTH_CHOICE


async def auth_choice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (update.message.text or "").strip()
    if "ورود" in txt:
        await update.message.reply_text(
            "📱 شماره موبایل ثبت‌شده خود را وارد کنید (مثلاً 09123456789):",
            reply_markup=ReplyKeyboardRemove(),
        )
        return LOGIN_PHONE

    await update.message.reply_text(
        "مرحله ۱ از ۴ — احراز هویت شماره موبایل:\n"
        "لطفاً روی دکمه زیر بزنید تا شماره موبایل خودتان به صورت خودکار تایید شود:",
        reply_markup=contact_share_kb(),
    )
    return REG_PHONE


async def reg_phone_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (update.message.text or "").strip()
    if "ورود" in txt:
        await update.message.reply_text(
            "📱 شماره موبایل ثبت‌شده خود را وارد کنید (مثلاً 09123456789):",
            reply_markup=ReplyKeyboardRemove(),
        )
        return LOGIN_PHONE

    contact = update.message.contact
    if not contact:
        await update.message.reply_text(
            "⚠️ تایید شماره فقط از طریق دکمه «📱 اشتراک‌گذاری شماره موبایل من» انجام می‌شود:",
            reply_markup=contact_share_kb(),
        )
        return REG_PHONE

    if contact.user_id != update.effective_user.id:
        await update.message.reply_text(
            "❌ این شماره متعلق به اکانت تلگرام خود شما نیست! لطفاً فقط شماره خودتان را به اشتراک بگذارید:",
            reply_markup=contact_share_kb(),
        )
        return REG_PHONE

    norm_phone = normalize_phone(contact.phone_number)
    if len(norm_phone) < 10:
        await update.message.reply_text("شماره موبایل معتبر نیست. دوباره امتحان کنید:", reply_markup=contact_share_kb())
        return REG_PHONE

    context.user_data["reg_phone"] = norm_phone
    existing = get_user_by_phone(norm_phone)
    note = ""
    if existing and existing[6] == 1:
        note = f"\nℹ️ حساب قبلی با امتیاز {existing[3]} برای این شماره پیدا شد؛ پس از تکمیل مراحل، اطلاعات قبلی شما بازیابی می‌شود."

    await update.message.reply_text(
        f"✅ شماره {norm_phone} تایید شد.{note}\n\n"
        "مرحله ۲ از ۴ — لطفاً نام اکانت پابجی خود را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME


async def reg_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await admin_input_handler(update, context):
        return ConversationHandler.END
    ok, result = validate_pubg_name(update.message.text or "")
    if not ok:
        await update.message.reply_text(result)
        return REG_NAME
    context.user_data["pubg_name"] = result
    await update.message.reply_text("مرحله ۳ از ۴ — عالیه! حالا آیدی عددی پابجی خود را وارد کنید:")
    return REG_PUBG_ID


async def reg_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok, result = validate_pubg_id(update.message.text or "")
    if not ok:
        await update.message.reply_text(result)
        return REG_PUBG_ID
    context.user_data["pubg_id"] = result
    await update.message.reply_text(
        "مرحله ۴ از ۴ — یک رمز عبور دلخواه (حداقل ۴ کاراکتر) برای حساب خود تعیین کنید تا هر زمان با شماره و رمز وارد شوید:"
    )
    return REG_PASSWORD


async def reg_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pw = (update.message.text or "").strip()
    if len(pw) < 4:
        await update.message.reply_text("رمز عبور باید حداقل ۴ کاراکتر باشد. یک رمز عبور دیگر وارد کنید:")
        return REG_PASSWORD

    uid = update.effective_user.id
    user_prev = get_user(uid)
    phone = context.user_data.get("reg_phone") or (user_prev[5] if user_prev else "")
    if not phone:
        await update.message.reply_text(
            "ابتدا شماره موبایل خود را تایید کنید:",
            reply_markup=contact_share_kb(),
        )
        return REG_PHONE

    name = context.user_data["pubg_name"]
    pid = context.user_data["pubg_id"]
    inviter_id = context.user_data.pop("pending_inviter", None)

    referral_awarded = complete_user_registration(uid, phone, name, pid, pw, inviter_id=inviter_id)
    if referral_awarded and inviter_id:
        ref_pts = get_setting("ref_points", "1")
        try:
            await context.bot.send_message(
                chat_id=inviter_id,
                text=(
                    f"🎉 تبریک! کاربر «{name}» با لینک دعوت اختصاصی شما وارد شد و احراز هویت را تکمیل کرد.\n"
                    f"⭐ {ref_pts} امتیاز به موجودی شما اضافه شد."
                ),
            )
        except Exception:
            pass

    user_now = get_user(uid)
    await update.message.reply_text(
        "✅ ثبت‌نام و احراز هویت با موفقیت تکمیل شد!\n\n"
        f"🎮 نام اکانت: {user_now[0]}\n"
        f"🆔 آیدی پابجی: {user_now[1]}\n"
        f"📱 شماره موبایل: {user_now[5]}\n"
        f"⭐ موجودی امتیاز: {user_now[2]} امتیاز",
        reply_markup=main_kb(),
    )
    return ConversationHandler.END


async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📱 شماره موبایل ثبت‌شده خود را وارد کنید (مثلاً 09123456789):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return LOGIN_PHONE


async def login_phone_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    norm_phone = normalize_phone(update.message.text or "")
    if len(norm_phone) < 10:
        await update.message.reply_text("شماره موبایل نامعتبر است. دوباره وارد کنید:")
        return LOGIN_PHONE
    context.user_data["login_phone"] = norm_phone
    await update.message.reply_text("🔑 حالا رمز عبور حساب خود را وارد کنید:")
    return LOGIN_PASSWORD


async def login_password_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pw = (update.message.text or "").strip()
    phone = context.user_data.get("login_phone", "")
    ok, res = login_with_phone_and_password(update.effective_user.id, phone, pw)
    if not ok:
        await update.message.reply_text(
            f"❌ {res}\n\nاگر حساب ندارید /start را بزنید.",
            reply_markup=auth_choice_kb(),
        )
        return AUTH_CHOICE

    user_now = get_user(update.effective_user.id)
    await update.message.reply_text(
        "✅ ورود با موفقیت انجام شد! اطلاعات و امتیازهای قبلی شما بازیابی شد:\n\n"
        f"🎮 نام اکانت: {user_now[0]}\n"
        f"🆔 آیدی پابجی: {user_now[1]}\n"
        f"📱 شماره موبایل: {user_now[5]}\n"
        f"⭐ موجودی امتیاز: {user_now[2]} امتیاز\n"
        f"👥 دعوت‌های موفق: {user_now[3]} نفر",
        reply_markup=main_kb(),
    )
    return ConversationHandler.END


async def edit_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return ConversationHandler.END
    if not await require_verified(update, context):
        return AUTH_CHOICE
    user = get_user(update.effective_user.id)
    context.user_data["reg_phone"] = user[5]
    await update.message.reply_text(
        f"پروفایل فعلی: {user[0]} ({user[1]}) | شماره: {user[5]}\n"
        "نام جدید اکانت پابجی را وارد کنید:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REG_NAME


async def income_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    uid = update.effective_user.id
    user = get_user(uid)
    points = user[2]
    referrals = user[3]
    ref_link = get_referral_link(uid)
    ref_pts = get_setting("ref_points", "1")
    text = (
        "💰 بخش درآمدزایی با دعوت دوستان\n\n"
        f"⭐ امتیاز فعلی شما: {points} امتیاز\n"
        f"👥 تعداد دعوت‌های موفق: {referrals} نفر\n"
        f"🎯 نرخ دعوت: هر دعوت موفق (با احراز هویت) = {ref_pts} امتیاز\n\n"
        "📊 جدول تبدیل امتیاز به پول نقد:\n"
        "• 10,000 تومان = 3 امتیاز\n"
        "• 30,000 تومان = 9 امتیاز\n"
        "• 50,000 تومان = 15 امتیاز\n"
        "• 100,000 تومان = 30 امتیاز\n"
        "• 200,000 تومان = 60 امتیاز\n\n"
        f"🔗 لینک دعوت اختصاصی شما:\n{ref_link}\n\n"
        "برای درخواست برداشت نقدی، پله مورد نظر را انتخاب کنید:"
    )
    await update.message.reply_text(text, reply_markup=build_withdraw_keyboard())


async def withdraw_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_user_verified(update.effective_user.id):
        await q.message.reply_text("ابتدا با /start احراز هویت را تکمیل کنید.", reply_markup=auth_choice_kb())
        return ConversationHandler.END

    key = q.data.replace("wdreq_", "")
    tier = WITHDRAW_TIERS.get(key)
    if not tier:
        return ConversationHandler.END

    uid = update.effective_user.id
    user = get_user(uid)
    needed = tier["points"]
    if user[2] < needed:
        await q.message.reply_text(
            f"امتیاز شما برای {tier['name']} کافی نیست!\n"
            f"امتیاز مورد نیاز: {needed} امتیاز\n"
            f"امتیاز فعلی شما: {user[2]} امتیاز"
        )
        return ConversationHandler.END

    context.user_data["pending_withdraw"] = tier
    await q.message.reply_text(
        f"درخواست {tier['name']} ({needed} امتیاز)\n"
        f"لطفاً شماره کارت بانکی ۱۶ رقمی خود را بفرستید (یا /cancel):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return WITHDRAW_CARD


async def withdraw_card_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ok, card = validate_card_number(update.message.text or "")
    if not ok:
        await update.message.reply_text(card)
        return WITHDRAW_CARD

    tier = context.user_data.pop("pending_withdraw", None)
    if not tier:
        await update.message.reply_text("نشست برداشت منقضی شد.", reply_markup=main_kb())
        return ConversationHandler.END

    uid = update.effective_user.id
    needed = tier["points"]
    if not spend_points(uid, needed):
        await update.message.reply_text("امتیاز شما در لحظه ثبت درخواست کافی نبود.", reply_markup=main_kb())
        return ConversationHandler.END

    user = get_user(uid)
    oid = create_order(uid, "درآمدزایی / برداشت", tier["name"], tier["amount"], user_card=card, points_used=needed)
    kb = [[InlineKeyboardButton("ثبت کردن", callback_data=f"approve_wd_{oid}"), InlineKeyboardButton("رد کردن", callback_data=f"reject_wd_{oid}")]]
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"💸 درخواست درآمدزایی #{oid}\n"
            f"مبلغ: {tier['amount']:,} تومان\n"
            f"امتیاز کسرشده: {needed} امتیاز\n"
            f"شماره کارت: {card}\n"
            f"کاربر: {user[0]} ({user[1]}) | شماره: {user[5]}\n"
            f"آیدی تلگرام: {uid}"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await update.message.reply_text(
        f"✅ درخواست برداشت {tier['amount']:,} تومان ({needed} امتیاز) ثبت شد و برای ادمین ارسال گردید.\nکد پیگیری: #{oid}",
        reply_markup=main_kb(),
    )
    return ConversationHandler.END


async def custom_btn_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    bid = q.data.replace("cbtn_", "")
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT url_or_text FROM inline_buttons WHERE id = ?", (bid,))
    row = c.fetchone()
    conn.close()
    if row:
        await q.message.reply_text(row[0])


async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    mode = "PostgreSQL (پایدار)" if USE_POSTGRES else f"SQLite ({DB_PATH})"
    await update.message.reply_text(
        f"🛠 پنل مدیریت ۳۰ گزینه‌ای کاسس:\nدیتابیس: {mode}\nبک‌آپ: /backup_db | آمار استارت: /starts",
        reply_markup=admin_panel_kb(1),
    )


async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not is_admin(update.effective_user.id):
        await q.answer("دسترسی ندارید.", show_alert=True)
        return
    await q.answer()
    data = q.data

    if data == "adm_page_1":
        await q.edit_message_reply_markup(reply_markup=admin_panel_kb(1))
        return
    if data == "adm_page_2":
        await q.edit_message_reply_markup(reply_markup=admin_panel_kb(2))
        return

    conn = DBConnection()
    c = conn.cursor()

    if data == "adm_1":
        c.execute(
            "SELECT COUNT(*), "
            "COALESCE(SUM(CASE WHEN COALESCE(is_verified,0)=1 THEN 1 ELSE 0 END),0), "
            "COALESCE(SUM(points),0), COALESCE(SUM(referrals),0) FROM users"
        )
        u_cnt, v_cnt, pts, refs = c.fetchone()
        merged = int(get_setting("total_merged_accounts", "0") or "0")
        conn.close()
        total_starts, unique_starts = get_start_stats()
        await q.message.reply_text(
            f"🚀 کل استارت‌ها: {total_starts}\n"
            f"🙋 کاربران یکتای استارت‌زده: {unique_starts}\n"
            f"👥 کل ردیف‌های کاربران: {u_cnt}\n"
            f"✅ کاربران تاییدشده: {v_cnt}\n"
            f"🔄 ادغام/انتقال حساب: {merged}\n"
            f"⭐ کل امتیازها: {pts}\n"
            f"🔗 کل دعوت‌ها: {refs}"
        )
        return
    if data == "adm_2":
        c.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
        rows = dict(c.fetchall())
        conn.close()
        await q.message.reply_text(f"📦 در انتظار: {rows.get('pending',0)}\n✅ تاییدشده: {rows.get('approved',0)}\n❌ ردشده: {rows.get('rejected',0)}")
        return
    if data == "adm_3":
        c.execute("SELECT COALESCE(SUM(price),0), COALESCE(SUM(points_used),0) FROM orders WHERE status='approved'")
        money, used = c.fetchone()
        conn.close()
        await q.message.reply_text(f"💰 جمع تاییدشده: {money:,} تومان\n🎁 امتیاز مصرفی: {used}")
        return
    if data == "adm_6":
        c.execute("SELECT user_id FROM admins")
        admins = [str(r[0]) for r in c.fetchall()]
        conn.close()
        await q.message.reply_text("👑 ادمین‌ها:\n" + "\n".join(admins))
        return
    if data == "adm_17":
        c.execute("SELECT id, title, url_or_text FROM inline_buttons")
        btns = c.fetchall()
        conn.close()
        txt = "\n".join([f"{r[0]} | {r[1]} -> {r[2]}" for r in btns]) or "خالی است."
        await q.message.reply_text(txt)
        return
    if data == "adm_27":
        cur = get_setting("force_join_enabled", "0")
        nxt = "0" if cur == "1" else "1"
        set_setting("force_join_enabled", nxt)
        conn.close()
        await q.message.reply_text(f"جوین اجباری روی {'روشن' if nxt=='1' else 'خاموش'} تنظیم شد.")
        return
    if data == "adm_28":
        cur = get_setting("maintenance", "0")
        nxt = "0" if cur == "1" else "1"
        set_setting("maintenance", nxt)
        conn.close()
        await q.message.reply_text(f"حالت تعمیرات روی {'روشن' if nxt=='1' else 'خاموش'} تنظیم شد.")
        return
    if data == "adm_30":
        c.execute("SELECT order_id, user_id, order_type, item_name, status FROM orders ORDER BY order_id DESC LIMIT 10")
        rows = c.fetchall()
        conn.close()
        txt = "\n".join([f"#{r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]}" for r in rows]) or "سفارشی نیست."
        await q.message.reply_text(txt + "\n\nبرای دریافت فایل بک‌آپ /backup_db را بزنید.")
        return

    conn.close()
    context.user_data["adm_action"] = data
    prompts = {
        "adm_4": "آیدی عددی ادمین جدید را بفرستید:",
        "adm_5": "آیدی عددی ادمین برای حذف را بفرستید:",
        "adm_7": "آیدی_عددی|نام_پابجی|آیدی_پابجی بفرستید:",
        "adm_8": "آیدی_عددی|مقدار_امتیاز (افزایش) بفرستید:",
        "adm_9": "آیدی_عددی|مقدار_امتیاز (کسر) بفرستید:",
        "adm_10": "آیدی_عددی|امتیاز_جدید بفرستید:",
        "adm_11": "آیدی_عددی|متن_پیام بفرستید:",
        "adm_12": "متن پیام همگانی را بفرستید:",
        "adm_13": "یک پیام بفرستید تا برای همه کپی شود:",
        "adm_14": "عنوان|لینک_یا_متن|نوع(url یا text) بفرستید:",
        "adm_15": "ID کلید شیشه‌ای برای حذف را بفرستید:",
        "adm_16": "ID|عنوان_جدید|لینک_یا_متن_جدید بفرستید:",
        "adm_18": "متن جدید خوش‌آمدگویی (یا - برای پیش‌فرض):",
        "adm_19": "متن جدید بنر (یا - برای پیش‌فرض):",
        "adm_20": "متن جدید پشتیبانی (یا - برای پیش‌فرض):",
        "adm_21": "شماره کارت جدید ادمین:",
        "adm_22": "نام صاحب کارت جدید:",
        "adm_23": "آیدی عددی پابجی ادمین:",
        "adm_24": "امتیاز مورد نیاز 60 UC رایگان:",
        "adm_25": "امتیاز مورد نیاز 1K چیکن رایگان:",
        "adm_26": "امتیاز هر دعوت موفق:",
        "adm_29": "آیدی عددی، شماره یا نام پابجی برای جستجو:",
    }
    await q.message.reply_text(prompts.get(data, "مقدار را بفرستید:"))


async def admin_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(uid):
        return False
    action = context.user_data.get("adm_action")
    if not action:
        return False

    context.user_data.pop("adm_action", None)
    txt = (update.message.text or "").strip()
    conn = DBConnection()
    c = conn.cursor()

    try:
        if action == "adm_4":
            c.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (int(txt),))
            conn.commit()
            await update.message.reply_text("ادمین اضافه شد.")
        elif action == "adm_5":
            target = int(txt)
            if target == ADMIN_ID:
                await update.message.reply_text("ادمین اصلی قابل حذف نیست.")
            else:
                c.execute("DELETE FROM admins WHERE user_id = ?", (target,))
                conn.commit()
                await update.message.reply_text("ادمین حذف شد.")
        elif action == "adm_7":
            u_id, p_name, p_id = [x.strip() for x in txt.split("|", 2)]
            c.execute(
                "INSERT OR IGNORE INTO users (user_id, pubg_name, pubg_id, points, referrals) VALUES (?, ?, ?, 0, 0)",
                (int(u_id), p_name, p_id),
            )
            conn.commit()
            await update.message.reply_text("عضو ثبت شد.")
        elif action in ("adm_8", "adm_9", "adm_10"):
            u_id, val = [x.strip() for x in txt.split("|", 1)]
            u_id, val = int(u_id), int(val)
            if action == "adm_8":
                c.execute("UPDATE users SET points = COALESCE(points,0) + ? WHERE user_id = ?", (val, u_id))
            elif action == "adm_9":
                c.execute(
                    "UPDATE users SET points = CASE WHEN COALESCE(points,0) - ? < 0 THEN 0 ELSE COALESCE(points,0) - ? END WHERE user_id = ?",
                    (val, val, u_id),
                )
            else:
                c.execute("UPDATE users SET points = ? WHERE user_id = ?", (val, u_id))
            conn.commit()
            await update.message.reply_text("امتیاز بروز شد.")
        elif action == "adm_11":
            u_id, msg = [x.strip() for x in txt.split("|", 1)]
            await context.bot.send_message(chat_id=int(u_id), text=msg)
            await update.message.reply_text("پیام ارسال شد.")
        elif action == "adm_12":
            c.execute("SELECT user_id FROM users")
            users = [r[0] for r in c.fetchall()]
            ok = 0
            for u in users:
                try:
                    await context.bot.send_message(chat_id=u, text=txt)
                    ok += 1
                except Exception:
                    pass
            await update.message.reply_text(f"ارسال همگانی انجام شد ({ok}/{len(users)}).")
        elif action == "adm_13":
            c.execute("SELECT user_id FROM users")
            users = [r[0] for r in c.fetchall()]
            ok = 0
            for u in users:
                try:
                    await context.bot.copy_message(chat_id=u, from_chat_id=uid, message_id=update.message.message_id)
                    ok += 1
                except Exception:
                    pass
            await update.message.reply_text(f"کپی همگانی انجام شد ({ok}/{len(users)}).")
        elif action == "adm_14":
            parts = [x.strip() for x in txt.split("|")]
            title, target = parts[0], parts[1]
            kind = parts[2] if len(parts) > 2 and parts[2] in ("url", "text") else "url"
            c.execute("INSERT INTO inline_buttons (title, url_or_text, kind) VALUES (?, ?, ?)", (title, target, kind))
            conn.commit()
            await update.message.reply_text("کلید شیشه‌ای اضافه شد.")
        elif action == "adm_15":
            c.execute("DELETE FROM inline_buttons WHERE id = ?", (int(txt),))
            conn.commit()
            await update.message.reply_text("کلید شیشه‌ای حذف شد.")
        elif action == "adm_16":
            bid, title, target = [x.strip() for x in txt.split("|", 2)]
            c.execute("UPDATE inline_buttons SET title=?, url_or_text=? WHERE id=?", (title, target, int(bid)))
            conn.commit()
            await update.message.reply_text("کلید شیشه‌ای ویرایش شد.")
        elif action == "adm_18":
            set_setting("welcome_msg", "" if txt == "-" else txt)
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_19":
            set_setting("banner_msg", "" if txt == "-" else txt)
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_20":
            set_setting("support_msg", "" if txt == "-" else txt)
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_21":
            set_setting("admin_card", txt)
            await update.message.reply_text("کارت بروز شد.")
        elif action == "adm_22":
            set_setting("admin_card_name", txt)
            await update.message.reply_text("نام کارت بروز شد.")
        elif action == "adm_23":
            set_setting("admin_pubg_id", txt)
            await update.message.reply_text("آیدی پابجی بروز شد.")
        elif action == "adm_24":
            set_setting("free_uc_60_pts", str(int(txt)))
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_25":
            set_setting("free_chk_1k_pts", str(int(txt)))
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_26":
            set_setting("ref_points", str(int(txt)))
            await update.message.reply_text("ذخیره شد.")
        elif action == "adm_29":
            c.execute(
                "SELECT user_id, pubg_name, pubg_id, phone, points, referrals FROM users "
                "WHERE CAST(user_id AS TEXT)=? OR pubg_name LIKE ? OR phone LIKE ?",
                (txt, f"%{txt}%", f"%{txt}%"),
            )
            rows = c.fetchall()
            out = "\n".join([f"{r[0]} | {r[1]} | {r[2]} | {r[3]} | pts:{r[4]} | ref:{r[5]}" for r in rows]) or "پیدا نشد."
            await update.message.reply_text(out)
    except Exception as e:
        await update.message.reply_text(f"فرمت نامعتبر است: {e}")
    finally:
        conn.close()
    return True


async def debug_ref(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    conn = DBConnection()
    c = conn.cursor()
    c.execute("SELECT user_id, pubg_name, phone, is_verified, points, referrals, invited_by FROM users LIMIT 20")
    rows = c.fetchall()
    conn.close()
    if not rows:
        await update.message.reply_text("جدول کاربران خالی است.")
        return
    lines = [f"ID:{r[0]} | {r[1]} | Tel:{r[2]} | تایید:{r[3]} | امتیاز:{r[4]} | دعوت:{r[5]} | معرف:{r[6]}" for r in rows]
    await update.message.reply_text("\n".join(lines))


async def referral_banner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    uid = update.effective_user.id
    ref_link = get_referral_link(uid)
    custom_banner = get_setting("banner_msg", "").strip()
    ref_pts = get_setting("ref_points", "1")
    uc_pts = get_setting("free_uc_60_pts", "26")
    chk_pts = get_setting("free_chk_1k_pts", "2")
    banner_text = custom_banner or (
        "🔥 فروشگاه هوشمند پابجی موبایل | کاسس (Cases) 🔥\n\n"
        "💎 خرید و فروش چیکن با بهترین نرخ\n"
        "⚡ خرید یوسی مطمئن و سریع\n"
        "🎁 دریافت یوسی و چیکن رایگان با جمع‌آوری امتیاز!\n"
        f"• 60 UC رایگان = {uc_pts} امتیاز\n"
        f"• هر 1K چیکن رایگان = {chk_pts} امتیاز\n"
        f"• به ازای هر ورود با لینک دعوت شما = {ref_pts} امتیاز\n\n"
        f"🔗 لینک دعوت اختصاصی شما:\n{ref_link}"
    )
    await update.message.reply_text(banner_text, reply_markup=main_kb())


async def points_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    uid = update.effective_user.id
    user = get_user(uid)
    points = user[2]
    referrals = user[3]
    ref_link = get_referral_link(uid)
    uc_pts = get_setting("free_uc_60_pts", "26")
    chk_pts = get_setting("free_chk_1k_pts", "2")
    await update.message.reply_text(
        f"⭐ موجودی امتیاز شما: {points} امتیاز\n"
        f"👥 تعداد دعوت‌های موفق: {referrals} نفر\n"
        f"🎯 60 UC رایگان: {uc_pts} امتیاز | هر 1K چیکن: {chk_pts} امتیاز\n\n"
        f"🔗 لینک دعوت شما:\n{ref_link}",
        reply_markup=main_kb(),
    )


async def free_rewards_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    uid = update.effective_user.id
    user = get_user(uid)
    uc_pts = get_setting("free_uc_60_pts", "26")
    chk_pts = get_setting("free_chk_1k_pts", "2")
    await update.message.reply_text(
        f"🎁 بخش یوسی و چیکن رایگان\n"
        f"⭐ امتیاز فعلی شما: {user[2]} امتیاز\n"
        f"• 60 UC = {uc_pts} امتیاز\n"
        f"• هر 1K چیکن = {chk_pts} امتیاز\n\n"
        f"پک مورد نظر خود را انتخاب کنید تا سفارش برای ادمین ثبت شود:",
        reply_markup=build_free_rewards_keyboard(),
    )


async def free_reward_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_user_verified(update.effective_user.id):
        await q.message.reply_text("ابتدا با /start احراز هویت را تکمیل کنید.", reply_markup=auth_choice_kb())
        return

    key = q.data.replace("freereq_", "")
    item = FREE_REWARD_ITEMS.get(key)
    if not item:
        return

    uid = update.effective_user.id
    user = get_user(uid)

    needed = get_reward_points(key, item["points"])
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

    oid = create_order(uid, "جایزه رایگان امتیازی", item["name"], 0, user_card="", points_used=needed)
    kb = [[InlineKeyboardButton("ثبت کردن", callback_data=f"approve_free_{oid}"), InlineKeyboardButton("رد کردن", callback_data=f"reject_free_{oid}")]]
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"🎁 درخواست جایزه رایگان #{oid}\n"
            f"آیتم: {item['name']}\n"
            f"امتیاز کسرشده: {needed} امتیاز\n"
            f"کاربر: {user[0]} | آیدی پابجی: {user[1]} | شماره: {user[5]}\n"
            f"آیدی تلگرام: {uid}\n"
            f"لطفاً آیتم را در بازی ارسال و ثبت کنید:"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await q.message.reply_text(
        f"✅ درخواست {item['name']} ({needed} امتیاز) ثبت شد و برای ادمین ارسال گردید.\nکد پیگیری: #{oid}"
    )


async def uc_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    await update.message.reply_text(
        "لیست پک‌های یوسی (قیمت‌ها با احتساب سود پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(UC_ITEMS, "buy_"),
    )


async def chicken_buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    await update.message.reply_text(
        "لیست خرید چیکن (مبنای هر 1K برابر 13,000 تومان + سود پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(CHICKEN_BUY_ITEMS, "buy_"),
    )


async def buy_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_user_verified(update.effective_user.id):
        await q.message.reply_text("ابتدا با /start احراز هویت را تکمیل کنید.", reply_markup=auth_choice_kb())
        return ConversationHandler.END

    key = q.data.replace("buy_", "")
    if key in UC_ITEMS:
        item, otype = UC_ITEMS[key], "خرید یوسی"
    else:
        item, otype = CHICKEN_BUY_ITEMS[key], "خرید چیکن"
    context.user_data["pending_buy"] = {"order_type": otype, "item_name": item["name"], "price": item["price"]}
    card_num = get_setting("admin_card", ADMIN_CARD)
    card_name = get_setting("admin_card_name", ADMIN_CARD_NAME)
    await q.message.reply_text(
        f"محصول: {item['name']}\n"
        f"مبلغ: {item['price']:,} تومان\n"
        f"کارت: {card_num} ({card_name})\n"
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
    kb = [[InlineKeyboardButton("ثبت کردن", callback_data=f"approve_buy_{oid}"), InlineKeyboardButton("رد کردن", callback_data=f"reject_buy_{oid}")]]
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=(
            f"سفارش #{oid} ({p['order_type']})\n"
            f"آیتم: {p['item_name']} - {p['price']:,} ت\n"
            f"کاربر: {user[0]} ({user[1]}) | شماره: {user[5]}\n"
            f"آیدی تلگرام: {uid}"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await update.message.reply_text("رسید ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def chicken_sell_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return
    if not await require_verified(update, context):
        return
    await update.message.reply_text(
        "لیست فروش چیکن به ما (مبنای هر 1K برابر 12,000 تومان + افزایش پله‌به‌پله):",
        reply_markup=build_two_col_keyboard(CHICKEN_SELL_ITEMS, "sell_"),
    )


async def sell_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_user_verified(update.effective_user.id):
        await q.message.reply_text("ابتدا با /start احراز هویت را تکمیل کنید.", reply_markup=auth_choice_kb())
        return ConversationHandler.END

    item = CHICKEN_SELL_ITEMS[q.data.replace("sell_", "")]
    context.user_data["pending_sell"] = {"item_name": item["name"], "price": item["price"]}
    await q.message.reply_text(f"فروش {item['name']} ({item['price']:,} ت)\nشماره کارت خود را بفرستید:")
    return SELL_CARD


async def sell_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["pending_sell"]["user_card"] = update.message.text.strip()
    p = context.user_data["pending_sell"]
    pubg_id = get_setting("admin_pubg_id", ADMIN_PUBG_ID)
    await update.message.reply_text(
        f"1. {p['item_name']} را به آیدی {pubg_id} در بازی بفرستید.\n"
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
    kb = [[InlineKeyboardButton("ثبت کردن", callback_data=f"approve_sell_{oid}"), InlineKeyboardButton("رد کردن", callback_data=f"reject_sell_{oid}")]]
    await context.bot.send_video(
        chat_id=ADMIN_ID,
        video=update.message.video.file_id,
        caption=(
            f"فروش چیکن #{oid}\n"
            f"آیتم: {p['item_name']} - {p['price']:,} ت\n"
            f"کارت: {p['user_card']}\n"
            f"کاربر: {user[0]} ({user[1]}) | شماره: {user[5]}"
        ),
        reply_markup=InlineKeyboardMarkup(kb),
    )
    await update.message.reply_text("ویدیو ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def admin_decision(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not is_admin(update.effective_user.id):
        await q.answer("دسترسی ندارید.", show_alert=True)
        return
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
            msg = f"سفارش شما ثبت شد.\nمحصول: {item_name}\nمبلغ: {price:,} تومان\nتاریخ: {dt}\nکد پیگیری: #{oid}"
        elif ocat == "free":
            msg = f"جایزه رایگان شما ثبت و ارسال شد.\nآیتم: {item_name}\nامتیاز مصرف‌شده: {points_used}\nتاریخ: {dt}\nکد پیگیری: #{oid}"
        elif ocat == "wd":
            msg = f"مبلغ درآمدزایی به کارت شما واریز شد.\nمبلغ: {price:,} تومان\nشماره کارت: {user_card}\nامتیاز مصرف‌شده: {points_used}\nتاریخ: {dt}\nکد پیگیری: #{oid}"
        else:
            msg = f"مبلغ فروش چیکن واریز شد.\nآیتم: {item_name}\nمبلغ: {price:,} تومان\nکارت: {user_card}\nتاریخ: {dt}\nکد پیگیری: #{oid}"
        await context.bot.send_message(chat_id=uid, text=msg)
        if q.message.photo or q.message.video:
            await q.edit_message_caption(caption=(q.message.caption or "") + f"\nتایید شد ({dt})")
        else:
            await q.edit_message_text(text=(q.message.text or "") + f"\n\n✅ تایید شد ({dt})")
    else:
        set_status(oid, "rejected")
        if ocat in ("free", "wd") and points_used > 0:
            refund_points(uid, points_used)
            await context.bot.send_message(chat_id=uid, text=f"سفارش #{oid} رد شد و {points_used} امتیاز به حساب شما بازگشت داده شد.")
        else:
            await context.bot.send_message(chat_id=uid, text=f"سفارش #{oid} رد شد.")
        if q.message.photo or q.message.video:
            await q.edit_message_caption(caption=(q.message.caption or "") + "\nرد شد")
        else:
            await q.edit_message_text(text=(q.message.text or "") + "\n\n❌ رد شد")


async def support_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_maintenance_and_join(update, context):
        return ConversationHandler.END
    if not await require_verified(update, context):
        return AUTH_CHOICE
    custom_sup = get_setting("support_msg", "").strip()
    prompt = custom_sup or "پیام پشتیبانی را بنویسید (یا /cancel):"
    await update.message.reply_text(prompt, reply_markup=ReplyKeyboardRemove())
    return SUPPORT_MSG


async def support_recv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    user = get_user(u.id)
    phone_txt = user[5] if user else ""
    await context.bot.send_message(chat_id=ADMIN_ID, text=f"پشتیبانی از {u.full_name} ({u.id}) | {phone_txt}:\n{update.message.text}")
    await update.message.reply_text("پیام شما ارسال شد.", reply_markup=main_kb())
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("adm_action", None)
    context.user_data.pop("pending_withdraw", None)
    kb = main_kb() if is_user_verified(update.effective_user.id) else auth_choice_kb()
    await update.message.reply_text("لغو شد.", reply_markup=kb)
    return ConversationHandler.END


def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex("^(ثبت‌نام و احراز هویت جدید|ورود به حساب قبلی \\(شماره و رمز\\))$"), auth_choice_handler),
            MessageHandler(filters.Regex("^ورود به حساب دیگر$"), login_start),
            MessageHandler(filters.Regex("^پروفایل من / ویرایش$"), edit_profile),
            CallbackQueryHandler(buy_select, pattern="^buy_"),
            CallbackQueryHandler(sell_select, pattern="^sell_"),
            CallbackQueryHandler(withdraw_select, pattern="^wdreq_"),
            MessageHandler(filters.Regex("^پشتیبانی$"), support_start),
        ],
        states={
            AUTH_CHOICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, auth_choice_handler)],
            REG_PHONE: [
                MessageHandler(filters.CONTACT, reg_phone_recv),
                MessageHandler(filters.TEXT & ~filters.COMMAND, reg_phone_recv),
            ],
            REG_NAME: [MessageHandler((filters.TEXT | filters.PHOTO | filters.VIDEO) & ~filters.COMMAND, reg_name)],
            REG_PUBG_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_id)],
            REG_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_password)],
            LOGIN_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_phone_recv)],
            LOGIN_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_password_recv)],
            WAITING_RECEIPT: [MessageHandler(filters.PHOTO, receipt_photo)],
            SELL_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, sell_card)],
            SELL_VIDEO: [MessageHandler(filters.VIDEO, sell_video)],
            SUPPORT_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, support_recv)],
            WITHDRAW_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, withdraw_card_recv)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(CommandHandler("starts", starts_cmd))
    app.add_handler(CommandHandler("backup_db", backup_db_cmd))
    app.add_handler(CommandHandler("debug_ref", debug_ref))
    app.add_handler(MessageHandler(filters.Regex("^خرید یوسی$"), uc_menu))
    app.add_handler(MessageHandler(filters.Regex("^خرید چیکن$"), chicken_buy_menu))
    app.add_handler(MessageHandler(filters.Regex("^فروش چیکن به ما$"), chicken_sell_menu))
    app.add_handler(MessageHandler(filters.Regex("^یوسی و چیکن رایگان$"), free_rewards_menu))
    app.add_handler(MessageHandler(filters.Regex("^درآمدزایی$"), income_menu))
    app.add_handler(MessageHandler(filters.Regex("^بنر تبلیغاتی$"), referral_banner))
    app.add_handler(MessageHandler(filters.Regex("^موجودی امتیاز$"), points_balance))
    app.add_handler(MessageHandler((filters.TEXT | filters.PHOTO | filters.VIDEO) & ~filters.COMMAND, admin_input_handler))
    app.add_handler(CallbackQueryHandler(admin_panel_callback, pattern="^adm_"))
    app.add_handler(CallbackQueryHandler(custom_btn_click, pattern="^cbtn_"))
    app.add_handler(CallbackQueryHandler(free_reward_request, pattern="^freereq_"))
    app.add_handler(CallbackQueryHandler(admin_decision, pattern="^(approve|reject)_"))

    print("ربات کاسس روشن شد...", flush=True)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
