from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
import random, string, datetime, threading, os, re
from flask import Flask
import psycopg2, psycopg2.extras
from psycopg2 import pool

TOKEN = os.getenv("TOKEN", "9090596342:AAEMZ0Dzw1voSoWSTrK71-xSBN0mLwbY-Vc")
ADMIN_ID = 7103700512
CARD_NUMBER = "6219861884800672"
CARD_NAME = "عباس علی پور"
SUPPORT_ID = "@Vexora_Support_1"
PROXY_URL = None
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://vexora_bd_user:ukMNYh6FyXJ5c4cD02UuwB849yws8oaT@dpg-dcal1cu7bikc73csapug-a.frankfurt-postgres.render.com/vexora_bd")

db_pool = psycopg2.pool.SimpleConnectionPool(1, 10, DATABASE_URL)

def db_execute(query, params=()):
    conn = db_pool.getconn()
    try:
        cur = conn.cursor(); cur.execute(query, params); conn.commit(); cur.close()
    except Exception:
        conn.rollback(); raise
    finally:
        db_pool.putconn(conn)

def db_fetchone(query, params=()):
    conn = db_pool.getconn()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute(query, params); r = cur.fetchone(); cur.close(); return r
    finally:
        db_pool.putconn(conn)

def db_fetchall(query, params=()):
    conn = db_pool.getconn()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute(query, params); r = cur.fetchall(); cur.close(); return r
    finally:
        db_pool.putconn(conn)

conn = db_pool.getconn(); cur = conn.cursor()
cur.execute('''CREATE TABLE IF NOT EXISTS users (user_id BIGINT PRIMARY KEY, tg_username TEXT, username TEXT, plan TEXT, config TEXT, status TEXT, balance INTEGER DEFAULT 0, expire_date TEXT, is_banned INTEGER DEFAULT 0)''')
cur.execute('''CREATE TABLE IF NOT EXISTS admins (user_id BIGINT PRIMARY KEY)''')
cur.execute('''CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, user_id BIGINT, amount INTEGER, plan_name TEXT, date TEXT)''')
cur.execute('''CREATE TABLE IF NOT EXISTS pending_orders (id SERIAL PRIMARY KEY, order_code TEXT, user_id BIGINT, service_username TEXT, plan_name TEXT, plan_days INTEGER, type TEXT, charge_amount INTEGER DEFAULT 0, receipt_photo_id TEXT, status TEXT DEFAULT 'pending')''')
cur.execute('''CREATE TABLE IF NOT EXISTS plans (plan_key TEXT PRIMARY KEY, name TEXT, days INTEGER, price_toman INTEGER, price_rial INTEGER, plan_type TEXT DEFAULT 'vpn', active INTEGER DEFAULT 1)''')
cur.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
cur.execute('''CREATE TABLE IF NOT EXISTS broadcast_logs (id SERIAL PRIMARY KEY, message_id BIGINT, user_id BIGINT, sent_at TEXT)''')

cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS order_code TEXT")
cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS plan_days INTEGER")
cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS type TEXT")
cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS charge_amount INTEGER DEFAULT 0")
cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS receipt_photo_id TEXT")
cur.execute("ALTER TABLE pending_orders ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'pending'")
cur.execute("ALTER TABLE plans ADD COLUMN IF NOT EXISTS plan_type TEXT DEFAULT 'vpn'")
cur.execute("ALTER TABLE plans ADD COLUMN IF NOT EXISTS active INTEGER DEFAULT 1")
conn.commit()
cur.execute("UPDATE users SET balance = 0 WHERE balance IS NULL"); conn.commit()
cur.execute("INSERT INTO admins (user_id) VALUES (%s) ON CONFLICT (user_id) DO NOTHING", (ADMIN_ID,)); conn.commit()

DEFAULT_PLANS = {
    "plan_10":  {"name": "10 گیگ - 30 روزه", "days": 30, "price_toman": 55000,  "plan_type": "vpn"},
    "plan_20":  {"name": "20 گیگ - 30 روزه", "days": 30, "price_toman": 75000,  "plan_type": "vpn"},
    "plan_30":  {"name": "30 گیگ - 30 روزه", "days": 30, "price_toman": 105000, "plan_type": "vpn"},
    "plan_40":  {"name": "40 گیگ - 30 روزه", "days": 30, "price_toman": 140000, "plan_type": "vpn"},
    "plan_50":  {"name": "50 گیگ - 30 روزه", "days": 30, "price_toman": 170000, "plan_type": "vpn"},
    "plan_100": {"name": "100 گیگ - 60 روزه", "days": 60, "price_toman": 310000, "plan_type": "vpn"},
    "game_10":  {"name": "🎮 گیمینگ 10 گیگ - 30 روزه",  "days": 30, "price_toman": 65000,  "plan_type": "gaming"},
    "game_20":  {"name": "🎮 گیمینگ 20 گیگ - 30 روزه",  "days": 30, "price_toman": 115000, "plan_type": "gaming"},
    "game_30":  {"name": "🎮 گیمینگ 30 گیگ - 30 روزه",  "days": 30, "price_toman": 165000, "plan_type": "gaming"},
    "game_40":  {"name": "🎮 گیمینگ 40 گیگ - 30 روزه",  "days": 30, "price_toman": 215000, "plan_type": "gaming"},
    "game_50":  {"name": "🎮 گیمینگ 50 گیگ - 30 روزه",  "days": 30, "price_toman": 265000, "plan_type": "gaming"},
    "game_100": {"name": "🎮 گیمینگ 100 گیگ - 60 روزه", "days": 60, "price_toman": 515000, "plan_type": "gaming"},
}

for k, p in DEFAULT_PLANS.items():
    db_execute(
        "INSERT INTO plans (plan_key, name, days, price_toman, price_rial, plan_type) VALUES (%s,%s,%s,%s,%s,%s) "
        "ON CONFLICT (plan_key) DO UPDATE SET name=EXCLUDED.name, days=EXCLUDED.days, "
        "price_toman=EXCLUDED.price_toman, price_rial=EXCLUDED.price_rial, plan_type=EXCLUDED.plan_type",
        (k, p['name'], p['days'], p['price_toman'], p['price_toman']*10, p['plan_type'])
    )

for k, v in {"custom_vpn_price_per_gb": "3000", "custom_gaming_price_per_gb": "4500", "custom_min_gb": "150", "custom_days": "30"}.items():
    db_execute("INSERT INTO settings (key, value) VALUES (%s,%s) ON CONFLICT (key) DO NOTHING", (k, v))

cur.close(); db_pool.putconn(conn)

def get_setting(key, default=None):
    r = db_fetchone("SELECT value FROM settings WHERE key = %s", (key,))
    return r['value'] if r else default

def set_setting(key, value):
    db_execute("INSERT INTO settings (key,value) VALUES (%s,%s) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", (key, str(value)))

def get_plans(plan_type=None):
    rows = db_fetchall("SELECT * FROM plans WHERE active=1 AND plan_type=%s ORDER BY price_toman", (plan_type,)) if plan_type else db_fetchall("SELECT * FROM plans WHERE active=1 ORDER BY price_toman")
    return {r['plan_key']: dict(r) for r in rows}

def get_plan(plan_key):
    r = db_fetchone("SELECT * FROM plans WHERE plan_key = %s", (plan_key,))
    return dict(r) if r else None

def generate_order_code():
    return "VX" + str(random.randint(100000, 999999))

def extract_gb_from_plan_name(plan_name):
    m = re.search(r'(\d+)\s*گیگ', plan_name)
    return int(m.group(1)) if m else 0

WELCOME_BACK_MESSAGE = """
🏠 <b>به منوی اصلی Vexora خوش آمدید!</b>

✨ خوشحالیم که دوباره اینجایید. سیستم ما کاملاً آماده و پایدار است.
برای ادامه، لطفاً یکی از گزینه‌های زیر را انتخاب کنید:

👇🏻
"""

