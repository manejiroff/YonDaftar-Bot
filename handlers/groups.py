import secrets
import string
import asyncio
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from database import (
    get_user,
    get_active_group,
    create_group_link_token,
    link_group,
    get_expenses_for_group_sync,
)
from services.group_service import format_expense

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("guruh"))
async def group_help(message: Message):
    if message.chat.type != "private":
        await message.answer("Guruhni ulash bo‘yicha kodni bot bilan shaxsiy chatda oling: /guruh")
        return
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Avval /start orqali hisobingizni faollashtiring.")
        return
    existing = get_active_group(user["id"])
    if existing:
        await message.answer(
            f"✅ Guruh ulangan: {existing['group_title']}\n\n"
            "Boshqa guruhga ko‘chirish uchun yangi ulash kodini oling."
        )
    alphabet = string.ascii_uppercase + string.digits
    token = "YG-" + "".join(secrets.choice(alphabet) for _ in range(8))
    create_group_link_token(user["id"], token)
    await message.answer(
        "🔗 <b>Guruhni ulash</b>\n\n"
        "1. Telegram'da o‘zingiz uchun guruh yarating.\n"
        "2. Yondaftar Bot'ni guruhga qo‘shing.\n"
        "3. Botga xabar yuborish huquqini bering (administrator qilish tavsiya etiladi).\n"
        "4. Guruhda quyidagi buyruqni yuboring:\n\n"
        f"<code>/ulash {token}</code>\n\n"
        "Kod 20 daqiqa amal qiladi. Guruhda bu buyruqni faqat guruh administratori yuborishi mumkin.",
        parse_mode="HTML"
    )


@router.message(Command("ulash"))
async def link_group_command(message: Message):
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("Bu buyruqni ulanishi kerak bo‘lgan guruh ichida yuboring.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Foydalanish: /ulash YG-XXXXXXXX")
        return
    token = parts[1].strip().upper()

    try:
        member = await message.bot.get_chat_member(message.chat.id, message.from_user.id)
        if member.status not in ("creator", "administrator"):
            await message.answer("Guruhni faqat guruh egasi yoki administratori ulashi mumkin.")
            return
        bot_member = await message.bot.get_chat_member(message.chat.id, message.bot.id)
        if bot_member.status not in ("administrator", "creator"):
            await message.answer("Botga avval administrator huquqini bering, keyin /ulash buyrug‘ini qayta yuboring.")
            return
    except Exception:
        await message.answer("Guruh huquqlarini tekshirib bo‘lmadi. Bot guruhda mavjudligini va administratorligini tekshiring.")
        return

    from database import execute
    owner = execute(
        "SELECT u.id,u.telegram_id FROM group_link_tokens t JOIN users u ON u.id=t.user_id WHERE t.token=%s AND t.used_at IS NULL AND t.expires_at>NOW()",
        (token,), "one"
    )
    if not owner:
        await message.answer("❌ Kod noto‘g‘ri yoki muddati tugagan. Bot bilan shaxsiy chatda /guruh yuborib yangi kod oling.")
        return

    try:
        ok = link_group(owner["id"], message.chat.id, message.chat.title or "Yondaftar guruhi", token)
    except Exception:
        logger.exception("Guruhni ulashda DB xatosi")
        await message.answer("Guruhni ulashda texnik xatolik yuz berdi.")
        return
    if not ok:
        await message.answer("Kod ishlatilgan yoki muddati tugagan. Yangi kod oling.")
        return

    await message.answer("✅ Guruh muvaffaqiyatli ulandi. Eski xarajatlarni yuborishni boshlayapman.")
    expenses = get_expenses_for_group_sync(owner["id"])
    if not expenses:
        await message.answer("Hozircha eski xarajatlar mavjud emas. Yangi xarajatlar avtomatik yuboriladi.")
        return

    sent = 0
    failed = False
    # Telegram guruh limitlariga yaqinlashmaslik uchun 5 ta yozuvni bitta xabarga jamlaymiz.
    for start in range(0, len(expenses), 5):
        batch = expenses[start:start + 5]
        text = "📚 YONDAFTAR | ESKI XARAJATLAR\n\n" + "\n\n──────────────\n\n".join(
            format_expense(expense, "🧾 XARAJAT") for expense in batch
        )
        try:
            await message.bot.send_message(message.chat.id, text)
            sent += len(batch)
            if start + 5 < len(expenses):
                await asyncio.sleep(3.1)
        except Exception:
            failed = True
            logger.exception("Eski xarajatlar guruhga yuborishda xato, offset=%s", start)
            break
    if failed:
        await message.answer(f"⚠️ Sinxronlash to‘liq tugamadi. {sent}/{len(expenses)} ta yozuv yuborildi. Asosiy ma'lumotlar bazada saqlangan.")
    else:
        await message.answer(f"✅ Sinxronlash tugadi. {sent} ta eski xarajat yuborildi. Keyingi xarajatlar avtomatik yuboriladi.")
