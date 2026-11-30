import os
import re
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN") or "9202741756:AAESovPA4vZt6QbI31jgynlzbHHHHdsrCpI"
ADMIN_ID = int(os.getenv("ADMIN_ID") or "123456789")

bot = telebot.TeleBot(TOKEN)

# Har bir foydalanuvchi qaysi bosqichda turganini saqlovchi lug'at
user_sessions = {}


def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(
        types.KeyboardButton("🛒 Buyurtma berish"),
        types.KeyboardButton("📋 Xizmatlar")
    )
    markup.row(types.KeyboardButton("💬 Savol / Murojaat"))
    return markup


def start_inline_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🛒 Yangi buyurtma boshlash", callback_data="start_order"),
        types.InlineKeyboardButton("❌ Bekor qilish", callback_data="cancel_order")
    )
    return markup


def type_inline_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🤖 Telegram Bot", callback_data="type_Telegram Bot"),
        types.InlineKeyboardButton("🌐 Web / Mini-o'yin", callback_data="type_Web / Mini-o'yin"),
        types.InlineKeyboardButton("🛠️ Kodni moslash", callback_data="type_Kodni moslash"),
        types.InlineKeyboardButton("❌ Bekor qilish", callback_data="cancel_order")
    )
    return markup


@bot.message_handler(commands=["start"])
def cmd_start(message):
    user_sessions.pop(message.from_user.id, None)
    text = (
        "Assalomu alaykum! <b>Dasturchi Bola</b> botiga xush kelibsiz 👋\n\n"
        "Kerakli bo'limni tanlang yoki murojaatingizni yozib qoldiring:"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=main_menu())


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    data = call.data

    bot.answer_callback_query(call.id)

    if data == "start_order":
        user_sessions[user_id] = {"step": "choose_type"}
        bot.send_message(
            chat_id,
            "1-qadam: Qanday yo'nalishda buyurtma bermoqchisiz?",
            reply_markup=type_inline_keyboard()
        )
        return

    if data.startswith("type_"):
        selected_type = data.replace("type_", "", 1)
        user_sessions[user_id] = {
            "step": "ask_name",
            "service_type": selected_type
        }
        bot.send_message(
            chat_id,
            f"Tanlandi: <b>{selected_type}</b> ✅\n\n"
            "2-qadam: <b>Ismingizni</b> yozib yuboring:",
            parse_mode="HTML"
        )
        return

    if data == "cancel_order":
        user_sessions.pop(user_id, None)
        bot.send_message(
            chat_id,
            "Jarayon bekor qilindi.",
            reply_markup=main_menu()
        )