FAQ_MESSAGE = """
❓ <b>سوالات متداول (FAQ)</b>

1️⃣ <b>فیلترشکن شما آی‌پی ثابته؟ میتونم برای صرافی‌های ارز دیجیتال استفاده کنم؟</b>
✅ به دلیل وضعیت نت و محدودیت‌های کشور سرویس ما مناسب ترید نیست و فقط لوکیشن ثابته.

2️⃣ <b>اگه قبل از منقضی شدن اکانت، تمدید کنم روزها و حجم باقی مانده می‌سوزد؟</b>
✅ خیر، بسته تمدید شده برای شما رزرو می‌گردد و به محض پایان حجم یا زمان باقیمانده جایگزین می‌گردد.

3️⃣ <b>سرویس‌ها چند کاربره هستند؟</b>
✅ تمامی سرویس‌های ما سه کاربره هستند و در صورت سوء استفاده و پخش شدن لینک توسط سیستم تشخیص داده شده و مسدود می‌گردد.

4️⃣ <b>فیلترشکن شما از چه نوعی هست؟</b>
✅ فیلترشکن‌های ما v2ray است و پروتکل‌های مختلفی را ساپورت می‌کنیم تا با سخت‌تر شدن حلقه فیلترینگ بتوانیم بهترین سرویس ممکن را ارائه دهیم.

5️⃣ <b>چطور باید از این فیلترشکن استفاده کنم؟</b>
✅ برای آموزش نصب و استفاده از برنامه، روی دکمه «📚 آموزش» بات بزنید.

6️⃣ <b>فیلترشکن وصل نمیشه، چیکار کنم؟</b>
✅ ابتدا سرویس خود را بروزرسانی کنید تا آخرین سرورها را دریافت نمایید. در صورت قطعی با پشتیبانی تماس بگیرید.

7️⃣ <b>فیلترشکن شما تضمینی هست که همیشه مواقع متصل بشه؟</b>
✅ به دلیل تغییرات روزانه وضعیت اینترنت کشور، امکان دادن تضمین نیست. ولی ما تمام تلاشمان را انجام می‌دهیم.

8️⃣ <b>امکان بازگشت وجه دارید؟</b>
✅ امکان بازگشت وجه در صورت حل نشدن مشکل از سمت ما وجود دارد.
"""

def get_main_keyboard():
    return ReplyKeyboardMarkup([
        ["🛒 خرید اشتراک", "🔄 تمدید اشتراک"],
        ["👤 پنل کاربری", "💳 کیف پول"],
        ["📚 راهنمای اتصال", "📞 ارتباط با پشتیبانی"],
        ["🔙 بازگشت به منو"]
    ], resize_keyboard=True)

def get_buy_keyboard():
    return ReplyKeyboardMarkup([["🔙 بازگشت به مرحله قبل", "🏠 بازگشت به منوی اصلی"]], resize_keyboard=True)

async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, is_callback=False):
    context.user_data.clear()
    if is_callback:
        await update.callback_query.edit_message_text(WELCOME_BACK_MESSAGE, parse_mode="HTML")
        await context.bot.send_message(chat_id=update.effective_user.id, text="منوی اصلی 👇", reply_markup=get_main_keyboard())
    else:
        await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    user = update.effective_user
    ud = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user.id,))
    if ud and ud['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return
    db_execute("INSERT INTO users (user_id, tg_username, balance) VALUES (%s,%s,0) ON CONFLICT (user_id) DO NOTHING", (user.id, user.username))
    await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")

async def handle_main_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    ud = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user_id,))
    if ud and ud['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return
    if text == "🔙 بازگشت به منو":
        context.user_data.clear()
        await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")
    elif text == "📞 ارتباط با پشتیبانی":
        await update.message.reply_text(FAQ_MESSAGE, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📬 ارتباط با پشتیبانی (تیکت)", callback_data="open_ticket")]]), parse_mode="HTML")
    elif text == "📚 راهنمای اتصال":
        await update.message.reply_text("📚 <b>راهنمای اتصال</b>\n\n📱 <b>اندروید:</b> v2rayNG\n1. لینک ساب را کپی کنید.\n2. Subscription group settings → + → پیست\n3. Update subscription\n\n🍏 <b>آیفون:</b> V2Box\n1. لینک را کپی کنید.\n2. Config → + → Add Subscription\n\n💻 <b>ویندوز:</b> v2rayN\n1. Subscriptions → Subscribe settings → لینک را اضافه کنید", parse_mode="HTML")
    elif text == "👤 پنل کاربری":
        ui = db_fetchone("SELECT username, plan, status, balance, expire_date FROM users WHERE user_id = %s", (user_id,))
        if ui and ui['status'] == 'active':
            await update.message.reply_text(f"👤 <b>پنل کاربری شما:</b>\n\n▪️ نام کاربری: <code>{ui['username']}</code>\n▪️ پلن فعال: {ui['plan']}\n▪️ تاریخ انقضا: {ui['expire_date'] or 'نامشخص'}\n▪️ وضعیت: ✅ فعال\n💰 موجودی کیف پول: <code>{ui['balance']:,} تومان</code>", parse_mode="HTML")
        else:
            await update.message.reply_text("👤 شما در حال حاضر هیچ اشتراک فعالی ندارید.")
    elif text == "💳 کیف پول":
        r = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
        bal = r['balance'] if r and r['balance'] is not None else 0
        await update.message.reply_text(f"💳 <b>کیف پول شما</b>\n\nموجودی: <code>{bal:,} تومان</code>", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➕ افزایش موجودی", callback_data="wallet_charge")], [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]]), parse_mode="HTML")
    elif text == "🔄 تمدید اشتراک":
        subs = db_fetchall("SELECT username, plan, expire_date FROM users WHERE user_id = %s AND status = 'active'", (user_id,))
        if not subs:
            await update.message.reply_text("⚠️ شما در حال حاضر هیچ اشتراک فعالی برای تمدید ندارید.")
            return
        keyboard = []
        for sub in subs:
            for k, v in get_plans().items():
                if v['name'] == sub['plan']:
                    keyboard.append([InlineKeyboardButton(f"🔄 {sub['plan']} (انقضا: {sub['expire_date']})", callback_data=f"renew_{k}")])
                    break
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")])
        await update.message.reply_text("🔄 <b>کدام اشتراک را می‌خواهید تمدید کنید؟</b>", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    elif text == "🛒 خرید اشتراک":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🛒 اشتراک VPN", callback_data="buy_vpn_menu")],
            [InlineKeyboardButton("🎮 سرور گیمینگ", callback_data="buy_gaming_menu")]
        ])
        await update.message.reply_text("🛒 <b>کدوم سرویس رو می‌خوای بخری؟</b>", reply_markup=kb, parse_mode="HTML")

async def buy_type_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "buy_vpn_menu":
        plans = get_plans("vpn")
        kb = [[InlineKeyboardButton(f"{p['name']} | {p['price_toman']:,} تومان", callback_data=k)] for k, p in plans.items()]
        kb.append([InlineKeyboardButton("✏️ حجم دلخواه VPN (بالای ۱۵۰ گیگ)", callback_data="custom_vpn_start")])
        kb.append([InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")])
        await q.edit_message_text("🛒 <b>پلن‌های VPN</b>\n\nیکی رو انتخاب کن:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")
    elif q.data == "buy_gaming_menu":
        plans = get_plans("gaming")
        kb = [[InlineKeyboardButton(f"{p['name']} | {p['price_toman']:,} تومان", callback_data=k)] for k, p in plans.items()]
        kb.append([InlineKeyboardButton("✏️ حجم دلخواه گیمینگ (بالای ۱۵۰ گیگ)", callback_data="custom_gaming_start")])
        kb.append([InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")])
        await q.edit_message_text("🎮 <b>پلن‌های گیمینگ</b>\n\nیکی رو انتخاب کن:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def plan_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    is_renew = data.startswith("renew_")
    plan_key = data.replace("renew_", "") if is_renew else data
    plan = get_plan(plan_key)
    if not plan:
        await q.edit_message_text("❌ خطا در پیدا کردن پلن.")
        return
    context.user_data['selected_plan'] = plan
    context.user_data['buy_step'] = 'username'
    if is_renew:
        await ask_payment_method(update, context)
    else:
        await q.edit_message_text(
            f"شما پلن <b>{plan['name']}</b> را انتخاب کردید.\n\nنام کاربری اشتراک خود را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🎲 ساخت خودکار نام کاربری", callback_data="auto_username")],
                [InlineKeyboardButton("✍️ وارد کردن نام کاربری دلخواه", callback_data="manual_username")],
                [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
            ]), parse_mode="HTML")

async def handle_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "wallet_back":
        await back_to_menu(update, context, is_callback=True)
    elif q.data == "auto_username":
        base = update.effective_user.username or "vexora_user"
        context.user_data['username'] = f"{base}_{''.join(random.choices(string.digits, k=3))}"
        await show_invoice(update, context)
    elif q.data == "manual_username":
        await q.edit_message_text("✍️ لطفاً نام کاربری دلخواه خود را (به انگلیسی) تایپ و ارسال کنید:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]]))
        context.user_data['buy_step'] = 'waiting_for_username'

async def show_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan = context.user_data.get('selected_plan')
    username = context.user_data.get('username', 'نامشخص')
    if not plan:
        if update.callback_query:
            await update.callback_query.edit_message_text("❌ خطا: لطفاً دوباره تلاش کنید.")
        else:
            await update.message.reply_text("❌ خطا: لطفاً دوباره تلاش کنید.")
        return
    text = (f"🧾 <b>فاکتور سفارش شما</b>\n\n"
            f"▪️ <b>نام اشتراک:</b> {plan['name']}\n"
            f"▪️ <b>نام کاربری سرویس:</b> <code>{username}</code>\n\n"
            f"💰 <b>مبلغ قابل پرداخت:</b>\n<code>{plan['price_toman']:,} تومان</code> (معادل {plan['price_toman']*10:,} ریال)\n\n"
            f"⚠️ آیا این سفارش را تایید می‌کنید؟")
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید و ادامه", callback_data="invoice_confirm")],
                                [InlineKeyboardButton("❌ انصراف", callback_data="invoice_cancel")]])
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=kb, parse_mode="HTML")
    else:
        await update.message.reply_text(text, reply_markup=kb, parse_mode="HTML")

async def invoice_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "invoice_confirm":
        await ask_payment_method(update, context)
    elif q.data == "invoice_cancel":
        context.user_data.clear()
        await q.edit_message_text("❌ سفارش لغو شد. برای شروع دوباره /start بزنید.")

async def ask_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    user_id = update.effective_user.id
    plan = context.user_data.get('selected_plan')
    if not plan:
        msg = "❌ خطا: پلن انتخاب نشده. لطفاً دوباره از منوی خرید اقدام کنید."
        if is_message:
            await update.message.reply_text(msg)
        else:
            await update.callback_query.edit_message_text(msg)
        return
    r = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
    bal = r['balance'] if r and r['balance'] is not None else 0
    if bal > 0:
        text = f"💰 شما <code>{bal:,} تومان</code> در کیف پول دارید.\nمبلغ: <code>{plan['price_toman']:,} تومان</code>\n\nچگونه پرداخت کنید؟"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 پرداخت از کیف پول", callback_data="pay_wallet")],
            [InlineKeyboardButton("🏦 کارت به کارت", callback_data="pay_card")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]])
        if is_message:
            await update.message.reply_text(text, reply_markup=kb, parse_mode="HTML")
        else:
            await update.callback_query.edit_message_text(text, reply_markup=kb, parse_mode="HTML")
    else:
        await process_card_payment(update, context, is_message)

