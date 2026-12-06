from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = "8770571466:AAEZBOlhgleVpeYVCSiUOC0QNrxqmnxWQ-c"
ADMIN_ID = 7103700512

PACKAGES = {
    "10": (65, 30),
    "20": (90, 30),
    "30": (110, 30),
    "50": (155, 30),
    "100": (250, 60),
}

orders = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton(f"{g} گیگ | {p} هزار تومان",
                              callback_data=f"buy_{g}")]
        for g, (p, d) in PACKAGES.items()
    ]
    await update.message.reply_text(
        "🚀 به فروشگاه VEXORA VPN خوش آمدید",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user

    if q.data.startswith("buy_"):
        g = q.data.split("_")[1]
        price, days = PACKAGES[g]
        orders[user.id] = {"gb": g, "price": price, "days": days}
        await q.message.reply_text(
            f"بسته {g} گیگ انتخاب شد.\n"
            f"قیمت: {price} هزار تومان\n"
            f"اعتبار: {days} روز\n\n"
            "شماره کارت واریز را از مدیر دریافت کنید.\n"
            "سپس تصویر رسید را همین‌جا ارسال کنید."
        )

async def receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id not in orders:
        return

    if ADMIN_ID == 0:
        await update.message.reply_text("فروشگاه هنوز توسط مدیر تنظیم نشده است.")
        return

    order = orders[user.id]
    caption = (
        f"🛒 سفارش جدید VEXORA\n"
        f"کاربر: {user.first_name}\n"
        f"شناسه: {user.id}\n"
        f"بسته: {order['gb']} گیگ\n"
        f"قیمت: {order['price']} هزار تومان"
    )
    await update.message.reply_text("رسید دریافت شد.")
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=caption
    )

async def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.PHOTO, receipt))
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    import asyncio
    await asyncio.Event().wait()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

