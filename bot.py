from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
import random
import string
import datetime
import threading
from flask import Flask
import os
import psycopg2
import psycopg2.extras
from psycopg2 import pool

# ==========================================
TOKEN = "9090596342:AAEMZ0Dzw1voSoWSTrK71-xSBN0mLwbY-Vc" 
ADMIN_ID = 7103700512  
# ==========================================

CARD_NUMBER = "6219861884800672"
CARD_NAME = "عباس علی پور"
SUPPORT_ID = "@Vexora_Support_1" 
PROXY_URL = None 

# --- تنظیمات دیتابیس ابری (PostgreSQL) ---
DATABASE_URL = "postgresql://vexora_bd_user:ukMNYh6FyXJ5c4cD02UuwB849yws8oaT@dpg-dcal1cu7bikc73csapug-a.frankfurt-postgres.render.com/vexora_bd"

# --- ساخت Connection Pool برای سرعت بالا ---
db_pool = psycopg2.pool.SimpleConnectionPool(1, 10, DATABASE_URL)

def db_execute(query, params=()):
    conn = db_pool.getconn()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        cursor.close()
    finally:
        db_pool.putconn(conn)

def db_fetchone(query, params=()):
    conn = db_pool.getconn()
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        return result
    finally:
        db_pool.putconn(conn)

def db_fetchall(query, params=()):
    conn = db_pool.getconn()
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute(query, params)
        result = cursor.fetchall()
        cursor.close()
        return result
    finally:
        db_pool.putconn(conn)

# --- ساخت جداول ---
conn = db_pool.getconn()
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id BIGINT PRIMARY KEY,
        tg_username TEXT,
        username TEXT,
        plan TEXT,
        config TEXT,
        status TEXT,
        balance INTEGER DEFAULT 0,
        expire_date TEXT,
        is_banned INTEGER DEFAULT 0
    )
''')
cursor.execute('''CREATE TABLE IF NOT EXISTS admins (user_id BIGINT PRIMARY KEY)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, user_id BIGINT, amount INTEGER, plan_name TEXT, date TEXT)''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS pending_orders (
        id SERIAL PRIMARY KEY,
        user_id BIGINT,
        service_username TEXT,
        plan_name TEXT,
        plan_days INTEGER,
        type TEXT,
        charge_amount INTEGER DEFAULT 0,
        receipt_photo_id TEXT,
        status TEXT DEFAULT 'pending'
    )
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS admin_logs (
        id SERIAL PRIMARY KEY,
        admin_id BIGINT,
        action TEXT,
        order_id INTEGER,
        user_id BIGINT,
        details TEXT,
        date TEXT
    )