@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = (message.text or "").strip()

    # 1. Admin xabarga REPLY qilib mijozga javob yuborsa
    if user_id == ADMIN_ID and message.reply_to_message:
        replied_text = message.reply_to_message.text or ""
        match = re.search(r"ID:\s*(\d+)", replied_text)
        if match:
            target_user_id = int(match.group(1))
            try:
                bot.send_message(
                    target_user_id,
                    f"📩 <b>Admindan javob:</b>\n\n{text}",
                    parse_mode="HTML"
                )
                bot.reply_to(message, "✅ Javob mijozga yuborildi!")
            except Exception as e:
                bot.reply_to(message, f"⚠️ Yuborib bo'lmadi: {e}")
        else:
            bot.reply_to(message, "⚠️ Bu xabarda mijoz ID topilmadi.")
        return

    # 2. Agar foydalanuvchi buyurtma bosqichida bo'lsa
    session = user_sessions.get(user_id)
    if session:
        step = session.get("step")

        if step == "choose_type":
            bot.send_message(
                chat_id,
                "Iltimos, yuqoridagi tugmalardan birini tanlang:",
                reply_markup=type_inline_keyboard()
            )
            return

        if step == "ask_name":
            if len(text) < 2:
                bot.send_message(chat_id, "Ism juda qisqa ko'rinadi. Ismingizni kiriting:")
                return
            session["name"] = text
            session["step"] = "ask_phone"
            bot.send_message(
                chat_id,
                "3-qadam: <b>Telefon raqamingizni</b> yozing (masalan: +998 90 123 45 67):",
                parse_mode="HTML"
            )
            return

        if step == "ask_phone":
            if len(text) < 7:
                bot.send_message(chat_id, "Telefon raqamni to'liqroq kiriting:")
                return
            session["phone"] = text
            session["step"] = "ask_details"
            bot.send_message(
                chat_id,
                "4-qadam: Buyurtma haqida <b>qisqacha ma'lumot</b> yozing:",
                parse_mode="HTML"
            )
            return

        if step == "ask_details":
            session["details"] = text
            username = f"@{message.from_user.username}" if message.from_user.username else "Username yo'q"

            admin_report = (
                "🆕 <b>YANGI BUYURTMA!</b>\n\n"
                f"📌 <b>Yo'nalish:</b> {session.get('service_type')}\n"
                f"👤 <b>Ism:</b> {session.get('name')}\n"
                f"📞 <b>Telefon:</b> {session.get('phone')}\n"
                f"🔗 <b>Username:</b> {username}\n"
                f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
                f"📝 <b>Tafsilot:</b>\n{session.get('details')}\n\n"
                "<i>Javob berish uchun shu xabarga Reply qiling.</i>"
            )

            try:
                bot.send_message(ADMIN_ID, admin_report, parse_mode="HTML")
                bot.send_message(
                    chat_id,
                    "✅ <b>Buyurtmangiz qabul qilindi!</b> Tez orada bog'lanamiz.",
                    parse_mode="HTML",
                    reply_markup=main_menu()
                )
            except Exception as e:
                bot.send_message(
                    chat_id,
                    "⚠️ Adminga yuborishda xatolik yuz berdi.",
                    reply_markup=main_menu()
                )
                print("Xato:", e)

            user_sessions.pop(user_id, None)
            return

    # 3. Pastki menyu tugmalari
    if text == "📋 Xizmatlar":
        services_text = (
            "📋 <b>Xizmatlar:</b>\n\n"
            "• Telegram botlar yasash\n"
            "• Mini-saytlar va interaktiv o'yinlar\n"
            "• Tayyor kodlarni sizga moslab sozlash"
        )
        bot.send_message(chat_id, services_text, parse_mode="HTML", reply_markup=main_menu())
        return

    if text == "🛒 Buyurtma berish":
        bot.send_message(
            chat_id,
            "Buyurtmani bosqichma-bosqich rasmiylashtirish uchun quyidagi tugmani bosing:",
            reply_markup=start_inline_keyboard()
        )
        return

    if text == "💬 Savol / Murojaat":
        bot.send_message(
            chat_id,
            "💬 Savol yoki murojaatingizni yozing — adminga yuboraman:",
            reply_markup=main_menu()
        )
        return

    # 4. Oddiy savol yoki murojaatni adminga yuborish
    user = message.from_user
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "Noma'lum"
    username = f"@{user.username}" if user.username else "Username yo'q"

    admin_msg = (
        "📩 <b>Yangi murojaat!</b>\n\n"
        f"👤 <b>Ism:</b> {full_name}\n"
        f"🔗 <b>Username:</b> {username}\n"
        f"🆔 <b>ID:</b> <code>{user.id}</code>\n"
        f"💬 <b>Matn:</b>\n{text}\n\n"
        "<i>Javob berish uchun shu xabarga Reply qiling.</i>"
    )

    try:
        bot.send_message(ADMIN_ID, admin_msg, parse_mode="HTML")
        bot.reply_to(message, "✅ Murojaatingiz adminga yuborildi!")
    except Exception as e:
        bot.reply_to(message, "⚠️ Xabarni yuborishda xatolik yuz berdi.")
        print("Xato:", e)


if __name__ == "__main__":
    print("Bot ishga tushdi...")
    bot.infinity_polling(skip_pending=True)
