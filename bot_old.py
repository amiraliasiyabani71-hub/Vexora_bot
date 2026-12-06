
import sqlite3
import random
import re
from datetime import datetime

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CopyTextButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ---------------- تنظیمات ----------------

TOKEN = "8770571466:AAEZBOlhgleVpeYVCSiUOC0QNrxqmnxWQ-c"
ADMIN_ID = 6112232803

DEFAULT_CARD_NAME = "عباس علی پور"
DEFAULT_CARD_NUMBER = "6219861884800672"

PACKAGES = {
    "10": ("10 گیگ", 65000, 30),
    "20": ("20 گیگ", 90000, 30),
    "30": ("30 گیگ", 110000, 30),
    "50": ("50 گیگ", 155000, 30),
    "100": ("100 گیگ", 250000, 60),
}

# ---------------- دیتابیس ----------------

def db():
    return sqlite3.connect("vexora.db")

def setup_db():
    con = db()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        package TEXT,
        amount INTEGER,
        days INTEGER,
        config_name TEXT,
        status TEXT,
        created TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    con.commit()
    con.close()

def get_setting(key, default):
    con = db()
    cur = con.cursor()
    cur.execute("SELECT value FROM settings WHERE key=?", (key,))
    result = cur.fetchone()
    con.close()
    return result[0] if result else default

def set_setting(key, value):
    con = db()
    con.execute(
        "INSERT OR REPLACE INTO settings VALUES (?,?)",
        (key, value)
    )
    con.commit()
    con.close()

