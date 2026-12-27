
from aiogram import Router, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import ADMIN_ID
from database import get_user, activate_user
from keyboards import main_menu

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):

    telegram_id = message.from_user.id

    # ADMIN: kalitsiz ham foydalanishi mumkin
    if telegram_id == ADMIN_ID:
        await state.clear()
        await message.answer(
            "Assalomu alaykum, admin!\n\n"
            "Yondaftar Bot boshqaruv paneliga xush kelibsiz.",
            reply_markup=main_menu()
        )
        return

    # Oldindan faollashtirilgan foydalanuvchi
    user = get_user(telegram_id)

    if user:
        await state.clear()
        await message.answer(
            "Yondaftar Bot ishga tayyor.",
            reply_markup=main_menu()
        )
        return

    # Yangi foydalanuvchi
    await state.set_state("activation:key")

    await message.answer(
        "Assalomu alaykum!\n\n"
        "Yondaftar Bot xizmatidan foydalanish uchun "
        "maxsus kalit talab qilinadi.\n\n"
        "🔑 Kalit olish: @manejiroff"
    )


# Aktivatsiya holatida faqat oddiy matnni kalit sifatida qabul qilish
# Buyruqlar (/newkey, /keys va boshqalar) kalit sifatida olinmaydi.
@router.message(
    StateFilter("activation:key"),
    F.text,
    ~F.text.startswith("/")
)
async def activation_key(message: Message, state: FSMContext):

    telegram_id = message.from_user.id

    # Admin hech qachon kalit kiritishga majbur emas
    if telegram_id == ADMIN_ID:
        await state.clear()
        await message.answer(
            "Admin sifatida tizimga kirdingiz.",
            reply_markup=main_menu()
        )
        return

    key = message.text.strip().upper()

    if not key:
        await message.answer("Kalitni yuboring.")
        return

    try:
        ok = activate_user(
            telegram_id,
            message.from_user.username,
            message.from_user.full_name,
            key
        )

    except Exception:
        await message.answer(
            "Texnik xatolik yuz berdi. Keyinroq qayta urinib ko‘ring."
        )
        return

    if not ok:
        await message.answer(
            "❌ Kalit noto‘g‘ri, ishlatilgan yoki bekor qilingan.\n"
            "Kalitni tekshirib qayta yuboring."
        )
        return

    await state.clear()

    await message.answer(
        "✅ Hisobingiz faollashtirildi!",
        reply_markup=main_menu()
    )