async def payment_method_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    try:
        if q.data == "pay_wallet":
            user_id = update.effective_user.id
            plan = context.user_data.get('selected_plan')
            if not plan:
                await q.edit_message_text("❌ خطا: پلن انتخاب نشده. لطفاً دوباره از منوی خرید اقدام کنید.")
                return
            username = context.user_data.get('username', 'تمدید')
            r = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
            bal = r['balance'] if r and r['balance'] is not None else 0
            if bal >= plan['price_toman']:
                db_execute("UPDATE users SET balance = %s WHERE user_id = %s", (bal - plan['price_toman'], user_id))
                now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                db_execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (%s,%s,%s,%s)",
                           (user_id, plan['price_toman'], plan['name'], now))
                conn = db_pool.getconn(); cur = conn.cursor()
                cur.execute("INSERT INTO pending_orders (user_id, service_username, plan_name, plan_days, type) VALUES (%s,%s,%s,%s,%s) RETURNING id",
                            (user_id, username, plan['name'], plan['days'], 'buy'))
                oid = cur.fetchone()[0]; conn.commit(); cur.close(); db_pool.putconn(conn)
                ui = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (user_id,))
                tgu = ui['tg_username'] if ui else 'ندارد'
                admin_text = (f"🔔 <b>سفارش جدید (کیف پول)!</b>\n\n👤 <b>اطلاعات کاربر:</b>\n▪️ نام: {update.effective_user.first_name}\n▪️ یوزرنیم: @{tgu}\n▪️ آیدی: <code>{user_id}</code>\n\n"
                              f"🧾 <b>جزئیات سفارش:</b>\n▪️ شماره سفارش: <code>#{oid}</code>\n▪️ پلن: {plan['name']}\n▪️ نام کاربری سرویس: <code>{username}</code>\n▪️ مبلغ: {plan['price_toman']:,} تومان (از کیف پول)")
                for admin in db_fetchall("SELECT user_id FROM admins"):
                    try:
                        await context.bot.send_message(chat_id=admin['user_id'], text=admin_text,
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید و ارسال کانفیگ", callback_data=f"approve_order_{oid}")]]),
                            parse_mode="HTML")
                    except Exception as e:
                        print(f"Error sending to admin: {e}")
                await q.edit_message_text("✅ پرداخت انجام شد. منتظر تایید ادمین باشید.", parse_mode="HTML")
            else:
                await q.edit_message_text("❌ موجودی کافی نیست.")
        elif q.data == "pay_card":
            await process_card_payment(update, context)
    except Exception as e:
        print(f"Error in payment_method_selected: {e}")
        try:
            await q.edit_message_text(f"❌ خطا در پردازش پرداخت: {e}")
        except:
            pass

async def process_card_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    try:
        plan = context.user_data.get('selected_plan')
        if not plan:
            msg = "❌ خطا: پلن انتخاب نشده. لطفاً دوباره از منوی خرید اقدام کنید."
            if is_message:
                await update.message.reply_text(msg)
            else:
                await update.callback_query.edit_message_text(msg)
            return
        username = context.user_data.get('username', 'تمدید')
        context.user_data['buy_step'] = 'payment'
        text = (f"📝 <b>سفارش:</b>\n▪️ پلن: {plan['name']}\n▪️ نام کاربری: <code>{username}</code>\n▪️ مبلغ: <code>{plan['price_toman']:,} تومان</code> (معادل {plan['price_toman']*10:,} ریال)\n\n"
                f"💳 <b>کارت:</b>\n<code>{CARD_NUMBER}</code>\n👤 {CARD_NAME}\n\n⚠️ عکس رسید را بفرستید.")
        if is_message:
            await update.message.reply_text(text, parse_mode="HTML")
        else:
            await update.callback_query.edit_message_text(text, parse_mode="HTML")
    except Exception as e:
        print(f"Error in process_card_payment: {e}")
        if is_message:
            await update.message.reply_text("❌ خطا در پردازش پرداخت.")
        else:
            try:
                await update.callback_query.edit_message_text("❌ خطا در پردازش پرداخت.")
            except:
                pass

async def wallet_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "wallet_charge":
        await q.edit_message_text("💰 لطفاً مبلغ شارژ (به تومان) را بنویسید و بفرستید:\nمثلاً: <code>50000</code>",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]]), parse_mode="HTML")
        context.user_data['buy_step'] = 'waiting_for_charge_amount'
    elif q.data == "wallet_back":
        await back_to_menu(update, context, is_callback=True)

