from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
import random
import string
import sqlite3
import datetime
import asyncio

# ==========================================
# ⚠️ تنظیمات از قبل وارد شده است
TOKEN = "9090596342:AAEMZ0Dzw1voSoWSTrK71-xSBN0mLwbY-Vc" 
ADMIN_ID = 7103700512  
# ==========================================

CARD_NUMBER = "6219861884800672"
CARD_NAME = "عباس علی پور"
SUPPORT_ID = "@Vexora_Support_1" 
PROXY_URL = None 

# --- اتصال به دیتابیس SQLite ---
conn = sqlite3.connect('vexora.db', check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        tg_username TEXT,
        username TEXT,
        plan TEXT,
        config TEXT,
        status TEXT,
        balance INTEGER DEFAULT 0,
        expire_date TEXT
    )
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS admins (
        user_id INTEGER PRIMARY KEY
    )
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount INTEGER,
        plan_name TEXT,
        date TEXT
    )
''')
conn.commit()

cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (ADMIN_ID,))
conn.commit()

PLANS = {
    "plan_10": {"name": "10 گیگ - 30 روزه", "days": 30, "price_toman": 65000, "price_rial": 650000},
    "plan_20": {"name": "20 گیگ - 30 روزه", "days": 30, "price_toman": 90000, "price_rial": 900000},
    "plan_30": {"name": "30 گیگ - 30 روزه", "days": 30, "price_toman": 110000, "price_rial": 1100000},
    "plan_50": {"name": "50 گیگ - 30 روزه", "days": 30, "price_toman": 155000, "price_rial": 1550000},
    "plan_100": {"name": "100 گیگ - 60 روزه", "days": 60, "price_toman": 250000, "price_rial": 2500000}
}

START_MESSAGE = """
👋 <b>سلام و درود! به ربات رسمی Vexora خوش آمدید.</b>

✅ 23 لوکیشن سرویس ما در حال حاضر:
🇩🇪 آلمان (8) | 🇫🇷 فرانسه (6) | 🇳🇱 هلند (5) | 🇬🇧 بریتانیا (4)
🇨🇭 سوئیس | 🇵🇱 لهستان | 🇪🇸 اسپانیا | 🇸🇪 سوئد | 🇱🇺 لوکزامبورگ
🇫🇮 فنلاند | 🇳🇴 نروژ | 🇮🇹 ایتالیا | 🇦🇹 اتریش | 🇮🇪 ایرلند
🇵🇹 پرتغال | 🇧🇪 بلژیک | 🇩🇰 دانمارک | 🇧🇬 بلغارستان | 🇨🇿 چک
🇷🇴 رومانی | 🇺🇸 آمریکا (3) | 🇨🇦 کانادا | 🇲🇦 مراکش

🌟 <b>تمامی لوکیشن‌های ما واقعی و با بالاترین سرعت هستند</b> ✅
🔴 <b>تمامی اشتراک‌های بدون محدودیت کاربر و مولتی لوکیشن هستند.</b>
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
    cursor.execute("INSERT OR IGNORE INTO users (user_id, tg_username) VALUES (?, ?)", (user.id, user.username))
    conn.commit()
    await update.message.reply_text(START_MESSAGE, reply_markup=get_main_keyboard(), parse_mode="HTML")

async def handle_main_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    
    if text == "🔙 بازگشت به منو":
        context.user_data.clear()
        await start(update, context)
    
    elif text == "📞 ارتباط با پشتیبانی":
        await update.message.reply_text(f"📞 برای ارتباط با پشتیبانی به آیدی زیر پیام دهید:\n👉 {SUPPORT_ID}")
    
    elif text == "📚 راهنمای اتصال":
        guide_text = (
            "📚 <b>راهنمای اتصال به سرویس:</b>\n\n"
            "📱 <b>اندروید:</b> اپلیکیشن v2rayNG\n"
            "1. لینک ساب را کپی کنید.\n"
            "2. از منوی بالا سمت چپ، Subscription group settings را بزنید.\n"
            "3. روی + بزنید و لینک را پیست کنید.\n\n"
            "🍏 <b>آیفون:</b> اپلیکیشن V2Box\n"
            "1. لینک را کپی کنید.\n"
            "2. در تب Config روی + بزنید و Add Subscription را انتخاب کنید.\n\n"
            "💻 <b>ویندوز:</b> اپلیکیشن v2rayN\n"
            "1. لینک را کپی کنید.\n"
            "2. از منوی Subscriptions، Subscribe settings را بزنید و لینک را اضافه کنید."
        )
        await update.message.reply_text(guide_text, parse_mode="HTML")
    
    elif text == "👤 پنل کاربری":
        cursor.execute("SELECT username, plan, status, balance, expire_date FROM users WHERE user_id = ?", (user_id,))
        user_info = cursor.fetchone()
        
        if user_info and user_info[2] == 'active':
            expire_str = user_info[4] if user_info[4] else "نامشخص"
            panel_text = (
                f"👤 <b>پنل کاربری شما:</b>\n\n"
                f"▪️ نام کاربری: <code>{user_info[0]}</code>\n"
                f"▪️ پلن فعال: {user_info[1]}\n"
                f"▪️ تاریخ انقضا: {expire_str}\n"
                f"▪️ وضعیت: ✅ فعال\n"
                f"💰 موجودی کیف پول: <code>{user_info[3]:,} تومان</code>"
            )
        else:
            panel_text = "👤 شما در حال حاضر هیچ اشتراک فعالی ندارید."
        await update.message.reply_text(panel_text, parse_mode="HTML")

    elif text == "💳 کیف پول":
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        balance = result[0] if result else 0
        
        keyboard = [
            [InlineKeyboardButton("➕ افزایش موجودی", callback_data="wallet_charge")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")]
        ]
        await update.message.reply_text(
            f"💳 <b>کیف پول شما</b>\n\nموجودی فعلی: <code>{balance:,} تومان</code>",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
        )

    elif text == "🔄 تمدید اشتراک":
        cursor.execute("SELECT username, plan, expire_date, config FROM users WHERE user_id = ? AND status = 'active'", (user_id,))
        active_subs = cursor.fetchall()
        
        if not active_subs:
            await update.message.reply_text("⚠️ شما در حال حاضر هیچ اشتراک فعالی برای تمدید ندارید.\nاز دکمه «🛒 خرید اشتراک» استفاده کنید.")
            return
            
        keyboard = []
        for sub in active_subs:
            username, plan, expire, config = sub
            keyboard.append([InlineKeyboardButton(f"🔄 {plan} (انقضا: {expire})", callback_data=f"renew_{plan}")])
        
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="wallet_back")])
        await update.message.reply_text(
            "🔄 <b>کدام اشتراک را می‌خواهید تمدید کنید؟</b>",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
        )
    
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
    plan_name = data.replace("renew_", "").replace("plan_", "") if is_renew else data
    
    selected_plan = None
    for k, v in PLANS.items():
        if v['name'] == plan_name or k == data:
            selected_plan = v
            break
            
    if not selected_plan:
        await query.edit_message_text("❌ خطا در پیدا کردن پلن.")
        return

    context.user_data['selected_plan'] = selected_plan
    context.user_data['buy_step'] = 'username'
    context.user_data['is_renew'] = is_renew
    
    if is_renew:
        await ask_payment_method(update, context)
    else:
        keyboard = [
            [InlineKeyboardButton("🎲 ساخت خودکار نام کاربری", callback_data="auto_username")],
            [InlineKeyboardButton("✍️ وارد کردن نام کاربری دلخواه", callback_data="manual_username")]
        ]
        await query.edit_message_text(
            f"شما پلن <b>{selected_plan['name']}</b> را انتخاب کردید.\n\nنام کاربری اشتراک خود را انتخاب کنید:",
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
        )

async def handle_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "auto_username":
        base_name = update.effective_user.username or "vexora_user"
        random_suffix = ''.join(random.choices(string.digits, k=3))
        context.user_data['username'] = f"{base_name}_{random_suffix}"
        await ask_payment_method(update, context)
        
    elif query.data == "manual_username":
        await query.edit_message_text("✍️ لطفاً نام کاربری دلخواه خود را (به انگلیسی) تایپ و ارسال کنید:")
        context.user_data['buy_step'] = 'waiting_for_username'

async def ask_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    user_id = update.effective_user.id
    plan = context.user_data['selected_plan']
    
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    balance = result[0] if result else 0
    
    if balance > 0:
        text = (
            f"💰 شما در حال حاضر <code>{balance:,} تومان</code> در کیف پول خود دارید.\n"
            f"مبلغ این خرید: <code>{plan['price_toman']:,} تومان</code>\n\n"
            f"چگونه می‌خواهید پرداخت کنید؟"
        )
        keyboard = [
            [InlineKeyboardButton("💳 پرداخت از کیف پول", callback_data="pay_wallet")],
            [InlineKeyboardButton("🏦 کارت به کارت", callback_data="pay_card")]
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
        
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        balance = result[0] if result else 0
        
        if balance >= plan['price_toman']:
            new_balance = balance - plan['price_toman']
            cursor.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, user_id))
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            cursor.execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (?, ?, ?, ?)", (user_id, plan['price_toman'], plan['name'], now))
            conn.commit()
            
            admin_text = (
                f"🔔 <b>سفارش جدید (پرداخت از کیف پول)!</b>\n\n"
                f"👤 کاربر: {update.effective_user.first_name}\n"
                f"🆔 آیدی: <code>{user_id}</code>\n"
                f"▪️ پلن: {plan['name']}\n"
                f"💰 مبلغ: {plan['price_toman']:,} تومان (از کیف پول کسر شد)"
            )
            cursor.execute("SELECT user_id FROM admins")
            admins = cursor.fetchall()
            for admin in admins:
                try:
                    await context.bot.send_message(chat_id=admin[0], text=admin_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ تایید و ارسال کانفیگ", callback_data=f"approve_{user_id}_{username}_{plan['name']}")]]), parse_mode="HTML")
                except: pass
            
            await query.edit_message_text("✅ پرداخت از کیف پول انجام شد. منتظر تایید ادمین باشید.")
            context.user_data['buy_step'] = 'none'
        else:
            await query.edit_message_text("❌ موجودی کیف پول شما کافی نیست. لطفا کارت به کارت کنید.")
            
    elif query.data == "pay_card":
        await process_card_payment(update, context)

async def process_card_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, is_message=False):
    plan = context.user_data['selected_plan']
    username = context.user_data.get('username', 'تمدید')
    context.user_data['buy_step'] = 'payment'
    
    payment_text = (
        f"📝 <b>اطلاعات سفارش شما:</b>\n"
        f"▪️ پلن: {plan['name']}\n"
        f"▪️ نام کاربری: <code>{username}</code>\n"
        f"▪️ مبلغ: <code>{plan['price_toman']:,} تومان</code>\n\n"
        f"💳 <b>لطفاً مبلغ را به شماره کارت زیر واریز کنید:</b>\n"
        f"<code>{CARD_NUMBER}</code>\n"
        f"👤 به نام: {CARD_NAME}\n\n"
        f"⚠️ پس از واریز، عکس رسید را همینجا ارسال کنید."
    )
    if is_message:
        await update.message.reply_text(payment_text, parse_mode="HTML")
    else:
        await update.callback_query.edit_message_text(payment_text, parse_mode="HTML")

async def wallet_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "wallet_charge":
        text = (
            f"💳 <b>افزایش موجودی</b>\n\n"
            f"برای شارژ کیف پول، مبلغ مورد نظر را به شماره کارت زیر واریز کنید:\n"
            f"<code>{CARD_NUMBER}</code>\n"
            f"👤 به نام: {CARD_NAME}\n\n"
            f"⚠️ سپس <b>عکس رسید</b> را همینجا ارسال کنید."
        )
        await query.edit_message_text(text, parse_mode="HTML")
        context.user_data['buy_step'] = 'wallet_receipt'
        
    elif query.data == "wallet_back":
        await start(update, context)

async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    step = context.user_data.get('buy_step')
    user = update.effective_user
    
    if step in ['payment', 'wallet_receipt'] and update.message.photo:
        photo_file_id = update.message.photo[-1].file_id
        
        if step == 'wallet_receipt':
            admin_text = f"🔔 <b>درخواست شارژ کیف پول!</b>\n\n👤 کاربر: {user.first_name}\n🆔 آیدی: <code>{user.id}</code>\n\nلطفاً رسید را بررسی کنید."
            # دو دکمه برای تایید و رد
            admin_keyboard = [
                [InlineKeyboardButton("✅ تایید شارژ", callback_data=f"charge_approve_{user.id}")],
                [InlineKeyboardButton("❌ رد کردن", callback_data=f"charge_reject_{user.id}")]
            ]
        else:
            plan = context.user_data['selected_plan']
            username = context.user_data.get('username', 'تمدید')
            admin_text = f"🔔 <b>سفارش جدید!</b>\n\n👤 کاربر: {user.first_name}\n🆔 آیدی: <code>{user.id}</code>\n▪️ پلن: {plan['name']}\n▪️ نام کاربری: <code>{username}</code>"
            # دو دکمه برای تایید و رد
            admin_keyboard = [
                [InlineKeyboardButton("✅ تایید شد", callback_data=f"approve_{user.id}_{username}_{plan['name']}")],
                [InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_{user.id}")]
            ]
            
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            cursor.execute("INSERT INTO sales (user_id, amount, plan_name, date) VALUES (?, ?, ?, ?)", (user.id, plan['price_toman'], plan['name'], now))
            conn.commit()

        cursor.execute("SELECT user_id FROM admins")
        admins = cursor.fetchall()
        for admin in admins:
            try:
                await context.bot.send_photo(chat_id=admin[0], photo=photo_file_id, caption=admin_text, reply_markup=InlineKeyboardMarkup(admin_keyboard), parse_mode="HTML")
            except: pass
            
        await update.message.reply_text("✅ رسید دریافت شد. منتظر تایید باشید.", reply_markup=get_main_keyboard())
        context.user_data['buy_step'] = 'none'

# --- مدیریت تایید و رد ادمین ---
async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data_parts = query.data.split("_")
    action = data_parts[0]
    user_id = int(data_parts[1])
    
    if action in ["approve", "charge_approve"]:
        # حالت تایید
        await query.edit_message_caption(caption="✅ تایید شد. لطفاً کانفیگ یا نتیجه را برای کاربر ارسال کنید:")
        context.bot_data['target_user'] = user_id
        if action == "approve":
            context.bot_data['target_username'] = data_parts[2]
            context.bot_data['target_plan'] = data_parts[3]
            context.bot_data['action_type'] = 'approve_config'
        else:
            context.bot_data['action_type'] = 'approve_charge'
        await context.bot.send_message(chat_id=update.effective_user.id, text="👇 حالا کانفیگ یا مبلغ شارژ را بفرستید:")
        
    elif action in ["reject", "charge_reject"]:
        # حالت رد کردن - از ادمین دلیل می‌خوایم
        context.bot_data['reject_user'] = user_id
        await query.edit_message_caption(caption="❌ لطفاً دلیل رد کردن را بنویسید و بفرستید:")
        context.bot_data['waiting_for_reason'] = True

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    cursor.execute("SELECT user_id FROM admins WHERE user_id = ?", (user_id,))
    if not cursor.fetchone():
        return
    
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users WHERE status = 'active'")
    active_users = cursor.fetchone()[0]
    cursor.execute("SELECT SUM(amount) FROM sales")
    total_sales = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM admins")
    total_admins = cursor.fetchone()[0]

    text = (
        f"👑 <b>پنل مدیریت Vexora</b>\n\n"
        f"📊 <b>آمار کلی:</b>\n"
        f"👥 کل کاربران: <code>{total_users:,}</code> نفر\n"
        f"✅ کاربران فعال: <code>{active_users:,}</code> نفر\n"
        f"💰 کل فروش: <code>{total_sales:,} تومان</code>\n"
        f"👑 تعداد ادمین‌ها: <code>{total_admins}</code> نفر\n"
    )
    
    keyboard = [
        [InlineKeyboardButton("👥 لیست ادمین‌ها و حذف", callback_data="admin_list_admins")],
        [InlineKeyboardButton("➕ افزودن ادمین جدید", callback_data="admin_add_admin")],
        [InlineKeyboardButton("📢 ارسال پیام همگانی", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🔍 جستجوی کاربر", callback_data="admin_search")]
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def admin_list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    cursor.execute("SELECT user_id FROM admins")
    admins = cursor.fetchall()
    
    text = "👥 <b>لیست ادمین‌ها:</b>\n\n"
    keyboard = []
    
    for admin in admins:
        admin_id = admin[0]
        cursor.execute("SELECT tg_username FROM users WHERE user_id = ?", (admin_id,))
        res = cursor.fetchone()
        uname = res[0] if res and res[0] else "ندارد"
        
        text += f"▪️ آیدی: <code>{admin_id}</code> | یوزرنیم: @{uname}\n"
        
        if update.effective_user.id == ADMIN_ID and admin_id != ADMIN_ID:
            keyboard.append([InlineKeyboardButton(f"❌ حذف ادمین {admin_id}", callback_data=f"del_admin_{admin_id}")])
    
    keyboard.append([InlineKeyboardButton("🔙 بازگشت به پنل", callback_data="admin_back")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def del_admin_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if update.effective_user.id != ADMIN_ID:
        await query.answer("❌ فقط ادمین اصلی می‌تواند حذف کند!", show_alert=True)
        return
        
    admin_id_to_del = int(query.data.split("_")[2])
    cursor.execute("DELETE FROM admins WHERE user_id = ?", (admin_id_to_del,))
    conn.commit()
    
    await query.answer(f"✅ ادمین {admin_id_to_del} حذف شد.", show_alert=True)
    await admin_list_admins(update, context)

async def admin_add_admin_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("➕ لطفاً آیدی عددی یا یوزرنیم (با @) شخص مورد نظر را بفرستید تا ادمین شود:")
    context.bot_data['admin_adding'] = True

async def admin_panel_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "admin_back":
        await query.edit_message_text("👑 لطفاً دستور /admin را بزنید تا به منو برگردید.")
    elif query.data == "admin_broadcast":
        await query.edit_message_text("📢 متن پیام همگانی را بفرستید:")
        context.bot_data['admin_broadcasting'] = True
    elif query.data == "admin_search":
        await query.edit_message_text("🔍 لطفاً آیدی عددی یا یوزرنیم (با @) کاربر را بفرستید:")
        context.bot_data['admin_searching'] = True

async def daily_report_and_reminder(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    cursor.execute("SELECT SUM(amount) FROM sales WHERE date LIKE ?", (f"{today}%",))
    today_sales = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM sales WHERE date LIKE ?", (f"{today}%",))
    today_orders = cursor.fetchone()[0]
    
    report_text = (
        f"📊 <b>گزارش روزانه ({today})</b>\n\n"
        f"👥 کل کاربران: {total_users}\n"
        f"📦 سفارش‌های امروز: {today_orders}\n"
        f"💰 فروش امروز: {today_sales:,} تومان"
    )
    await context.bot.send_message(chat_id=ADMIN_ID, text=report_text, parse_mode="HTML")
    
    three_days_later = (datetime.datetime.now() + datetime.timedelta(days=3)).strftime("%Y-%m-%d")
    cursor.execute("SELECT user_id, plan, expire_date FROM users WHERE status = 'active' AND expire_date = ?", (three_days_later,))
    expiring_users = cursor.fetchall()
    
    for u in expiring_users:
        user_id, plan, expire = u
        try:
            await context.bot.send_message(
                chat_id=user_id, 
                text=f"⚠️ <b>یادآوری</b>\n\nاشتراک شما ({plan}) تا ۳ روز دیگر (تاریخ {expire}) به پایان می‌رسد.\nبرای جلوگیری از قطعی سرویس، از دکمه «🔄 تمدید اشتراک» استفاده کنید.",
                parse_mode="HTML"
            )
        except: pass

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    
    cursor.execute("SELECT user_id FROM admins WHERE user_id = ?", (user_id,))
    is_admin = cursor.fetchone() is not None
    
    # اگر ادمین در حال ارسال کانفیگ یا شارژ بود
    if is_admin and context.bot_data.get('target_user'):
        target_user = context.bot_data['target_user']
        username = context.bot_data.get('target_username')
        plan_name = context.bot_data.get('target_plan')
        action_type = context.bot_data.get('action_type')
        
        if action_type == 'approve_config':
            expire_date = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d")
            await context.bot.send_message(chat_id=target_user, text=f"🎉 <b>اشتراک شما فعال شد!</b>\n\n<code>{text}</code>\n\nتاریخ انقضا: {expire_date}", parse_mode="HTML")
            cursor.execute("INSERT OR REPLACE INTO users (user_id, username, plan, config, status, expire_date) VALUES (?, ?, ?, ?, ?, ?)", (target_user, username, plan_name, text, 'active', expire_date))
            conn.commit()
            await update.message.reply_text("✅ کانفیگ ارسال شد.")
        elif action_type == 'approve_charge':
            amount = int(text)
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, target_user))
            conn.commit()
            await context.bot.send_message(chat_id=target_user, text=f"🎉 کیف پول شما به مبلغ {amount:,} تومان شارژ شد.")
            await update.message.reply_text("✅ شارژ انجام شد.")
            
        context.bot_data['target_user'] = None
        context.bot_data['target_username'] = None
        context.bot_data['target_plan'] = None
        context.bot_data['action_type'] = None
        return
    
    # اگر ادمین در حال نوشتن دلیل رد بود
    if is_admin and context.bot_data.get('waiting_for_reason'):
        reject_user = context.bot_data['reject_user']
        reason = text
        await context.bot.send_message(chat_id=reject_user, text=f"❌ <b>درخواست شما رد شد.</b>\n\nدلیل: {reason}", parse_mode="HTML")
        await update.message.reply_text("✅ دلیل رد برای کاربر ارسال شد.")
        context.bot_data['waiting_for_reason'] = False
        context.bot_data['reject_user'] = None
        return

    if is_admin and context.bot_data.get('admin_adding'):
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("❌ فقط ادمین اصلی می‌تواند ادمین اضافه کند.")
            context.bot_data['admin_adding'] = False
            return
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                cursor.execute("SELECT user_id FROM users WHERE tg_username = ?", (input_val.replace("@", ""),))
                result = cursor.fetchone()
                if result: new_admin = result[0]
                else:
                    await update.message.reply_text("❌ کاربر پیدا نشد.")
                    context.bot_data['admin_adding'] = False
                    return
            else:
                new_admin = int(input_val)
            cursor.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (new_admin,))
            conn.commit()
            await update.message.reply_text(f"✅ کاربر {new_admin} ادمین شد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_adding'] = False
        return
    
    if is_admin and context.bot_data.get('admin_searching'):
        try:
            input_val = text.strip()
            if input_val.startswith("@"):
                cursor.execute("SELECT * FROM users WHERE tg_username = ?", (input_val.replace("@", ""),))
            else:
                cursor.execute("SELECT * FROM users WHERE user_id = ?", (int(input_val),))
            user_data = cursor.fetchone()
            if user_data:
                msg = f"👤 <b>اطلاعات کاربر:</b>\nآیدی: {user_data[0]}\nیوزرنیم: @{user_data[1] if user_data[1] else 'ندارد'}\nنام کاربری سرویس: {user_data[2]}\nپلن: {user_data[3]}\nوضعیت: {user_data[5]}\nموجودی: {user_data[6]:,} تومان"
                await update.message.reply_text(msg, parse_mode="HTML")
            else:
                await update.message.reply_text("❌ کاربر پیدا نشد.")
        except:
            await update.message.reply_text("❌ مقدار نامعتبر.")
        context.bot_data['admin_searching'] = False
        return

    if is_admin and context.bot_data.get('admin_broadcasting'):
        cursor.execute("SELECT user_id FROM users")
        users = cursor.fetchall()
        count = 0
        for u in users:
            try:
                await context.bot.send_message(chat_id=u[0], text=text)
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
        await ask_payment_method(update, context, is_message=True)
        return
    
    if text in ["🔙 بازگشت به مرحله قبل", "🏠 بازگشت به منوی اصلی"]:
        context.user_data.clear()
        await start(update, context)
        return

    await handle_main_buttons(update, context)

def main():
    proxied_request = HTTPXRequest(proxy=PROXY_URL) if PROXY_URL else HTTPXRequest()
    app = ApplicationBuilder().token(TOKEN).request(proxied_request).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    
    app.add_handler(CallbackQueryHandler(plan_selected, pattern="^(plan_|renew_)"))
    app.add_handler(CallbackQueryHandler(handle_username, pattern="^(auto_username|manual_username)$"))
    app.add_handler(CallbackQueryHandler(wallet_callbacks, pattern="^wallet_"))
    app.add_handler(CallbackQueryHandler(payment_method_selected, pattern="^pay_"))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^(approve_|reject_|charge_approve_|charge_reject_)"))
    app.add_handler(CallbackQueryHandler(del_admin_button, pattern="^del_admin_"))
    app.add_handler(CallbackQueryHandler(admin_list_admins, pattern="^admin_list_admins$"))
    app.add_handler(CallbackQueryHandler(admin_add_admin_prompt, pattern="^admin_add_admin$"))
    app.add_handler(CallbackQueryHandler(admin_panel_actions, pattern="^admin_"))
    
    app.add_handler(MessageHandler(filters.PHOTO, handle_receipt))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    app.job_queue.run_repeating(daily_report_and_reminder, interval=86400, first=10)

    print("بات با موفقیت روشن شد!")
    app.run_polling()

if __name__ == '__main__':
    main()