def create_order(user_id, username, package, amount, days, name):
    con = db()
    cur = con.cursor()

    cur.execute("""
    INSERT INTO orders
    (user_id, username, package, amount, days,
     config_name, status, created)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id, username, package, amount, days,
        name, "waiting_payment",
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))

    order_id = cur.lastrowid
    con.commit()
    con.close()
    return order_id

def get_order(order_id):
    con = db()
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM orders WHERE id=?", (order_id,))
    result = cur.fetchone()
    con.close()
    return result

def update_order(order_id, status):
    con = db()
    con.execute(
        "UPDATE orders SET status=? WHERE id=?",
        (status, order_id)
    )
    con.commit()
    con.close()

# ---------------- منوی دائمی ----------------

MAIN_MENU = ReplyKeyboardMarkup(
    [
        ["🛒 خرید سرویس"],
        ["👤 پنل کاربری", "🎧 ارتباط با پشتیبانی"],
    ],
    resize_keyboard=True,
    is_persistent=True
)

def package_keyboard():
    buttons = []
    for key, value in PACKAGES.items():
        name, price, days = value
        buttons.append([
            InlineKeyboardButton(
                f"{name} | {price:,} تومان | {days} روز",
                callback_data=f"package_{key}"
            )
        ])
    return InlineKeyboardMarkup(buttons)

def naming_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🤖 نام‌گذاری خودکار",
                callback_data="auto_name"
            )
        ],
        [
            InlineKeyboardButton(
                "✍️ نام‌گذاری دستی",
                callback_data="manual_name"
            )
        ]
    ])

# ---------------- نام اشتراک ----------------

def make_auto_name(update):
    user = update.effective_user

    if user.username:
        base = user.username
    else:
        base = user.first_name or "user"

    base = re.sub(r"[^a-zA-Z0-9_]", "", base)
    if not base:
        base = "user"

    while True:
        name = f"VEXORA_{base}-{random.randint(1000, 9999)}"

        con = db()
        cur = con.cursor()
        cur.execute(
            "SELECT id FROM orders WHERE config_name=?",
            (name,)
        )
        exists = cur.fetchone()
        con.close()

        if not exists:
            return name

# ---------------- شروع ربات ----------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "به ربات VEXORA VPN خوش آمدید 🌐\n\n"
        "از منوی پایین یکی از گزینه‌ها را انتخاب کنید.",
        reply_markup=MAIN_MENU
    )

# ---------------- خرید سرویس ----------------

async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "📦 لطفاً بسته اشتراک موردنظر خود را انتخاب کنید:",
        reply_markup=package_keyboard()
    )

async def package_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    key = query.data.replace("package_", "")
    if key not in PACKAGES:
        return

    name, price, days = PACKAGES[key]

    context.user_data["package"] = key

    await query.edit_message_text(
        f"بسته انتخابی: {name}\n"
        f"قیمت: {price:,} تومان\n"
        f"مدت: {days} روز\n\n"
        "حالا روش نام‌گذاری اشتراک را انتخاب کنید:",
        reply_markup=naming_keyboard()
    )

async def auto_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    package_key = context.user_data.get("package")
    if not package_key:
        await query.edit_message_text("لطفاً دوباره خرید سرویس را انتخاب کنید.")
        return

    config_name = make_auto_name(update)

    await finish_naming(update, context, config_name)

async def manual_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    context.user_data["waiting_name"] = True

    await query.edit_message_text(
        "✍️ لطفاً نام دلخواه اشتراک خود را ارسال کنید.\n\n"
        "نام باید بین 3 تا 30 کاراکتر باشد."
    )

async def finish_naming(update, context, config_name):
    package_key = context.user_data.get("package")

    if not package_key:
        return

    user = update.effective_user
    package_name, price, days = PACKAGES[package_key]

    order_id = create_order(
        user.id,
        user.username or user.first_name,
        package_name,
        price,
        days,
        config_name
    )

    context.user_data.clear()

    card_name = get_setting("card_name", DEFAULT_CARD_NAME)
    card_number = get_setting("card_number", DEFAULT_CARD_NUMBER)

    text = (
        f"✅ سفارش شما ثبت شد.\n\n"
        f"شماره سفارش: {order_id}\n"
        f"بسته: {package_name}\n"
        f"نام اشتراک: {config_name}\n"
        f"مبلغ: {price:,} تومان\n"
        f"مبلغ به ریال: {price * 10:,} ریال\n\n"
        f"💳 اطلاعات پرداخت:\n"
        f"نام صاحب کارت: {card_name}\n"
        f"شماره کارت: {card_number}\n\n"
        "پس از پرداخت، تصویر رسید را همین‌جا ارسال کنید."
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📋 کپی شماره کارت",
                copy_text=CopyTextButton(text=card_number)
            )
        ],
        [
            InlineKeyboardButton(
                "📋 کپی مبلغ تومان",
                copy_text=CopyTextButton(text=str(price))
            ),
            InlineKeyboardButton(
                "📋 کپی مبلغ ریال",
                copy_text=CopyTextButton(text=str(price * 10))
            )
        ]
    ])

    await update.effective_message.reply_text(
        text,
        reply_markup=keyboard
    )

# ---------------- دریافت نام دستی ----------------

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user = update.effective_user
    text = message.text.strip()

    if text == "🛒 خرید سرویس":
        await buy(update, context)
        return

    if text == "👤 پنل کاربری":
        await account(update, context)
        return

    if text == "🎧 ارتباط با پشتیبانی":
        context.user_data["support"] = True
        await message.reply_text("پیام خود را برای پشتیبانی ارسال کنید.")
        return

    if user.id == ADMIN_ID:
        admin_state = context.user_data.get("admin_state")

        if admin_state == "card_name":
            set_setting("card_name", text)
            context.user_data.clear()
            await message.reply_text("✅ نام صاحب کارت تغییر کرد.")
            return

        if admin_state == "card_number":
            if not text.isdigit() or len(text) != 16:
                await message.reply_text("شماره کارت باید ۱۶ رقم باشد.")
                return

            set_setting("card_number", text)
            context.user_data.clear()
            await message.reply_text("✅ شماره کارت تغییر کرد.")
            return

        if admin_state == "send_config":
            order_id = context.user_data.get("config_order")
            order = get_order(order_id) if order_id else None

            if not order:
                context.user_data.clear()
                await message.reply_text("سفارش پیدا نشد.")
                return

            try:
                await context.bot.send_message(
                    chat_id=order["user_id"],
                    text=(
                        "🎉 کانفیگ شما آماده است.\n\n"
                        f"نام اشتراک: {order['config_name']}\n\n"
                        f"اطلاعات کانفیگ:\n{text}"
                    )
                )
                update_order(order_id, "completed")
                context.user_data.clear()
                await message.reply_text("✅ کانفیگ برای مشتری ارسال شد.")
            except Exception:
                await message.reply_text("ارسال انجام نشد. ممکن است کاربر ربات را مسدود کرده باشد.")
            return

    if context.user_data.get("waiting_name"):
        if len(text) < 3 or len(text) > 30:
            await message.reply_text("نام باید بین 3 تا 30 کاراکتر باشد.")
            return

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", text):
            await message.reply_text(
                "لطفاً فقط از حروف انگلیسی، عدد، خط تیره و زیرخط استفاده کنید."
            )
            return

        context.user_data["waiting_name"] = False
        await finish_naming(update, context, text)
        return

    if context.user_data.get("support"):
        context.user_data["support"] = False

        await context.bot.send_message(
            ADMIN_ID,
            f"📩 پیام پشتیبانی جدید\n"
            f"کاربر: {user.first_name}\n"
            f"شناسه: {user.id}\n"
            f"نام کاربری: @{user.username or 'ندارد'}\n\n"
            f"پیام:\n{text}"
        )

        await message.reply_text("✅ پیام شما برای پشتیبانی ارسال شد.")
        return

# ---------------- پنل کاربری ----------------

async def account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    con = db()
    cur = con.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM orders WHERE user_id=?",
        (user.id,)
    )
    count = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM orders WHERE user_id=? AND status='completed'",
        (user.id,)
    )
    completed = cur.fetchone()[0]
    con.close()

    await update.message.reply_text(
        f"👤 پنل کاربری VEXORA\n\n"
        f"نام: {user.first_name}\n"
        f"نام کاربری: @{user.username or 'ندارد'}\n"
        f"شناسه کاربری: {user.id}\n\n"
        f"تعداد سفارش‌ها: {count}\n"
        f"سفارش‌های تکمیل‌شده: {completed}",
        reply_markup=MAIN_MENU
    )

# ---------------- دریافت رسید ----------------

async def receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    con = db()
    cur = con.cursor()
    cur.execute("""
        SELECT id FROM orders
        WHERE user_id=? AND status='waiting_payment'
        ORDER BY id DESC LIMIT 1
    """, (user.id,))
    result = cur.fetchone()
    con.close()

    if not result:
        await update.message.reply_text(
            "سفارش در انتظار پرداخت پیدا نشد. ابتدا خرید سرویس را انجام دهید."
        )
        return

    order_id = result[0]
    update_order(order_id, "receipt_sent")
    order = get_order(order_id)

    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=(
            f"🧾 رسید پرداخت جدید\n\n"
            f"شماره سفارش: {order_id}\n"
            f"کاربر: {order['username']}\n"
            f"شناسه: {order['user_id']}\n"
            f"بسته: {order['package']}\n"
            f"مبلغ: {order['amount']:,} تومان\n"
            f"نام اشتراک: {order['config_name']}"
        ),
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ تأیید پرداخت",
                    callback_data=f"approve_{order_id}"
                ),
                InlineKeyboardButton(
                    "❌ رد پرداخت",
                    callback_data=f"reject_{order_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    "📤 ارسال کانفیگ",
                    callback_data=f"send_{order_id}"
                )
            ]
        ])
    )

    await update.message.reply_text(
        "✅ رسید شما برای بررسی ارسال شد.",
        reply_markup=MAIN_MENU
    )

# ---------------- مدیریت سفارش ----------------

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        return

    action, order_id = query.data.split("_")
    order_id = int(order_id)
    order = get_order(order_id)

    if not order:
        await query.message.reply_text("سفارش پیدا نشد.")
        return

    if action == "approve":
        if order["status"] != "receipt_sent":
            await query.message.reply_text("این سفارش در وضعیت قابل تأیید نیست.")
            return

        update_order(order_id, "approved")
        await query.message.reply_text(
            f"✅ سفارش {order_id} تأیید شد. حالا می‌توانید کانفیگ را ارسال کنید."
        )
        await context.bot.send_message(
            order["user_id"],
            "✅ پرداخت شما تأیید شد.\nکانفیگ شما پس از آماده‌سازی ارسال می‌شود."
        )

    elif action == "reject":
        if order["status"] != "receipt_sent":
            await query.message.reply_text("این سفارش در وضعیت قابل رد نیست.")
            return

        update_order(order_id, "rejected")
        await query.message.reply_text(f"❌ سفارش {order_id} رد شد.")
        await context.bot.send_message(
            order["user_id"],
            "❌ رسید پرداخت شما تأیید نشد. لطفاً با پشتیبانی تماس بگیرید."
        )

    elif action == "send":
        if order["status"] != "approved":
            await query.message.reply_text("ابتدا باید پرداخت سفارش تأیید شود.")
            return

        context.user_data["config_order"] = order_id
        context.user_data["admin_state"] = "send_config"

        await query.message.reply_text(
            f"اطلاعات کانفیگ سفارش {order_id} را ارسال کنید:"
        )

# ---------------- پنل مدیریت ----------------

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("تغییر نام صاحب کارت", callback_data="change_card_name"),
        ],
        [
            InlineKeyboardButton("تغییر شماره کارت", callback_data="change_card_number"),
        ],
        [
            InlineKeyboardButton("مشاهده سفارش‌ها", callback_data="show_orders"),
        ],
    ])

    await update.message.reply_text(
        "⚙️ پنل مدیریت VEXORA",
        reply_markup=keyboard
    )

async def admin_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        return

    if query.data == "change_card_name":
        context.user_data["admin_state"] = "card_name"
        await query.message.reply_text("نام جدید صاحب کارت را ارسال کنید.")

    elif query.data == "change_card_number":
        context.user_data["admin_state"] = "card_number"
        await query.message.reply_text("شماره کارت ۱۶ رقمی جدید را ارسال کنید.")

    elif query.data == "show_orders":
        con = db()
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 20")
        orders = cur.fetchall()
        con.close()

        if not orders:
            await query.message.reply_text("هنوز سفارشی ثبت نشده است.")
            return

        for order in orders:
            await query.message.reply_text(
                f"سفارش: {order['id']}\n"
                f"کاربر: {order['username']}\n"
                f"بسته: {order['package']}\n"
                f"مبلغ: {order['amount']:,} تومان\n"
                f"نام اشتراک: {order['config_name']}\n"
                f"وضعیت: {order['status']}"
            )

# ---------------- اجرای ربات ----------------

def main():
    setup_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))

    app.add_handler(
        CallbackQueryHandler(package_selected, pattern=r"^package_")
    )
    app.add_handler(
        CallbackQueryHandler(auto_name, pattern=r"^auto_name$")
    )
    app.add_handler(
        CallbackQueryHandler(manual_name, pattern=r"^manual_name$")
    )
    app.add_handler(
        CallbackQueryHandler(admin_callback, pattern=r"^(approve|reject|send)_")
    )
    app.add_handler(
        CallbackQueryHandler(
            admin_menu_callback,
            pattern=r"^(change_card_name|change_card_number|show_orders)$"
        )
    )

    app.add_handler(MessageHandler(filters.PHOTO, receipt))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler)
    )

    print("VEXORA BOT IS RUNNING")
    app.run_polling()

if __name__ == "__main__":
    main()