async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        uid = update.effective_user.id
        is_admin = db_fetchone("SELECT user_id FROM admins WHERE user_id = %s", (uid,)) is not None
        if is_admin and context.user_data.get('target_user'):
            await handle_admin_config(update, context)
            return

        photo = None
        if update.message.photo:
            photo = update.message.photo[-1].file_id
        elif update.message.document and update.message.document.mime_type and update.message.document.mime_type.startswith("image/"):
            photo = update.message.document.file_id

        if not photo:
            return

        step = context.user_data.get('buy_step')
        user = update.effective_user

        if step not in ['payment', 'wallet_receipt']:
            if context.user_data.get('charge_amount'):
                step = 'wallet_receipt'
            elif context.user_data.get('selected_plan'):
                step = 'payment'
            else:
                await update.message.reply_text("⚠️ لطفاً اول از منوی «🛒 خرید اشتراک» یا «💳 کیف پول» شروع کن.")
                return

        if step == 'wallet_receipt':
            amt = context.user_data.get('charge_amount', 0)
            conn = db_pool.getconn(); cur = conn.cursor()
            cur.execute("INSERT INTO pending_orders (user_id, type, charge_amount, receipt_photo_id) VALUES (%s,%s,%s,%s) RETURNING id",
                        (user.id, 'charge', amt, photo))
            oid = cur.fetchone()[0]; conn.commit(); cur.close(); db_pool.putconn(conn)
            admin_text = f"🔔 <b>درخواست شارژ!</b>\n\n👤 {user.first_name}\n🆔 <code>{user.id}</code>\n💰 مبلغ: <code>{amt:,} تومان</code>"
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید شارژ", callback_data=f"charge_approve_{oid}")],
                                        [InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_order_{oid}")]])
        else:
            plan = context.user_data['selected_plan']
            username = context.user_data.get('username', 'تمدید')
            conn = db_pool.getconn(); cur = conn.cursor()
            cur.execute("INSERT INTO pending_orders (user_id, service_username, plan_name, plan_days, type, receipt_photo_id) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                        (user.id, username, plan['name'], plan['days'], 'buy', photo))
            oid = cur.fetchone()[0]; conn.commit(); cur.close(); db_pool.putconn(conn)
            ui = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (user.id,))
            tgu = ui['tg_username'] if ui else 'ندارد'
            admin_text = (f"🔔 <b>سفارش جدید / رسید پرداخت</b>\n\n👤 <b>خریدار:</b>\n▪️ نام: {user.first_name}\n▪️ یوزرنیم: @{tgu}\n▪️ آیدی: <code>{user.id}</code>\n\n"
                          f"🧾 <b>جزئیات:</b>\n▪️ شماره سفارش: <code>#{oid}</code>\n▪️ پلن: {plan['name']}\n▪️ نام کاربری: <code>{username}</code>\n▪️ مبلغ: {plan['price_toman']:,} تومان")
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید شد", callback_data=f"approve_order_{oid}")],
                                        [InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_order_{oid}")]])
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            db_execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (%s,%s,%s,%s)",
                       (user.id, plan['price_toman'], plan['name'], now))

        sent_count = 0
        for admin in db_fetchall("SELECT user_id FROM admins"):
            try:
                await context.bot.send_photo(chat_id=admin['user_id'], photo=photo, caption=admin_text[:1024], reply_markup=kb, parse_mode="HTML")
                sent_count += 1
            except Exception as e:
                print(f"Error sending photo to admin {admin['user_id']}: {e}")
                try:
                    await context.bot.send_message(chat_id=admin['user_id'], text=admin_text, reply_markup=kb, parse_mode="HTML")
                    sent_count += 1
                except Exception as e2:
                    print(f"Error sending text to admin {admin['user_id']}: {e2}")

        if sent_count == 0:
            await update.message.reply_text("⚠️ خطا در ارسال به ادمین. لطفاً با پشتیبانی تماس بگیرید.")
            return

        await update.message.reply_text(
            "✅ <b>رسید شما دریافت شد.</b>\n\n📤 جهت بررسی به مدیریت ارسال شد. پس از تایید، کانفیگ ارسال می‌شود.\n\n🚀 <b>Vexora | سرعت، امنیت، آزادی</b>",
            parse_mode="HTML", reply_markup=get_main_keyboard())
        context.user_data['buy_step'] = 'none'
    except Exception as e:
        print(f"Error in handle_receipt: {e}")
        await update.message.reply_text(f"❌ خطا در پردازش رسید: {e}")

async def handle_admin_config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        target = context.user_data.get('target_user')
        username = context.user_data.get('target_username')
        plan_name = context.user_data.get('target_plan')
        plan_days = context.user_data.get('target_days', 30)
        order_id = context.user_data.get('order_id')
        custom_code = context.user_data.get('admin_order_code', '')
        caption_text = (update.message.caption or "").strip()

        photo = None
        if update.message.photo:
            photo = update.message.photo[-1].file_id
        elif update.message.document and update.message.document.mime_type and update.message.document.mime_type.startswith("image/"):
            photo = update.message.document.file_id

        if not caption_text:
            await update.message.reply_text("⚠️ لطفاً کانفیگ را در کپشن عکس بفرستید (عکس + کپشن).")
            return
        if not photo:
            await update.message.reply_text("⚠️ لطفاً عکس QR را همراه با کپشن بفرستید.")
            return

        expire_date = (datetime.datetime.now() + datetime.timedelta(days=plan_days)).strftime("%Y-%m-%d")
        gb = extract_gb_from_plan_name(plan_name)
        user_caption = (
            f"✅ سرویس شما آماده شد!\n\n"
            f"▪️ نام سرویس: {username}\n"
            f"▪️ نوع سرویس: اشتراک وی پی ان 🔒\n"
            f"▪️ حجم: {gb} گیگابایت\n"
            f"▪️ مدت زمان: {plan_days} روز\n"
            f"▪️ تعداد کاربر: نامحدود\n\n"
            f"🔗 لینک اشتراک:\n{caption_text}\n\n"
            f"🔖 کد سفارش: {custom_code}\n"
            f"📅 تاریخ انقضا: {expire_date}"
        )
        await context.bot.send_photo(chat_id=target, photo=photo, caption=user_caption[:1024], parse_mode="HTML")
        db_execute("UPDATE users SET username = %s, plan = %s, config = %s, status = %s, expire_date = %s WHERE user_id = %s",
                   (username, plan_name, caption_text, 'active', expire_date, target))
        if order_id:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (order_id,))
        await update.message.reply_text("✅ کانفیگ (عکس + کپشن) برای کاربر ارسال شد.")
        context.user_data['target_user'] = None
        context.user_data['target_username'] = None
        context.user_data['target_plan'] = None
        context.user_data['target_days'] = None
        context.user_data['order_id'] = None
        context.user_data['admin_order_code'] = None
    except Exception as e:
        print(f"Error in handle_admin_config: {e}")
        await update.message.reply_text(f"❌ خطا در ارسال کانفیگ: {e}")