''')
conn.commit()
cursor.execute("UPDATE users SET balance = 0 WHERE balance IS NULL")
conn.commit()
cursor.execute("INSERT INTO admins (user_id) VALUES (%s) ON CONFLICT (user_id) DO NOTHING", (ADMIN_ID,))
conn.commit()
cursor.close()
db_pool.putconn(conn)

PLANS = {
    "plan_10": {"name": "10 گیگ - 30 روزه", "days": 30, "price_toman": 65000, "price_rial": 650000},
    "plan_20": {"name": "20 گیگ - 30 روزه", "days": 30, "price_toman": 90000, "price_rial": 900000},
    "plan_30": {"name": "30 گیگ - 30 روزه", "days": 30, "price_toman": 110000, "price_rial": 1100000},
    "plan_50": {"name": "50 گیگ - 30 روزه", "days": 30, "price_toman": 155000, "price_rial": 1550000},
    "plan_100": {"name": "100 گیگ - 60 روزه", "days": 60, "price_toman": 250000, "price_rial": 2500000}
}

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
    keyboard = [
        ["🛒 خرید اشتراک", "🔄 تمدید اشتراک"],
        ["👤 پنل کاربری", "💳 کیف پول"],
        ["📚 راهنمای اتصال", "📞 ارتباط با پشتیبانی"],
        ["🔙 بازگشت به منو"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_buy_keyboard():
    return ReplyKeyboardMarkup([["🔙 بازگشت به مرحله قبل", "🏠 بازگشت به منوی اصلی"]], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    user = update.effective_user
    user_data = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user.id,))
    if user_data and user_data['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return
    # آپدیت یوزرنیم جدید در صورت تغییر
    db_execute("""
        INSERT INTO users (user_id, tg_username, balance) 
        VALUES (%s, %s, 0) 
        ON CONFLICT (user_id) 
        DO UPDATE SET tg_username = EXCLUDED.tg_username
    """, (user.id, user.username))
    await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")

async def handle_main_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    user_data = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user_id,))
    if user_data and user_data['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return
    
    if text == "🔙 بازگشت به منو":
        context.user_data.clear()
        await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")
    
    elif text == "📞 ارتباط با پشتیبانی":
        keyboard = [[InlineKeyboardButton("📬 ارتباط با پشتیبانی (تیکت)", callback_data="open_ticket")]]
        await update.message.reply_text(FAQ_MESSAGE, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        
    elif text == "📚 راهنمای اتصال":
        guide_text = (
            "📚 <b>راهنمای جامع اتصال به سرویس Vexora</b>\n\n"
            "📱 <b>1. اندروید:</b> v2rayNG\n"
            "1. لینک ساب را کپی کنید.\n"
            "2. از منوی بالا سمت چپ، Subscription group settings را بزنید.\n"
            "3. روی + بزنید و لینک را پیست کنید.\n"
            "4. از منوی اصلی، Update subscription را بزنید.\n\n"
            "🍏 <b>2. آیفون:</b> V2Box\n"
            "1. لینک ساب را کپی کنید.\n"
            "2. در تب Config روی + بزنید و Add Subscription را انتخاب کنید.\n\n"
            "💻 <b>3. ویندوز:</b> v2rayN\n"
            "1. لینک ساب را کپی کنید.\n"
            "2. از منوی Subscriptions، Subscribe settings را بزنید و لینک را اضافه کنید."
        )
        await update.message.reply_text(guide_text, parse_mode="HTML")
    
    elif text == "👤 پنل کاربری":
        user_info = db_fetchone("SELECT username, plan, status, balance, expire_date FROM users WHERE user_id = %s", (user_id,))
        if user_info and user_info['status'] == 'active':
            expire_str = user_info['expire_date'] if user_info['expire_date'] else "نامشخص"
            panel_text = (
                f"👤 <b>پنل کاربری شما:</b>\n\n"
                f"▪️ نام کاربری: <code>{user_info['username']}</code>\n"
                f"▪️ پلن فعال: {user_info['plan']}\n"
                f"▪️ تاریخ انقضا: {expire_str}\n"
                f"▪️ وضعیت: ✅ فعال\n"
                f"💰 موجودی کیف پول: <code>{user_info['balance']:,} تومان</code>"
            )
        else:
            panel_text = "👤 شما در حال حاضر هیچ اشتراک فعالی ندارید."
        await update.message.reply_text(panel_text, parse_mode="HTML")

    elif text == "💳 کیف پول":
        result = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
        balance = result['balance'] if result and result['balance'] is not None else 0
        keyboard = [
            [InlineKeyboardButton("➕ افزایش موجودی", callback_data="wallet_charge")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
        ]
        await update.message.reply_text(f"💳 <b>کیف پول شما</b>\n\nموجودی: <code>{balance:,} تومان</code>", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

    elif text == "🔄 تمدید اشتراک":
        active_subs = db_fetchall("SELECT username, plan, expire_date FROM users WHERE user_id = %s AND status = 'active'", (user_id,))
        if not active_subs:
            await update.message.reply_text("⚠️ شما در حال حاضر هیچ اشتراک فعالی برای تمدید ندارید.")
            return
        keyboard = []
        for sub in active_subs:
            keyboard.append([InlineKeyboardButton(f"🔄 {sub['plan']} (انقضا: {sub['expire_date']})", callback_data=f"renew_{sub['plan']}")])
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")])
        await update.message.reply_text("🔄 <b>کدام اشتراک را می‌خواهید تمدید کنید؟</b>", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    
    elif text == "🛒 خرید اشتراک":
        context.user_data['buy_step'] = 'plans'
        keyboard = []
        for key, plan in PLANS.items():
            keyboard.append([InlineKeyboardButton(f"{plan['name']} | {plan['price_toman']:,} تومان", callback_data=key)])
        await update.message.reply_text("لطفاً یکی از پلن‌های زیر را انتخاب کنید:", reply_markup=get_buy_keyboard())
        await update.message.reply_text("👇", reply_markup=InlineKeyboardMarkup(keyboard))

async def plan_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    is_renew = data.startswith("renew_")
    selected_plan = None
    if is_renew:
        plan_name = data.replace("renew_", "")
        for k, v in PLANS.items():
            if v['name'] == plan_name:
                selected_plan = v
                break
    else:
        selected_plan = PLANS.get(data)
    if not selected_plan:
        await query.edit_message_text("❌ خطا در پیدا کردن پلن.")
        return
    context.user_data['selected_plan'] = selected_plan
    context.user_data['buy_step'] = 'username'
    if is_renew:
        await ask_payment_method(update, context)
    else:
        keyboard = [
            [InlineKeyboardButton("🎲 ساخت خودکار نام کاربری", callback_data="auto_username")],
            [InlineKeyboardButton("✍️ وارد کردن نام کاربری دلخواه", callback_data="manual_username")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
        ]
        await query.edit_message_text(f"شما پلن <b>{selected_plan['name']}</b> را انتخاب کردید.\n\nنام کاربری اشتراک خود را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def handle_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "wallet_back":
        await start(update, context)
    elif query.data == "auto_username":
        base_name = update.effective_user.username or "vexora_user"
        random_suffix = ''.join(random.choices(string.digits, k=3))
        context.user_data['username'] = f"{base_name}_{random_suffix}"
        await show_invoice(update, context)
    elif query.data == "manual_username":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]]
        await query.edit_message_text("✍️ لطفاً نام کاربری دلخواه خود را (به انگلیسی) تایپ و ارسال کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.user_data['buy_step'] = 'waiting_for_username'

async def show_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    plan = context.user_data.get('selected_plan')
    username = context.user_data.get('username', 'نامشخص')
    if not plan:
        await update.callback_query.edit_message_text("❌ خطا: لطفاً دوباره تلاش کنید.")
        return
    order_id = random.randint(10000, 99999)
    context.user_data['order_id'] = order_id
    invoice_text = (
        f"🧾 <b>فاکتور سفارش شما (پیش‌فاکتور)</b>\n\n"
        f"▪️ <b>شماره سفارش:</b> <code>#{order_id}</code>\n"
        f"▪️ <b>نام اشتراک:</b> {plan['name']}\n"
        f"▪️ <b>نام کاربری سرویس:</b> <code>{username}</code>\n\n"
        f"💰 <b>مبلغ قابل پرداخت:</b>\n"
        f"<code>{plan['price_toman']:,} تومان</code> (معادل {plan['price_rial']:,} ریال)\n\n"
        f"⚠️ آیا این سفارش را تایید می‌کنید؟"
    )
    keyboard = [
        [InlineKeyboardButton("✅ تایید و ادامه", callback_data="invoice_confirm")],
        [InlineKeyboardButton("❌ انصراف", callback_data="invoice_cancel")]
    ]
    await update.callback_query.edit_message_text(invoice_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def invoice_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "invoice_confirm":
        await ask_payment_method(update, context)
    elif query.data == "invoice_cancel":
        context.user_data.clear()
        await query.edit_message_text("❌ سفارش لغو شد. برای شروع دوباره /start بزنید.")

async def ask_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    user_id = update.effective_user.id
    plan = context.user_data['selected_plan']
    result = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
    balance = result['balance'] if result and result['balance'] is not None else 0
    if balance > 0:
        text = f"💰 شما <code>{balance:,} تومان</code> در کیف پول دارید.\nمبلغ: <code>{plan['price_toman']:,} تومان</code>\n\nچگونه پرداخت کنید؟"
        keyboard = [
            [InlineKeyboardButton("💳 پرداخت از کیف پول", callback_data="pay_wallet")],
            [InlineKeyboardButton("🏦 کارت به کارت", callback_data="pay_card")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
        ]
        if is_message:
            await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        else:
            await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    else:
        await process_card_payment(update, context, is_message)

async def payment_method_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "pay_wallet":
        user_id = update.effective_user.id
        plan = context.user_data['selected_plan']
        username = context.user_data.get('username', 'تمدید')
        result = db_fetchone("SELECT balance FROM users WHERE user_id = %s", (user_id,))
        balance = result['balance'] if result and result['balance'] is not None else 0
        if balance >= plan['price_toman']:
            new_balance = balance - plan['price_toman']
            db_execute("UPDATE users SET balance = %s WHERE user_id = %s", (new_balance, user_id))
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            db_execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (%s, %s, %s, %s)", (user_id, plan['price_toman'], plan['name'], now))
            conn = db_pool.getconn()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO pending_orders (user_id, service_username, plan_name, plan_days, type) VALUES (%s, %s, %s, %s, %s) RETURNING id", 
                          (user_id, username, plan['name'], plan['days'], 'buy'))
            order_id = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            db_pool.putconn(conn)
            user_info = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (user_id,))
            tg_username = user_info['tg_username'] if user_info else 'ندارد'
            admin_text = (
                f"🔔 <b>سفارش جدید (کیف پول)!</b>\n\n"
                f"👤 <b>اطلاعات کاربر:</b>\n"
                f"▪️ نام: {update.effective_user.first_name}\n"
                f"▪️ یوزرنیم: @{tg_username}\n"
                f"▪️ آیدی: <code>{user_id}</code>\n\n"
                f"🧾 <b>جزئیات سفارش:</b>\n"
                f"▪️ شماره سفارش: <code>#{order_id}</code>\n"
                f"▪️ پلن: {plan['name']}\n"
                f"▪️ نام کاربری سرویس: <code>{username}</code>\n"
                f"▪️ مبلغ: {plan['price_toman']:,} تومان (از کیف پول)"
            )
            admins = db_fetchall("SELECT user_id FROM admins")
            for admin in admins:
                try:
                    await context.bot.send_message(
                        chat_id=admin['user_id'], 
                        text=admin_text, 
                        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید و ارسال کانفیگ", callback_data=f"approve_order_{order_id}")]]), 
                        parse_mode="HTML"
                    )
                except Exception as e:
                    print(f"Error: {e}")
            await query.edit_message_text("✅ پرداخت انجام شد. منتظر تایید ادمین باشید.")
        else:
            await query.edit_message_text("❌ موجودی کافی نیست.")
    elif query.data == "pay_card":
        await process_card_payment(update, context)

async def process_card_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    plan = context.user_data['selected_plan']
    username = context.user_data.get('username', 'تمدید')
    context.user_data['buy_step'] = 'payment'
    payment_text = f"📝 <b>سفارش:</b>\n▪️ پلن: {plan['name']}\n▪️ نام کاربری: <code>{username}</code>\n▪️ مبلغ: <code>{plan['price_toman']:,} تومان</code> (معادل {plan['price_rial']:,} ریال)\n\n💳 <b>کارت:</b>\n<code>{CARD_NUMBER}</code>\n👤 {CARD_NAME}\n\n⚠️ عکس رسید را بفرستید."
    if is_message:
        await update.message.reply_text(payment_text, parse_mode="HTML")
    else:
        await update.callback_query.edit_message_text(payment_text, parse_mode="HTML")

async def wallet_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "wallet_charge":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]]
        await query.edit_message_text("💰 لطفاً مبلغ شارژ (به تومان) را بنویسید و بفرستید:\nمثلاً: <code>50000</code>", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        context.user_data['buy_step'] = 'waiting_for_charge_amount'
    elif query.data == "wallet_back":
        await start(update, context)

# --- تابع اصلاح‌شده handle_receipt ---
async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    step = context.user_data.get('buy_step')
    user = update.effective_user
    
    # 🔴 اولویت اول: اگر ادمین در حال ارسال کانفیگ (عکس QR) برای کاربره
    if user.id == ADMIN_ID and context.bot_data.get('target_user'):
        target_user = context.bot_data['target_user']
        plan_name = context.bot_data.get('target_plan')
        plan_days = context.bot_data.get('target_days', 30)
        order_id = context.bot_data.get('order_id')
        
        photo_file_id = update.message.photo[-1].file_id
        caption = update.message.caption  # لینک کانفیگ که ادمین توی کپشن نوشته
        expire_date = (datetime.datetime.now() + datetime.timedelta(days=plan_days)).strftime("%Y-%m-%d")
        
        # ارسال عکس + کپشن برای کاربر
        await context.bot.send_photo(
            chat_id=target_user,
            photo=photo_file_id,
            caption=f"🎉 <b>اشتراک شما فعال شد!</b>\n\n{caption if caption else 'کانفیگ شما (اسکن کنید)'}\n\nتاریخ انقضا: {expire_date}",
            parse_mode="HTML"
        )
        
        # ذخیره در دیتابیس
        db_execute("UPDATE users SET username = %s, plan = %s, config = %s, status = %s, expire_date = %s WHERE user_id = %s", 
                   (context.bot_data.get('target_username'), plan_name, caption, 'active', expire_date, target_user))
        
        if order_id:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (order_id,))
        
        await update.message.reply_text("✅ کانفیگ (عکس + کپشن) برای کاربر ارسال شد.")
        
        # پاک کردن حافظه
        context.bot_data['target_user'] = None
        context.bot_data['target_username'] = None
        context.bot_data['target_plan'] = None
        context.bot_data['target_days'] = None
        context.bot_data['order_id'] = None
        return
    
    # 🔴 حالت دوم: پردازش رسیدهای عادی (شارژ یا خرید)
    if step in ['payment', 'wallet_receipt'] and update.message.photo:
        photo_file_id = update.message.photo[-1].file_id
        if step == 'wallet_receipt':
            charge_amount = context.user_data.get('charge_amount', 0)
            conn = db_pool.getconn()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO pending_orders (user_id, type, charge_amount, receipt_photo_id) VALUES (%s, %s, %s, %s) RETURNING id", (user.id, 'charge', charge_amount, photo_file_id))
            order_id = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            db_pool.putconn(conn)
            admin_text = f"🔔 <b>درخواست شارژ!</b>\n\n👤 {user.first_name}\n🆔 <code>{user.id}</code>\n💰 مبلغ: <code>{charge_amount:,} تومان</code>"
            admin_keyboard = [
                [InlineKeyboardButton("✅ تایید شارژ", callback_data=f"charge_approve_{order_id}")],
                [InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_order_{order_id}")]
            ]
        else:
            plan = context.user_data['selected_plan']
            username = context.user_data.get('username', 'تمدید')
            conn = db_pool.getconn()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO pending_orders (user_id, service_username, plan_name, plan_days, type, receipt_photo_id) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id", 
                          (user.id, username, plan['name'], plan['days'], 'buy', photo_file_id))
            order_id = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            db_pool.putconn(conn)
            user_info = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (user.id,))
            tg_username = user_info['tg_username'] if user_info else 'ندارد'
            admin_text = (
                f"🔔 <b>سفارش جدید / رسید پرداخت</b>\n\n"
                f"👤 <b>اطلاعات خریدار:</b>\n"
                f"▪️ نام: {user.first_name}\n"
                f"▪️ یوزرنیم: @{tg_username}\n"
                f"▪️ آیدی عددی: <code>{user.id}</code>\n\n"
                f"🧾 <b>جزئیات سفارش:</b>\n"
                f"▪️ شماره سفارش: <code>#{order_id}</code>\n"
                f"▪️ پلن: {plan['name']}\n"
                f"▪️ نام کاربری سرویس: <code>{username}</code>\n"
                f"▪️ مبلغ: {plan['price_toman']:,} تومان"
            )
            admin_keyboard = [
                [InlineKeyboardButton("✅ تایید شد", callback_data=f"approve_order_{order_id}")],
                [InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_order_{order_id}")]
            ]
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            db_execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (%s, %s, %s, %s)", (user.id, plan['price_toman'], plan['name'], now))
        admins = db_fetchall("SELECT user_id FROM admins")
        for admin in admins:
            try:
                await context.bot.send_photo(chat_id=admin['user_id'], photo=photo_file_id, caption=admin_text, reply_markup=InlineKeyboardMarkup(admin_keyboard), parse_mode="HTML")
            except Exception as e:
                print(f"Error sending photo to admin {admin['user_id']}: {e}")
        await update.message.reply_text(
            "✅ <b>رسید شما با موفقیت دریافت شد.</b>\n\n"
            "📤 رسید پرداخت شما جهت بررسی و تایید به تیم مدیریت Vexora ارسال گردید.\n"
            "⏳ لطفاً کمی صبور باشید، به محض تایید، اشتراک شما فعال و کانفیگ برای شما ارسال خواهد شد.\n\n"
            "🚀 <b>Vexora | سرعت، امنیت، آزادی</b>\n"
            "🌐 @VexoraVPN_24Bot",
            parse_mode="HTML", reply_markup=get_main_keyboard()
        )
        context.user_data['buy_step'] = 'none'

async def safe_edit_message(query, text, parse_mode="HTML"):
    try:
        await query.edit_message_text(text=text, parse_mode=parse_mode)
    except Exception:
        try:
            await query.edit_message_caption(caption=text, parse_mode=parse_mode)
        except Exception as e:
            print(f"Could not edit message: {e}")

async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data_parts = query.data.split("_")
    if query.data.startswith("charge_approve_"):
        order_id = int(data_parts[2])
        order = db_fetchone("SELECT user_id, charge_amount FROM pending_orders WHERE id = %s", (order_id,))
        if order:
            user_id = order['user_id']
            charge_amount = order['charge_amount']
            db_execute("UPDATE users SET balance = 0 WHERE user_id = %s AND balance IS NULL", (user_id,))
            db_execute("UPDATE users SET balance = balance + %s WHERE user_id = %s", (charge_amount, user_id))
            await safe_edit_message(query, f"✅ شارژ {charge_amount:,} تومان تایید شد.")
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            db_execute("INSERT INTO admin_logs (admin_id, action, order_id, user_id, details, date) VALUES (%s, %s, %s, %s, %s, %s)", 
                       (update.effective_user.id, 'تایید شارژ', order_id, user_id, f"مبلغ: {charge_amount:,} تومان", now))
            try:
                await context.bot.send_message(chat_id=user_id, text=f"🎉 <b>کیف پول شما شارژ شد!</b>\n\nمبلغ {charge_amount:,} تومان به موجودی شما اضافه شد.", parse_mode="HTML")
            except: pass
        db_execute("DELETE FROM pending_orders WHERE id = %s", (order_id,))
    elif query.data.startswith("approve_order_"):
        order_id = int(data_parts[2])
        order = db_fetchone("SELECT user_id, service_username, plan_name, plan_days FROM pending_orders WHERE id = %s", (order_id,))
        if order:
            await safe_edit_message(query, "✅ تایید شد. لطفاً عکس QR Code و لینک کانفیگ (در کپشن) را برای کاربر ارسال کنید:")
            context.bot_data['target_user'] = order['user_id']
            context.bot_data['target_username'] = order['service_username']
            context.bot_data['target_plan'] = order['plan_name']
            context.bot_data['target_days'] = order['plan_days']
            context.bot_data['order_id'] = order_id
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            db_execute("INSERT INTO admin_logs (admin_id, action, order_id, user_id, details, date) VALUES (%s, %s, %s, %s, %s, %s)", 
                       (update.effective_user.id, 'تایید سفارش', order_id, order['user_id'], f"پلن: {order['plan_name']}", now))
            await context.bot.send_message(chat_id=update.effective_user.id, text="👇 حالا عکس QR Code را با کپشن (لینک کانفیگ) بفرستید:")
    elif query.data.startswith("reject_order_"):
        order_id = int(data_parts[2])
        order = db_fetchone("SELECT user_id FROM pending_orders WHERE id = %s", (order_id,))
        if order:
            context.bot_data['reject_user'] = order['user_id']
            context.bot_data['reject_order_id'] = order_id
            await safe_edit_message(query, "❌ لطفاً دلیل رد کردن را بنویسید و بفرستید:")
            context.bot_data['waiting_for_reason'] = True

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not db_fetchone("SELECT user_id FROM admins WHERE user_id = %s", (user_id,)):
        return
    
    total_users = db_fetchone("SELECT COUNT(*) FROM users")['count']
    active_users = db_fetchone("SELECT COUNT(*) FROM users WHERE status = 'active'")['count']
    total_sales_result = db_fetchone("SELECT SUM(amount) FROM sales")
    total_sales = total_sales_result['sum'] if total_sales_result['sum'] else 0
    total_admins = db_fetchone("SELECT COUNT(*) FROM admins")['count']
    text = (
        f"👑 <b>پنل مدیریت Vexora</b>\n\n"
        f"📊 <b>آمار کلی:</b>\n"
        f"👥 کل کاربران: <code>{total_users:,}</code> نفر\n"
        f"✅ کاربران فعال: <code>{active_users:,}</code> نفر\n"
        f"💰 کل فروش: <code>{total_sales:,} تومان</code>\n"
        f"👑 تعداد ادمین‌ها: <code>{total_admins}</code> نفر\n"
    )
    keyboard = [
        [InlineKeyboardButton("👥 مدیریت ادمین‌ها", callback_data="admin_manage_admins"), InlineKeyboardButton("🚫 مدیریت بن", callback_data="admin_manage_ban")],
        [InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="admin_track_order"), InlineKeyboardButton("💰 مدیریت کیف پول", callback_data="admin_wallet_manage")],
        [InlineKeyboardButton("📢 پیام همگانی", callback_data="admin_broadcast"), InlineKeyboardButton("🔍 جستجوی کاربر", callback_data="admin_search")],
        [InlineKeyboardButton("📊 لاگ فعالیت ادمین‌ها", callback_data="admin_activity_log")],
        [InlineKeyboardButton("🔙 بازگشت به منوی اصلی", callback_data="admin_back_to_main")]
    ]
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_manage_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("📋 لیست ادمین‌ها", callback_data="admin_list_admins")],
        [InlineKeyboardButton("➕ افزودن ادمین", callback_data="admin_add_admin")],
        [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]
    ]
    await query.edit_message_text("👥 <b>مدیریت ادمین‌ها:</b>\n\nلطفاً یک گزینه را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_manage_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("🚫 بن کردن کاربر", callback_data="admin_ban_user")],
        [InlineKeyboardButton("✅ آنبن کردن کاربر", callback_data="admin_unban_user")],
        [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]
    ]
    await query.edit_message_text("🚫 <b>مدیریت بن:</b>\n\nلطفاً یک گزینه را انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_activity_log(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    logs = db_fetchall("SELECT * FROM admin_logs ORDER BY id DESC LIMIT 20")
    if not logs:
        await query.edit_message_text("📊 <b>لاگ فعالیت:</b>\n\nهیچ فعالیتی ثبت نشده است.", parse_mode="HTML")
        return
    text = "📊 <b>آخرین فعالیت‌های ادمین‌ها:</b>\n\n"
    keyboard = []
    for log in logs:
        admin = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (log['admin_id'],))
        admin_name = admin['tg_username'] if admin else 'نامشخص'
        text += f"▪️ ادمین: @{admin_name} | عملیات: {log['action']} | سفارش: #{log['order_id']}\n"
        keyboard.append([InlineKeyboardButton(f"🔍 مشاهده جزئیات سفارش #{log['order_id']}", callback_data=f"view_log_order_{log['order_id']}")])
    keyboard.append([InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def view_log_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    order_id = int(query.data.split("_")[3])
    order = db_fetchone("SELECT * FROM pending_orders WHERE id = %s", (order_id,))
    if not order:
        await query.answer("❌ سفارش پیدا نشد.", show_alert=True)
        return
    user_info = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (order['user_id'],))
    tg_username = user_info['tg_username'] if user_info else 'ندارد'
    log = db_fetchone("SELECT admin_id, action, date FROM admin_logs WHERE order_id = %s ORDER BY id DESC LIMIT 1", (order_id,))
    admin_name = "نامشخص"
    action = "نامشخص"
    log_date = "نامشخص"
    if log:
        admin_user = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (log['admin_id'],))
        admin_name = admin_user['tg_username'] if admin_user else 'نامشخص'
        action = log['action']
        log_date = log['date']
    msg = (
        f"🔎 <b>جزئیات سفارش #{order['id']}</b>\n\n"
        f"👤 <b>اطلاعات کاربر:</b>\n"
        f"▪️ یوزرنیم: @{tg_username}\n"
        f"▪️ آیدی عددی: <code>{order['user_id']}</code>\n\n"
        f"🧾 <b>جزئیات سفارش:</b>\n"
        f"▪️ پلن: {order['plan_name']}\n"
        f"▪️ نام کاربری سرویس: <code>{order['service_username']}</code>\n"
        f"▪️ وضعیت: {order['status']}\n\n"
        f"👑 <b>اطلاعات ادمین:</b>\n"
        f"▪️ ادمین: @{admin_name}\n"
        f"▪️ عملیات: {action}\n"
        f"▪️ تاریخ: {log_date}"
    )
    if order['receipt_photo_id']:
        await context.bot.send_photo(chat_id=update.effective_user.id, photo=order['receipt_photo_id'], caption=msg, parse_mode="HTML")
    else:
        await context.bot.send_message(chat_id=update.effective_user.id, text=msg, parse_mode="HTML")

async def admin_list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    admins = db_fetchall("SELECT user_id FROM admins")
    text = "👥 <b>لیست ادمین‌ها:</b>\n\n"
    keyboard = []
    for admin in admins:
        admin_id = admin['user_id']
        res = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (admin_id,))
        uname = res['tg_username'] if res and res['tg_username'] else "ندارد"
        text += f"▪️ آیدی: <code>{admin_id}</code> | یوزرنیم: @{uname}\n"
        if update.effective_user.id == ADMIN_ID and admin_id != ADMIN_ID:
            keyboard.append([InlineKeyboardButton(f"❌ حذف ادمین {admin_id}", callback_data=f"del_admin_{admin_id}")])
    keyboard.append([InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def del_admin_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_user.id != ADMIN_ID:
        await query.answer("❌ فقط ادمین اصلی می‌تواند حذف کند!", show_alert=True)
        return
    admin_id_to_del = int(query.data.split("_")[2])
    db_execute("DELETE FROM admins WHERE user_id = %s", (admin_id_to_del,))
    await query.answer(f"✅ ادمین {admin_id_to_del} حذف شد.", show_alert=True)
    await admin_list_admins(update, context)

async def admin_add_admin_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
    await query.edit_message_text("➕ لطفاً آیدی عددی یا یوزرنیم (با @) شخص مورد نظر را بفرستید تا ادمین شود:", reply_markup=InlineKeyboardMarkup(keyboard))
    context.bot_data['admin_adding'] = True

async def admin_panel_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "admin_panel_back":
        user_id = update.effective_user.id
        total_users = db_fetchone("SELECT COUNT(*) FROM users")['count']
        active_users = db_fetchone("SELECT COUNT(*) FROM users WHERE status = 'active'")['count']
        total_sales_result = db_fetchone("SELECT SUM(amount) FROM sales")
        total_sales = total_sales_result['sum'] if total_sales_result['sum'] else 0
        total_admins = db_fetchone("SELECT COUNT(*) FROM admins")['count']
        text = (
            f"👑 <b>پنل مدیریت Vexora</b>\n\n"
            f"📊 <b>آمار کلی:</b>\n"
            f"👥 کل کاربران: <code>{total_users:,}</code> نفر\n"
            f"✅ کاربران فعال: <code>{active_users:,}</code> نفر\n"
            f"💰 کل فروش: <code>{total_sales:,} تومان</code>\n"
            f"👑 تعداد ادمین‌ها: <code>{total_admins}</code> نفر\n"
        )
        keyboard = [
            [InlineKeyboardButton("👥 مدیریت ادمین‌ها", callback_data="admin_manage_admins"), InlineKeyboardButton("🚫 مدیریت بن", callback_data="admin_manage_ban")],
            [InlineKeyboardButton("🔎 پیگیری سفارش", callback_data="admin_track_order"), InlineKeyboardButton("💰 مدیریت کیف پول", callback_data="admin_wallet_manage")],
            [InlineKeyboardButton("📢 پیام همگانی", callback_data="admin_broadcast"), InlineKeyboardButton("🔍 جستجوی کاربر", callback_data="admin_search")],
            [InlineKeyboardButton("📊 لاگ فعالیت ادمین‌ها", callback_data="admin_activity_log")],
            [InlineKeyboardButton("🔙 بازگشت به منوی اصلی", callback_data="admin_back_to_main")]
        ]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
        
    elif query.data == "admin_back_to_main":
        context.user_data.clear()
        await query.edit_message_text("🏠 برای بازگشت به منوی اصلی، دستور /start را بزنید.")
    elif query.data == "admin_broadcast":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("📢 متن پیام همگانی را بفرستید:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_broadcasting'] = True
    elif query.data == "admin_search":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("🔍 لطفاً آیدی عددی یا یوزرنیم (با @) کاربر را بفرستید:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_searching'] = True
    elif query.data == "admin_track_order":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("🔎 لطفاً شماره سفارش (مثلاً 5) را بدون علامت # بفرستید:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_tracking'] = True
    elif query.data == "admin_wallet_manage":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("💰 لطفاً آیدی عددی یا یوزرنیم کاربر را بفرستید تا کیف پولش را مدیریت کنید:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_wallet_searching'] = True
    elif query.data == "admin_ban_user":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("🚫 لطفاً آیدی عددی، یوزرنیم یا نام کاربر را بفرستید تا بن شود:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_ban_searching'] = True
    elif query.data == "admin_unban_user":
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]]
        await query.edit_message_text("✅ لطفاً آیدی عددی، یوزرنیم یا نام کاربر را بفرستید تا آنبن شود:", reply_markup=InlineKeyboardMarkup(keyboard))
        context.bot_data['admin_unban_searching'] = True

async def check_expiry(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.datetime.now().date()
    three_days_later = today + datetime.timedelta(days=3)
    three_days_str = three_days_later.strftime("%Y-%m-%d")
    users = db_fetchall("SELECT user_id, plan, expire_date FROM users WHERE status = 'active' AND expire_date = %s", (three_days_str,))
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user['user_id'],
                text=f"⚠️ <b>یادآوری مهم</b>\n\nاشتراک شما ({user['plan']}) تا ۳ روز دیگر (تاریخ {user['expire_date']}) به پایان می‌رسد.\nبرای جلوگیری از قطعی سرویس، از دکمه «🔄 تمدید اشتراک» استفاده کنید.",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Error sending reminder to {user['user_id']}: {e}")

async def reply_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = int(query.data.split("_")[2])
    context.bot_data['reply_to_user'] = user_id
    await query.edit_message_reply_markup(reply_markup=None)
    await context.bot.send_message(chat_id=update.effective_user.id, text="👇 حالا پاسخ خود را برای کاربر بنویسید:")

async def wallet_manage_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = context.bot_data.get('wallet_target_user')
    if not user_id:
        await query.answer("❌ خطا! دوباره تلاش کنید.", show_alert=True)
        return
    if query.data == "wallet_zero":
        db_execute("UPDATE users SET balance = 0 WHERE user_id = %s", (user_id,))
        await context.bot.send_message(
            chat_id=update.effective_user.id, 
            text="✅ موجودی کیف پول کاربر صفر شد."
        )
    elif query.data == "wallet_add":
        context.bot_data['wallet_action'] = 'add'
        context.bot_data['wallet_amount_user'] = user_id
        context.bot_data['waiting_for_wallet_amount'] = True
        await context.bot.send_message(
            chat_id=update.effective_user.id, 
            text="➕ لطفاً مبلغی که می‌خواهید به کیف پول کاربر اضافه شود را بنویسید (به تومان):"
        )
    elif query.data == "wallet_sub":
        context.bot_data['wallet_action'] = 'sub'
        context.bot_data['wallet_amount_user'] = user_id
        context.bot_data['waiting_for_wallet_amount'] = True
        await context.bot.send_message(
            chat_id=update.effective_user.id, 
            text="➖ لطفاً مبلغی که می‌خواهید از کیف پول کاربر کم شود را بنویسید (به تومان):"
        )

async def ban_confirm_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "confirm_ban":
        user_id = context.bot_data.get('ban_target_user')
        if user_id:
            db_execute("UPDATE users SET is_banned = 1 WHERE user_id = %s", (user_id,))
            await query.edit_message_text(f"✅ کاربر {user_id} با موفقیت بن شد.")
            try:
                await context.bot.send_message(chat_id=user_id, text="⛔️ شما از ربات مسدود شده‌اید.")
            except: pass
        context.bot_data['ban_target_user'] = None
    elif query.data == "cancel_ban":
        await query.edit_message_text("❌ عملیات بن لغو شد.")
        context.bot_data['ban_target_user'] = None

async def open_ticket_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("✍️ لطفاً پیام یا سوال خود را بنویسید و بفرستید تا تیم پشتیبانی در اسرع وقت پاسخ دهد:")
    context.user_data['awaiting_support_msg'] = True

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    user_data = db_fetchone("SELECT is_banned FROM users WHERE user_id = %s", (user_id,))
    if user_data and user_data['is_banned'] == 1:
        await update.message.reply_text("⛔️ شما از ربات مسدود شده‌اید.")
        return
    if context.user_data.get('awaiting_support_msg'):
        user = update.effective_user
        admin_text = f"🎫 <b>پیام جدید از پشتیبانی!</b>\n\n👤 کاربر: {user.first_name}\n🆔 آیدی: <code>{user.id}</code>\n📝 متن پیام:\n{text}"
        admins = db_fetchall("SELECT user_id FROM admins")
        for admin in admins:
            try:
                await context.bot.send_message(chat_id=admin['user_id'], text=admin_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("↩️ پاسخ به کاربر", callback_data=f"reply_user_{user.id}")]]), parse_mode="HTML")
            except: pass
        await update.message.reply_text("✅ پیام شما دریافت شد. به زودی پاسخ داده می‌شود.", reply_markup=get_main_keyboard())
        context.user_data['awaiting_support_msg'] = False
        return
    if context.bot_data.get('reply_to_user'):
        target_user = context.bot_data['reply_to_user']
        await context.bot.send_message(chat_id=target_user, text=f"📞 <b>پاسخ پشتیبانی:</b>\n\n{text}", parse_mode="HTML")
        await update.message.reply_text("✅ پاسخ برای کاربر ارسال شد.")
        context.bot_data['reply_to_user'] = None
        return
    is_admin = db_fetchone("SELECT user_id FROM admins WHERE user_id = %s", (user_id,)) is not None
    if is_admin and context.bot_data.get('target_user'):
        target_user = context.bot_data['target_user']
        username = context.bot_data.get('target_username')
        plan_name = context.bot_data.get('target_plan')
        plan_days = context.bot_data.get('target_days', 30)
        order_id = context.bot_data.get('order_id')
        expire_date = (datetime.datetime.now() + datetime.timedelta(days=plan_days)).strftime("%Y-%m-%d")
        await context.bot.send_message(chat_id=target_user, text=f"🎉 <b>اشتراک شما فعال شد!</b>\n\n<code>{text}</code>\n\nتاریخ انقضا: {expire_date}", parse_mode="HTML")
        db_execute("UPDATE users SET username = %s, plan = %s, config = %s, status = %s, expire_date = %s WHERE user_id = %s", (username, plan_name, text, 'active', expire_date, target_user))
        if order_id:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (order_id,))
        await update.message.reply_text("✅ کانفیگ ارسال شد.")
        context.bot_data['target_user'] = None
        context.bot_data['target_username'] = None
        context.bot_data['target_plan'] = None
        context.bot_data['target_days'] = None
        context.bot_data['order_id'] = None
        return
    if is_admin and context.bot_data.get('waiting_for_reason'):
        reject_user = context.bot_data['reject_user']
        reject_order_id = context.bot_data.get('reject_order_id')
        await context.bot.send_message(chat_id=reject_user, text=f"❌ <b>درخواست شما رد شد.</b>\n\nدلیل: {text}", parse_mode="HTML")
        await update.message.reply_text("✅ دلیل رد برای کاربر ارسال شد.")
        if reject_order_id:
            db_execute("DELETE FROM pending_orders WHERE id = %s", (reject_order_id,))
        context.bot_data['waiting_for_reason'] = False
        context.bot_data['reject_user'] = None
        context.bot_data['reject_order_id'] = None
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
    if is_admin and context.bot_data.get('waiting_for_wallet_amount'):
        try:
            amount = int(text.replace(",", ""))
            target_uid = context.bot_data['wallet_amount_user']
            action = context.bot_data['wallet_action']
            if action == 'add':
                db_execute("UPDATE users SET balance = balance + %s WHERE user_id = %s", (amount, target_uid))
                await update.message.reply_text(f"✅ مبلغ {amount:,} تومان به کیف پول کاربر اضافه شد.")
            elif action == 'sub':
                db_execute("UPDATE users SET balance = balance - %s WHERE user_id = %s", (amount, target_uid))
                await update.message.reply_text(f"✅ مبلغ {amount:,} تومان از کیف پول کاربر کم شد.")
            context.bot_data['wallet_action'] = None
            context.bot_data['wallet_amount_user'] = None
            context.bot_data['waiting_for_wallet_amount'] = False
        except:
            await update.message.reply_text("❌ لطفاً فقط عدد وارد کنید (مثلاً 50000).")
        return
    if is_admin and context.bot_data.get('admin_adding'):
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ فقط ادمین اصلی می‌تواند ادمین اضافه کند.")
            context.bot_data['admin_adding'] = False
            return
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                result = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (input_val.replace("@", ""),))
                if result: new_admin = result['user_id']
                else:
                    await update.message.reply_text("❌ کاربر پیدا نشد.")
                    context.bot_data['admin_adding'] = False
                    return
            else:
                new_admin = int(input_val)
            db_execute("INSERT INTO admins (user_id) VALUES (%s) ON CONFLICT (user_id) DO NOTHING", (new_admin,))
            await update.message.reply_text(f"✅ کاربر {new_admin} ادمین شد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_adding'] = False
        return
    if is_admin and context.bot_data.get('admin_searching'):
        try:
            input_val = text.strip()
            user_data = None
            if input_val.isdigit():
                user_data = db_fetchone("SELECT * FROM users WHERE user_id = %s", (int(input_val),))
            elif input_val.startswith("@"):
                user_data = db_fetchone("SELECT * FROM users WHERE tg_username = %s", (input_val.replace("@", ""),))
            else:
                user_data = db_fetchone("SELECT * FROM users WHERE tg_username = %s", (input_val,))
                
            if user_data:
                msg = (
                    f"👤 <b>اطلاعات کاربر:</b>\n"
                    f"آیدی: <code>{user_data['user_id']}</code>\n"
                    f"یوزرنیم: @{user_data['tg_username'] if user_data['tg_username'] else 'ندارد'}\n"
                    f"نام کاربری سرویس: <code>{user_data['username']}</code>\n"
                    f"پلن: {user_data['plan']}\n"
                    f"وضعیت: {user_data['status']}\n"
                    f"موجودی: <code>{user_data['balance']:,} تومان</code>"
                )
                await update.message.reply_text(msg, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except Exception as e:
            await update.message.reply_text(f"❌ خطا: {e}")
        context.bot_data['admin_searching'] = False
        return
    if is_admin and context.bot_data.get('admin_tracking'):
        try:
            order_id = int(text.strip())
            order = db_fetchone("SELECT * FROM pending_orders WHERE id = %s", (order_id,))
            if order:
                user_info = db_fetchone("SELECT tg_username FROM users WHERE user_id = %s", (order['user_id'],))
                tg_username = user_info['tg_username'] if user_info else 'ندارد'
                msg = (
                    f"🔎 <b>جزئیات سفارش #{order['id']}</b>\n\n"
                    f"👤 <b>اطلاعات کاربر:</b>\n"
                    f"▪️ یوزرنیم: @{tg_username}\n"
                    f"▪️ آیدی عددی: <code>{order['user_id']}</code>\n\n"
                    f"🧾 <b>جزئیات سفارش:</b>\n"
                    f"▪️ پلن: {order['plan_name']}\n"
                    f"▪️ نام کاربری سرویس: <code>{order['service_username']}</code>\n"
                    f"▪️ وضعیت: {order['status']}\n"
                )
                if order['receipt_photo_id']:
                    await context.bot.send_photo(chat_id=update.effective_user.id, photo=order['receipt_photo_id'], caption=msg, parse_mode="HTML")
                else:
                    await update.message.reply_text(msg, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ سفارشی با این شماره پیدا نشد.")
        except:
            await update.message.reply_text("❌ شماره سفارش نامعتبر است.")
        context.bot_data['admin_tracking'] = False
        return
    if is_admin and context.bot_data.get('admin_wallet_searching'):
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                user_data = db_fetchone("SELECT user_id, tg_username, balance FROM users WHERE tg_username = %s", (input_val.replace("@", ""),))
            else:
                user_data = db_fetchone("SELECT user_id, tg_username, balance FROM users WHERE user_id = %s", (int(input_val),))
            if user_data:
                context.bot_data['wallet_target_user'] = user_data['user_id']
                keyboard = [
                    [InlineKeyboardButton("➕ افزایش موجودی", callback_data="wallet_add")],
                    [InlineKeyboardButton("➖ کاهش موجودی", callback_data="wallet_sub")],
                    [InlineKeyboardButton("0️⃣ صفر کردن موجودی", callback_data="wallet_zero")],
                    [InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_panel_back")]
                ]
                await update.message.reply_text(
                    f"👤 <b>مدیریت کیف پول کاربر</b>\n\n"
                    f"▪️ یوزرنیم: @{user_data['tg_username'] if user_data['tg_username'] else 'ندارد'}\n"
                    f"▪️ آیدی: <code>{user_data['user_id']}</code>\n"
                    f"💰 موجودی فعلی: <code>{user_data['balance']:,} تومان</code>\n\n"
                    f"👇 چه عملیاتی انجام دهم؟",
                    reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
                )
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_wallet_searching'] = False
        return
    if is_admin and context.bot_data.get('admin_ban_searching'):
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                user_data = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (input_val.replace("@", ""),))
            elif input_val.isdigit():
                user_data = db_fetchone("SELECT user_id FROM users WHERE user_id = %s", (int(input_val),))
            else:
                user_data = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (input_val,))
            if user_data:
                context.bot_data['ban_target_user'] = user_data['user_id']
                keyboard = [
                    [InlineKeyboardButton("✅ بله، بن کن", callback_data="confirm_ban")],
                    [InlineKeyboardButton("❌ خیر، انصراف", callback_data="cancel_ban")]
                ]
                await update.message.reply_text(f"❓ آیا از بن کردن کاربر با آیدی <code>{user_data['user_id']}</code> اطمینان دارید؟", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_ban_searching'] = False
        return
    if is_admin and context.bot_data.get('admin_unban_searching'):
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                user_data = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (input_val.replace("@", ""),))
            elif input_val.isdigit():
                user_data = db_fetchone("SELECT user_id FROM users WHERE user_id = %s", (int(input_val),))
            else:
                user_data = db_fetchone("SELECT user_id FROM users WHERE tg_username = %s", (input_val,))
            if user_data:
                db_execute("UPDATE users SET is_banned = 0 WHERE user_id = %s", (user_data['user_id'],))
                await update.message.reply_text(f"✅ کاربر {user_data['user_id']} آنبن شد و می‌تواند وارد ربات شود.")
                try:
                    await context.bot.send_message(chat_id=user_data['user_id'], text="✅ شما از حالت مسدودیت خارج شدید و می‌توانید دوباره از ربات استفاده کنید.")
                except: pass
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_unban_searching'] = False
        return
    if is_admin and context.bot_data.get('admin_broadcasting'):
        users = db_fetchall("SELECT user_id FROM users")
        count = 0
        for u in users:
            try:
                await context.bot.send_message(chat_id=u['user_id'], text=text)
                count += 1
            except: pass
        await update.message.reply_text(f"✅ پیام همگانی به {count} نفر ارسال شد.")
        context.bot_data['admin_broadcasting'] = False
        return
    if context.user_data.get('buy_step') == 'waiting_for_username':
        username = text.strip()
        if len(username) < 3 or " " in username:
            await update.message.reply_text("❌ نامعتبر است. حداقل 3 کاراکتر بدون فاصله:")
            return
        context.user_data['username'] = username
        await show_invoice(update, context)
        return
    if text in ["🔙 بازگشت به مرحله قبل", "🏠 بازگشت به منوی اصلی"]:
        context.user_data.clear()
        await update.message.reply_text(WELCOME_BACK_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")
        return
    await handle_main_buttons(update, context)

# --- بخش Flask ---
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
    
    # --- هندلرهای خاص (اولویت بالاتر) ---
    app.add_handler(CallbackQueryHandler(admin_manage_admins, pattern="^admin_manage_admins$"))
    app.add_handler(CallbackQueryHandler(admin_manage_ban, pattern="^admin_manage_ban$"))
    app.add_handler(CallbackQueryHandler(admin_activity_log, pattern="^admin_activity_log$"))
    app.add_handler(CallbackQueryHandler(view_log_order, pattern="^view_log_order_"))
    app.add_handler(CallbackQueryHandler(wallet_manage_action, pattern="^wallet_(add|sub|zero)$"))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^(approve_order_|reject_order_|charge_approve_)"))
    app.add_handler(CallbackQueryHandler(del_admin_button, pattern="^del_admin_"))
    app.add_handler(CallbackQueryHandler(admin_list_admins, pattern="^admin_list_admins$"))
    app.add_handler(CallbackQueryHandler(admin_add_admin_prompt, pattern="^admin_add_admin$"))
    app.add_handler(CallbackQueryHandler(reply_ticket_callback, pattern="^reply_user_"))
    app.add_handler(CallbackQueryHandler(invoice_action, pattern="^invoice_"))
    app.add_handler(CallbackQueryHandler(ban_confirm_action, pattern="^(confirm_ban|cancel_ban)$"))
    app.add_handler(CallbackQueryHandler(open_ticket_callback, pattern="^open_ticket$"))
    
    # --- هندلر عمومی پنل ادمین (باید پایین‌تر باشه) ---
    app.add_handler(CallbackQueryHandler(admin_panel_actions, pattern="^admin_"))

    # --- هندلرهای عمومی‌تر (بعد از خاص‌ها) ---
    app.add_handler(CallbackQueryHandler(plan_selected, pattern="^(plan_|renew_)"))
    app.add_handler(CallbackQueryHandler(handle_username, pattern="^(auto_username|manual_username|wallet_back)$"))
    app.add_handler(CallbackQueryHandler(wallet_callbacks, pattern="^wallet_"))
    app.add_handler(CallbackQueryHandler(payment_method_selected, pattern="^pay_"))
    
    app.add_handler(MessageHandler(filters.PHOTO, handle_receipt))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.job_queue.run_repeating(check_expiry, interval=86400, first=10)
    print("بات با موفقیت روشن شد!")
    app.run_polling()

if __name__ == '__main__':
    main()