async def safe_edit_message(query, text, parse_mode="HTML"):
    try:
        await query.edit_message_text(text=text, parse_mode=parse_mode)
    except Exception:
        try:
            await query.edit_message_caption(caption=text, parse_mode=parse_mode)
        except Exception as e:
            print(f"Could not edit: {e}")

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not db_fetchone("SELECT user_id FROM admins WHERE user_id = %s", (uid,)):
        return
    total = db_fetchone("SELECT COUNT(*) FROM users")['count']
    active = db_fetchone("SELECT COUNT(*) FROM users WHERE status = 'active'")['count']
    sales_r = db_fetchone("SELECT SUM(amount) FROM sales")
    total_sales = sales_r['sum'] if sales_r['sum'] else 0
    total_admins = db_fetchone("SELECT COUNT(*) FROM admins")['count']
    text = (f"👑 <b>پنل مدیریت Vexora</b>\n\n📊 <b>آمار کلی:</b>\n👥 کل کاربران: <code>{total:,}</code> نفر\n✅ کاربران فعال: <code>{active:,}</code> نفر\n💰 کل فروش: <code>{total_sales:,} تومان</code>\n👑 تعداد ادمین‌ها: <code>{total_admins}</code> نفر\n")
    keyboard = [
        [InlineKeyboardButton("👥 لیست ادمین‌ها", callback_data="admin_list_admins"), InlineKeyboardButton("➕ افزودن ادمین", callback_data="admin_add_admin")],
        [InlineKeyboardButton("📢 پیام همگانی", callback_data="admin_broadcast"), InlineKeyboardButton("🗑 حذف آخرین پیام همگانی", callback_data="admin_broadcast_delete")],
        [InlineKeyboardButton("🔍 جستجوی کاربر", callback_data="admin_search"), InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="admin_track_order")],
        [InlineKeyboardButton("💰 مدیریت کیف پول", callback_data="admin_wallet_manage"), InlineKeyboardButton("💲 مدیریت قیمت‌ها", callback_data="admin_price_menu")],
        [InlineKeyboardButton("🚫 بن کردن کاربر", callback_data="admin_ban_user"), InlineKeyboardButton("✅ آنبن کردن کاربر", callback_data="admin_unban_user")]
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def delete_last_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rows = db_fetchall("SELECT * FROM broadcast_logs")
    if not rows:
        await q.edit_message_text("⚠️ هیچ پیام همگانی‌ای برای حذف وجود ندارد.")
        return
    # آخرین batch (آخرین پیام همگانی) رو پیدا کن
    last_batch = max(r['sent_at'] for r in rows)
    last_rows = [r for r in rows if r['sent_at'] == last_batch]
    deleted = 0
    failed = 0
    for r in last_rows:
        try:
            await context.bot.delete_message(chat_id=r['user_id'], message_id=r['message_id'])
            deleted += 1
        except Exception as e:
            print(f"Delete failed for {r['user_id']}: {e}")
            failed += 1
        db_execute("DELETE FROM broadcast_logs WHERE id = %s", (r['id'],))
    await q.edit_message_text(f"✅ حذف شد:\n▪️ موفق: {deleted}\n▪️ ناموفق (شاید بیشتر از ۴۸ ساعت گذشته): {failed}", parse_mode="HTML")

async def admin_price_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 پنل قیمت VPN", callback_data="price_panel_vpn")],
        [InlineKeyboardButton("🎮 پنل قیمت گیمینگ", callback_data="price_panel_gaming")],
        [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]
    ])
    await q.edit_message_text("💲 <b>مدیریت قیمت‌ها</b>\n\nکدام پنل را باز کنم؟", reply_markup=kb, parse_mode="HTML")

async def price_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, plan_type):
    q = update.callback_query
    await q.answer()
    plans = get_plans(plan_type)
    kb = []
    for k, p in plans.items():
        kb.append([InlineKeyboardButton(f"{p['name']} | {p['price_toman']:,} تومان", callback_data=f"editprice_{k}")])
    if plan_type == "gaming":
        cur_price = get_setting("custom_gaming_price_per_gb", "4500")
        kb.append([InlineKeyboardButton(f"⚙️ قیمت هر گیگ دلخواه: {int(cur_price):,} تومان", callback_data="editprice_custom_gaming")])
        title = "🎮 <b>پنل قیمت گیمینگ</b>\n\nروی هر پلن بزن تا قیمتش رو عوض کنی:"
    else:
        cur_price = get_setting("custom_vpn_price_per_gb", "3000")
        kb.append([InlineKeyboardButton(f"⚙️ قیمت هر گیگ دلخواه: {int(cur_price):,} تومان", callback_data="editprice_custom_vpn")])
        title = "🛒 <b>پنل قیمت VPN</b>\n\nروی هر پلن بزن تا قیمتش رو عوض کنی:"
    kb.append([InlineKeyboardButton("🔙 بازگشت", callback_data="admin_price_menu")])
    await q.edit_message_text(title, reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def admin_edit_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    key = q.data.replace("editprice_", "")
    if key == "custom_vpn":
        cur = get_setting("custom_vpn_price_per_gb", "3000")
        context.user_data['editing_price'] = 'custom_vpn'
        await q.edit_message_text(f"⚙️ قیمت فعلی هر گیگ VPN دلخواه: <code>{int(cur):,} تومان</code>\n\nقیمت جدید (به تومان) را بنویسید:", parse_mode="HTML")
    elif key == "custom_gaming":
        cur = get_setting("custom_gaming_price_per_gb", "4500")
        context.user_data['editing_price'] = 'custom_gaming'
        await q.edit_message_text(f"⚙️ قیمت فعلی هر گیگ گیمینگ دلخواه: <code>{int(cur):,} تومان</code>\n\nقیمت جدید (به تومان) را بنویسید:", parse_mode="HTML")
    else:
        p = get_plan(key)
        if not p:
            await q.edit_message_text("❌ پلن پیدا نشد.")
            return
        context.user_data['editing_price'] = key
        await q.edit_message_text(f"💲 <b>ویرایش قیمت</b>\n\nپلن: {p['name']}\nقیمت فعلی: <code>{p['price_toman']:,} تومان</code>\n\nقیمت جدید (به تومان) را بنویسید:", parse_mode="HTML")
    context.user_data['awaiting_price'] = True

async def custom_gb_start(update: Update, context: ContextTypes.DEFAULT_TYPE, plan_type):
    q = update.callback_query
    await q.answer()
    min_gb = int(get_setting("custom_min_gb", "150"))
    price_per_gb = int(get_setting("custom_gaming_price_per_gb" if plan_type == "gaming" else "custom_vpn_price_per_gb", "4500" if plan_type == "gaming" else "3000"))
    context.user_data['custom_type'] = plan_type
    context.user_data['buy_step'] = 'waiting_for_custom_gb'
    label = "🎮 گیمینگ" if plan_type == "gaming" else "🛒 VPN"
    await q.edit_message_text(
        f"✏️ <b>حجم دلخواه {label}</b>\n\n"
        f"▪️ حداقل حجم: <b>{min_gb} گیگ</b>\n"
        f"▪️ قیمت هر گیگ: <code>{price_per_gb:,} تومان</code>\n\n"
        f"لطفاً حجم مورد نظر خود (به گیگ) را وارد کنید:",
        parse_mode="HTML")

async def admin_list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    admins = db_fetchall("SELECT user_id FROM admins")
    text = "👥 <b>لیست ادمین‌ها:</b>\n\n"
    kb = []
    for a in admins:
        aid = a['user_id']
        r = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (aid,))
        un = r['tg_username'] if r and r['tg_username'] else "ندارد"
        text += f"▪️ آیدی: <code>{aid}</code> | یوزرنیم: @{un}\n"
        if update.effective_user.id == ADMIN_ID and aid != ADMIN_ID:
            kb.append([InlineKeyboardButton(f"❌ حذف ادمین {aid}", callback_data=f"del_admin_{aid}")])
    kb.append([InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")])
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="HTML")

async def del_admin_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if update.effective_user.id != ADMIN_ID:
        await q.answer("❌ فقط ادمین اصلی می‌تواند حذف کند!", show_alert=True)
        return
    aid = int(q.data.split("_")[2])
    db_execute("DELETE FROM admins WHERE user_id = %s", (aid,))
    await q.answer(f"✅ ادمین {aid} حذف شد.", show_alert=True)
    await admin_list_admins(update, context)

async def admin_add_admin_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("➕ لطفاً آیدی عددی یا یوزرنیم (با @) شخص مورد نظر را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
    context.user_data['admin_adding'] = True

async def admin_panel_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "admin_back":
        await q.edit_message_text("👑 لطفاً دستور /admin را بزنید تا به منو برگردید.")
    elif q.data == "admin_broadcast":
        await q.edit_message_text("📢 متن پیام همگانی را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_broadcasting'] = True
    elif q.data == "admin_broadcast_delete":
        await delete_last_broadcast(update, context)
    elif q.data == "admin_search":
        await q.edit_message_text("🔍 لطفاً آیدی عددی یا یوزرنیم (با @) کاربر را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_searching'] = True
    elif q.data == "admin_track_order":
        await q.edit_message_text("🔎 لطفاً شماره سفارش (مثلاً 5) را بدون علامت # بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_tracking'] = True
    elif q.data == "admin_wallet_manage":
        await q.edit_message_text("💰 لطفاً آیدی عددی یا یوزرنیم کاربر را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_wallet_searching'] = True
    elif q.data == "admin_ban_user":
        await q.edit_message_text("🚫 لطفاً آیدی عددی یا یوزرنیم کاربر را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_ban_searching'] = True
    elif q.data == "admin_unban_user":
        await q.edit_message_text("✅ لطفاً آیدی عددی یا یوزرنیم کاربر را بفرستید:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]]))
        context.user_data['admin_unban_searching'] = True

async def check_expiry(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.datetime.now().date()
    target = (today + datetime.timedelta(days=3)).strftime("%Y-%m-%d")
    users = db_fetchall("SELECT user_id, plan, expire_date FROM users WHERE status = 'active' AND expire_date = %s", (target,))
    for u in users:
        try:
            await context.bot.send_message(chat_id=u['user_id'],
                text=f"⚠️ <b>یادآوری مهم</b>\n\nاشتراک شما ({u['plan']}) تا ۳ روز دیگر (تاریخ {u['expire_date']}) به پایان می‌رسد.\nبرای جلوگیری از قطعی سرویس، از دکمه «🔄 تمدید اشتراک» استفاده کنید.",
                parse_mode="HTML")
        except Exception as e:
            print(f"Error sending reminder to {u['user_id']}: {e}")

async def reply_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = int(q.data.split("_")[2])
    context.user_data['reply_to_user'] = uid
    await q.edit_message_reply_markup(reply_markup=None)
    await context.bot.send_message(chat_id=update.effective_user.id, text="👇 حالا پاسخ خود را برای کاربر بنویسید:")

async def wallet_manage_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = context.user_data.get('wallet_target_user')
    if not uid:
        await q.answer("❌ خطا! دوباره تلاش کنید.", show_alert=True)
        return
    if q.data == "wallet_zero":
        db_execute("UPDATE users SET balance = 0 WHERE user_id = %s", (uid,))
        await context.bot.send_message(chat_id=update.effective_user.id, text="✅ موجودی کیف پول کاربر صفر شد.")
    elif q.data == "wallet_add":
        context.user_data['wallet_action'] = 'add'
        context.user_data['wallet_amount_user'] = uid
        context.user_data['waiting_for_wallet_amount'] = True
        await context.bot.send_message(chat_id=update.effective_user.id, text="➕ لطفاً مبلغی که می‌خواهید به کیف پول کاربر اضافه شود را بنویسید (به تومان):")
    elif q.data == "wallet_sub":
        context.user_data['wallet_action'] = 'sub'
        context.user_data['wallet_amount_user'] = uid
        context.user_data['waiting_for_wallet_amount'] = True
        await context.bot.send_message(chat_id=update.effective_user.id, text="➖ لطفاً مبلغی که می‌خواهید از کیف پول کاربر کم شود را بنویسید (به تومان):")

async def ban_confirm_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "confirm_ban":
        uid = context.user_data.get('ban_target_user')
        if uid:
            db_execute("UPDATE users SET is_banned = 1 WHERE user_id = %s", (uid,))
            await q.edit_message_text(f"✅ کاربر {uid} با موفقیت بن شد.")
            try:
                await context.bot.send_message(chat_id=uid, text="⛔️ شما از ربات مسدود شده‌اید.")
            except: pass
        context.user_data['ban_target_user'] = None
    elif q.data == "cancel_ban":
        await q.edit_message_text("❌ عملیات بن لغو شد.")
        context.user_data['ban_target_user'] = None

async def open_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("✍️ لطفاً پیام یا سوال خود را بنویسید و بفرستید تا تیم پشتیبانی در اسرع وقت پاسخ دهد:")
    context.user_data['awaiting_support_msg'] = True

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    ud = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user_id,))
    if ud and ud['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return

    if context.user_data.get('awaiting_support_msg'):
        user = update.effective_user
        admin_text = f"🎫 <b>پیام جدید از پشتیبانی!</b>\n\n👤 کاربر: {user.first_name}\n🆔 آیدی: <code>{user.id}</code>\n📝 متن پیام:\n{text}"
        for admin in db_fetchall("SELECT user_id FROM admins"):
            try:
                await context.bot.send_message(chat_id=admin['user_id'], text=admin_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ پاسخ به کاربر", callback_data=f"reply_user_{user.id}")]]), parse_mode="HTML")
            except: pass
        await update.message.reply_text("✅ پیام شما دریافت شد. به زودی پاسخ داده می‌شود.", reply_markup=get_main_keyboard())
        context.user_data['awaiting_support_msg'] = False
        return

    if context.user_data.get('reply_to_user'):
        target = context.user_data['reply_to_user']
        await context.bot.send_message(chat_id=target, text=f"📞 <b>پاسخ پشتیبانی:</b>\n\n{text}", parse_mode="HTML")
        await update.message.reply_text("✅ پاسخ برای کاربر ارسال شد.")
        context.user_data['reply_to_user'] = None
        return

    is_admin = db_fetchone("SELECT user_id FROM admins WHERE user_id = %s", (user_id,)) is not None

    if is_admin and context.user_data.get('awaiting_price'):
        try:
            new_price = int(text.replace(",", ""))
            if new_price < 1000:
                await update.message.reply_text("❌ حداقل قیمت ۱۰۰۰ تومان است.")
                return
            editing = context.user_data.get('editing_price')
            if editing == 'custom_vpn':
                set_setting("custom_vpn_price_per_gb", new_price)
                await update.message.reply_text(f"✅ قیمت هر گیگ VPN دلخواه به {new_price:,} تومان تغییر کرد.")
            elif editing == 'custom_gaming':
                set_setting("custom_gaming_price_per_gb", new_price)
                await update.message.reply_text(f"✅ قیمت هر گیگ گیمینگ دلخواه به {new_price:,} تومان تغییر کرد.")
            else:
                db_execute("UPDATE plans SET price_toman = %s, price_rial = %s WHERE plan_key = %s", (new_price, new_price * 10, editing))
                await update.message.reply_text(f"✅ قیمت پلن به {new_price:,} تومان تغییر کرد.")
            context.user_data['awaiting_price'] = False
            context.user_data['editing_price'] = None
        except:
            await update.message.reply_text("❌ لطفاً فقط عدد وارد کنید.")
        return

    if context.user_data.get('buy_step') == 'waiting_for_custom_gb':
        try:
            gb = int(text.replace(",", "").strip())
            min_gb = int(get_setting("custom_min_gb", "150"))
            if gb < min_gb:
                await update.message.reply_text(f"❌ حداقل باید بالای {min_gb} گیگ خرید کنید. لطفاً دوباره عدد بزنید:")
                return
            plan_type = context.user_data.get('custom_type', 'vpn')
            ppg = int(get_setting("custom_gaming_price_per_gb" if plan_type == "gaming" else "custom_vpn_price_per_gb", "4500" if plan_type == "gaming" else "3000"))
            days = int(get_setting("custom_days", "30"))
            total = gb * ppg
            context.user_data['selected_plan'] = {
                "name": f"{'🎮 گیمینگ' if plan_type == 'gaming' else 'VPN'} دلخواه {gb} گیگ - {days} روزه",
                "days": days, "price_toman": total, "price_rial": total * 10,
                "plan_type": plan_type, "custom_gb": gb
            }
            context.user_data['buy_step'] = 'username'
            await update.message.reply_text(
                f"✅ <b>حجم انتخابی: {gb} گیگ</b>\n"
                f"💰 مبلغ: <code>{total:,} تومان</code>\n\n"
                f"نام کاربری اشتراک خود را انتخاب کنید:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🎲 ساخت خودکار نام کاربری", callback_data="auto_username")],
                    [InlineKeyboardButton("✍️ وارد کردن نام کاربری دلخواه", callback_data="manual_username")],
                    [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
                ]), parse_mode="HTML")
        except:
            await update.message.reply_text("❌ لطفاً فقط عدد وارد کنید (مثلاً 200).")
        return

    if context.user_data.get('buy_step') == 'waiting_for_username':
        username = text.strip()
        if len(username) < 3 or " " in username:
            await update.message.reply_text("❌ نامعتبر است. حداقل 3 کاراکتر بدون فاصله:")
            return
        context.user_data['username'] = username
        context.user_data['buy_step'] = 'invoice_shown'
        await show_invoice(update, context)
        return

    if is_admin and context.user_data.get('waiting_for_admin_code'):
        custom_code = text.strip()
        if not custom_code:
            await update.message.reply_text("❌ کد سفارش نمی‌تواند خالی باشد. دوباره وارد کنید:")
            return
        context.user_data['admin_order_code'] = custom_code
        context.user_data['waiting_for_admin_code'] = False
        await update.message.reply_text("✅ کد سفارش ذخیره شد.\n\n👇 حالا عکس QR را با کپشن (لینک کانفیگ) بفرستید:")
        return

    if is_admin and context.user_data.get('target_user'):
        target = context.user_data['target_user']
        username = context.user_data.get('target_username')
        plan_name = context.user_data.get('target_plan')
        plan_days = context.user_data.get('target_days', 30)
        order_id = context.user_data.get('order_id')
        custom_code = context.user_data.get('admin_order_code', '')
        expire_date = (datetime.datetime.now() + datetime.timedelta(days=plan_days)).strftime("%Y-%m-%d")
        await context.bot.send_message(chat_id=target,
            text=f"🎉 <b>اشتراک شما فعال شد!</b>\n\n📦 <b>پلن:</b> {plan_name}\n📅 <b>تاریخ انقضا:</b> {expire_date}\n\n🔗 <b>کانفیگ:</b>\n<code>{text}</code>\n\n🔖 کد سفارش: {custom_code}",
            parse_mode="HTML")
        db_execute("UPDATE users SET username = %s, plan = %s, config = %s, status = %s, expire_date = %s WHERE user_id = %s",
                   (username, plan_name, text, 'active', expire_date, target))
        if order_id:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (order_id,))
        await update.message.reply_text("✅ کانفیگ ارسال شد.")
        context.user_data['target_user'] = None
        context.user_data['target_username'] = None
        context.user_data['target_plan'] = None
        context.user_data['target_days'] = None
        context.user_data['order_id'] = None
        context.user_data['admin_order_code'] = None
        return

    if is_admin and context.user_data.get('waiting_for_reason'):
        ru = context.user_data['reject_user']
        ro = context.user_data.get('reject_order_id')
        await context.bot.send_message(chat_id=ru, text=f"❌ <b>درخواست شما رد شد.</b>\n\nدلیل: {text}", parse_mode="HTML")
        await update.message.reply_text("✅ دلیل رد برای کاربر ارسال شد.")
        if ro:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (ro,))
        context.user_data['waiting_for_reason'] = False
        context.user_data['reject_user'] = None
        context.user_data['reject_order_id'] = None
        return

    if context.user_data.get('buy_step') == 'waiting_for_charge_amount':
        try:
            amount = int(text.replace(",", ""))
            if amount < 1000:
                await update.message.reply_text("❌ حداقل مبلغ شارژ ۱۰۰۰ تومان است.")
                return
            context.user_data['charge_amount'] = amount
            context.user_data['buy_step'] = 'wallet_receipt'
            payment_text = f"💰 <b>درخواست شارژ کیف پول</b>\n\nمبلغ: <code>{amount:,} تومان</code> (معادل {amount*10:,} ریال)\n\n💳 <b>کارت:</b>\n<code>{CARD_NUMBER}</code>\n👤 {CARD_NAME}\n\n⚠️ عکس رسید را بفرستید."
            await update.message.reply_text(payment_text, parse_mode="HTML")
        except:
            await update.message.reply_text("❌ لطفاً فقط عدد وارد کنید (مثلاً 50000).")
        return

    if is_admin and context.user_data.get('waiting_for_wallet_amount'):
        try:
            amount = int(text.replace(",", ""))
            target_uid = context.user_data['wallet_amount_user']
            action = context.user_data['wallet_action']
            if action == 'add':
                db_execute("UPDATE users SET balance = balance + %s WHERE user_id = %s", (amount, target_uid))
                await update.message.reply_text(f"✅ مبلغ {amount:,} تومان به کیف پول کاربر اضافه شد.")
            elif action == 'sub':
                db_execute("UPDATE users SET balance = balance - %s WHERE user_id = %s", (amount, target_uid))
                await update.message.reply_text(f"✅ مبلغ {amount:,} تومان از کیف پول کاربر کم شد.")
            context.user_data['wallet_action'] = None
            context.user_data['wallet_amount_user'] = None
            context.user_data['waiting_for_wallet_amount'] = False
        except:
            await update.message.reply_text("❌ لطفاً فقط عدد وارد کنید (مثلاً 50000).")
        return

    if is_admin and context.user_data.get('admin_adding'):
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ فقط ادمین اصلی می‌تواند ادمین اضافه کند.")
            context.user_data['admin_adding'] = False
            return
        try:
            v = text.strip()
            if v.startswith("@"):
                r = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (v.replace("@", ""),))
                if not r:
                    await update.message.reply_text("❌ کاربر پیدا نشد.")
                    context.user_data['admin_adding'] = False
                    return
                new_admin = r['user_id']
            else:
                new_admin = int(v)
            db_execute("INSERT INTO admins (user_id) VALUES (%s) ON CONFLICT (user_id) DO NOTHING", (new_admin,))
            await update.message.reply_text(f"✅ کاربر {new_admin} ادمین شد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.user_data['admin_adding'] = False
        return

    if is_admin and context.user_data.get('admin_searching'):
        try:
            v = text.strip()
            ud = db_fetchone("SELECT * FROM users WHERE tg_username = %s", (v.replace("@", ""),)) if v.startswith("@") else db_fetchone("SELECT * FROM users WHERE user_id = %s", (int(v),))
            if ud:
                await update.message.reply_text(
                    f"👤 <b>اطلاعات کاربر:</b>\nآیدی: {ud['user_id']}\nیوزرنیم: @{ud['tg_username'] if ud['tg_username'] else 'ندارد'}\nنام کاربری سرویس: {ud['username']}\nپلن: {ud['plan']}\nوضعیت: {ud['status']}\nموجودی: {ud['balance']:,} تومان",
                    parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.user_data['admin_searching'] = False
        return

    if is_admin and context.user_data.get('admin_tracking'):
        try:
            oid = int(text.strip())
            o = db_fetchone("SELECT * FROM pending_orders WHERE id = %s", (oid,))
            if o:
                ui = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (o['user_id'],))
                tgu = ui['tg_username'] if ui else 'ندارد'
                msg = (f"🔎 <b>جزئیات سفارش #{o['id']}</b>\n\n👤 <b>کاربر:</b>\n▪️ یوزرنیم: @{tgu}\n▪️ آیدی: <code>{o['user_id']}</code>\n\n"
                       f"🧾 <b>سفارش:</b>\n▪️ پلن: {o['plan_name']}\n▪️ نام کاربری سرویس: <code>{o['service_username']}</code>\n▪️ وضعیت: {o['status']}\n")
                if o['receipt_photo_id']:
                    await context.bot.send_photo(chat_id=update.effective_user.id, photo=o['receipt_photo_id'], caption=msg, parse_mode="HTML")
                else:
                    await update.message.reply_text(msg, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ سفارشی با این شماره پیدا نشد.")
        except:
            await update.message.reply_text("❌ شماره سفارش نامعتبر است.")
        context.user_data['admin_tracking'] = False
        return

    if is_admin and context.user_data.get('admin_wallet_searching'):
        try:
            v = text.strip()
            ud = db_fetchone("SELECT user_id, tg_username, balance FROM users WHERE tg_username = %s", (v.replace("@", ""),)) if v.startswith("@") else db_fetchone("SELECT user_id, tg_username, balance FROM users WHERE user_id = %s", (int(v),))
            if ud:
                context.user_data['wallet_target_user'] = ud['user_id']
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ افزایش موجودی", callback_data="wallet_add")],
                    [InlineKeyboardButton("➖ کاهش موجودی", callback_data="wallet_sub")],
                    [InlineKeyboardButton("0️⃣ صفر کردن موجودی", callback_data="wallet_zero")],
                    [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")]])
                await update.message.reply_text(
                    f"👤 <b>مدیریت کیف پول</b>\n\n▪️ یوزرنیم: @{ud['tg_username'] if ud['tg_username'] else 'ندارد'}\n▪️ آیدی: <code>{ud['user_id']}</code>\n💰 موجودی: <code>{ud['balance']:,} تومان</code>\n\n👇 چه عملیاتی؟",
                    reply_markup=kb, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.user_data['admin_wallet_searching'] = False
        return

    if is_admin and context.user_data.get('admin_ban_searching'):
        try:
            v = text.strip()
            ud = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (v.replace("@", ""),)) if v.startswith("@") else db_fetchone("SELECT user_id FROM users WHERE user_id = %s", (int(v),))
            if ud:
                context.user_data['ban_target_user'] = ud['user_id']
                kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ بله، بن کن", callback_data="confirm_ban")], [InlineKeyboardButton("❌ خیر، انصراف", callback_data="cancel_ban")]])
                await update.message.reply_text(f"❓ آیا از بن کردن کاربر <code>{ud['user_id']}</code> اطمینان دارید؟", reply_markup=kb, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.user_data['admin_ban_searching'] = False
        return

    if is_admin and context.user_data.get('admin_unban_searching'):
        try:
            v = text.strip()
            ud = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (v.replace("@", ""),)) if v.startswith("@") else db_fetchone("SELECT user_id FROM users WHERE user_id = %s", (int(v),))
            if ud:
                db_execute("UPDATE users SET is_banned = 0 WHERE user_id = %s", (ud['user_id'],))
                await update.message.reply_text(f"✅ کاربر {ud['user_id']} آنبن شد.")
                try:
                    await context.bot.send_message(chat_id=ud['user_id'], text="✅ شما از حالت مسدودیت خارج شدید.")
                except: pass
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.user_data['admin_unban_searching'] = False
        return

    if is_admin and context.user_data.get('admin_broadcasting'):
        users = db_fetchall("SELECT user_id FROM users")
        count = 0
        sent_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for u in users:
            try:
                msg = await context.bot.send_message(chat_id=u['user_id'], text=text)
                db_execute("INSERT INTO broadcast_logs (message_id, user_id, sent_at) VALUES (%s,%s,%s)",
                           (msg.message_id, u['user_id'], sent_at))
                count += 1
            except: pass
        await update.message.reply_text(f"✅ پیام همگانی به {count} نفر ارسال شد.")
        context.user_data['admin_broadcasting'] = False
        return

    if text in ["🔙 بازگشت به مرحله قبل", "🏠 بازگشت به منوی اصلی"]:
        context.user_data.clear()
        await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")
        return

    await handle_main_buttons(update, context)

async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data.startswith("charge_approve_"):
        oid = int(q.data.split("_")[2])
        o = db_fetchone("SELECT user_id, charge_amount FROM pending_orders WHERE id = %s", (oid,))
        if o:
            db_execute("UPDATE users SET balance = COALESCE(balance,0) + %s WHERE user_id = %s", (o['charge_amount'], o['user_id']))
            await safe_edit_message(q, f"✅ شارژ {o['charge_amount']:,} تومان تایید شد.")
            try:
                await context.bot.send_message(chat_id=o['user_id'], text=f"🎉 <b>کیف پول شما شارژ شد!</b>\n\nمبلغ {o['charge_amount']:,} تومان اضافه شد.", parse_mode="HTML")
            except: pass
        db_execute("DELETE FROM pending_orders WHERE id = %s", (oid,))
    elif q.data.startswith("approve_order_"):
        oid = int(q.data.split("_")[2])
        o = db_fetchone("SELECT user_id, service_username, plan_name, plan_days FROM pending_orders WHERE id = %s", (oid,))
        if o:
            await safe_edit_message(q, "✅ تایید شد.")
            context.user_data['target_user'] = o['user_id']
            context.user_data['target_username'] = o['service_username']
            context.user_data['target_plan'] = o['plan_name']
            context.user_data['target_days'] = o['plan_days']
            context.user_data['order_id'] = oid
            context.user_data['waiting_for_admin_code'] = True
            await context.bot.send_message(chat_id=update.effective_user.id, text="🔖 لطفاً کد سفارش (کدی که به مشتری می‌دهید) را بفرستید:")
    elif q.data.startswith("reject_order_"):
        oid = int(q.data.split("_")[2])
        o = db_fetchone("SELECT user_id FROM pending_orders WHERE id = %s", (oid,))
        if o:
            context.user_data['reject_user'] = o['user_id']
            context.user_data['reject_order_id'] = oid
            context.user_data['waiting_for_reason'] = True
            await safe_edit_message(q, "❌ لطفاً دلیل رد کردن را بنویسید:")
            await context.bot.send_message(chat_id=update.effective_user.id, text="👇 دلیل رد را بنویسید:")

async def admin_panel_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "admin_price_menu":
        await admin_price_menu(update, context)
    elif q.data == "price_panel_vpn":
        await price_panel(update, context, "vpn")
    elif q.data == "price_panel_gaming":
        await price_panel(update, context, "gaming")
    else:
        await admin_panel_actions(update, context)

async def custom_gb_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "custom_gaming_start":
        await custom_gb_start(update, context, "gaming")
    elif q.data == "custom_vpn_start":
        await custom_gb_start(update, context, "vpn")

async def price_edit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await admin_edit_price(update, context)

app_flask = Flask(__name__)
@app_flask.route('/')
def health_check():
    return "Bot is running!", 200
def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app_flask.run(host='0.0.0.0', port=port)
threading.Thread(target=run_flask, daemon=True).start()

def main():
    proxied_request = HTTPXRequest(proxy=PROXY_URL) if PROXY_URL else HTTPXRequest()
    app = ApplicationBuilder().token(TOKEN).request(proxied_request).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))

    app.add_handler(CallbackQueryHandler(wallet_manage_action, pattern="^wallet_(add|sub|zero)$"))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^(approve_order_|reject_order_|charge_approve_)"))
    app.add_handler(CallbackQueryHandler(del_admin_button, pattern="^del_admin_"))
    app.add_handler(CallbackQueryHandler(admin_list_admins, pattern="^admin_list_admins$"))
    app.add_handler(CallbackQueryHandler(admin_add_admin_prompt, pattern="^admin_add_admin$"))
    app.add_handler(CallbackQueryHandler(admin_panel_router, pattern="^(admin_|price_panel_)"))
    app.add_handler(CallbackQueryHandler(price_edit_callback, pattern="^editprice_"))
    app.add_handler(CallbackQueryHandler(reply_ticket_callback, pattern="^reply_user_"))
    app.add_handler(CallbackQueryHandler(invoice_action, pattern="^invoice_"))
    app.add_handler(CallbackQueryHandler(ban_confirm_action, pattern="^(confirm_ban|cancel_ban)$"))
    app.add_handler(CallbackQueryHandler(open_ticket_callback, pattern="^open_ticket$"))
    app.add_handler(CallbackQueryHandler(custom_gb_callback, pattern="^custom_(gaming|vpn)_start$"))
    app.add_handler(CallbackQueryHandler(buy_type_selected, pattern="^buy_(vpn|gaming)_menu$"))
    app.add_handler(CallbackQueryHandler(plan_selected, pattern="^(plan_|renew_|game_)"))
    app.add_handler(CallbackQueryHandler(handle_username, pattern="^(auto_username|manual_username|wallet_back)$"))
    app.add_handler(CallbackQueryHandler(wallet_callbacks, pattern="^wallet_"))
    app.add_handler(CallbackQueryHandler(payment_method_selected, pattern="^pay_"))

    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, handle_receipt))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.job_queue.run_repeating(check_expiry, interval=21600, first=10)
    print("بات با موفقیت روشن شد!")
    app.run_polling()

if __name__ == '__main__':
    main()
