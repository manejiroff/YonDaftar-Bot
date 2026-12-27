from aiogram import Router, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from database import get_user, activate_user
from keyboards import main_menu

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    user = get_user(message.from_user.id)
    if user:
        await state.clear()
        await message.answer("Yondaftar Bot ishga tayyor.", reply_markup=main_menu())
        return
    await state.set_state("activation:key")
    await message.answer(
        "Assalomu alaykum!\n\nYondaftar Bot xizmatidan foydalanish uchun maxsus kalit talab qilinadi.\n\n🔑 Kalit olish: @manejiroff")


@router.message(StateFilter("activation:key"), F.text)
async def activation_key(message: Message, state: FSMContext):
    if await state.get_state() != "activation:key":
        return
    key = message.text.strip().upper()
    try:
        ok = activate_user(message.from_user.id, message.from_user.username, message.from_user.full_name, key)
    except Exception:
        await message.answer("Texnik xatolik yuz berdi. Keyinroq qayta urinib ko‘ring.")
        return
    if not ok:
        await message.answer("❌ Kalit noto‘g‘ri, ishlatilgan yoki bekor qilingan. Kalitni tekshirib qayta yuboring.")
        return
    await state.clear()
    await message.answer("✅ Hisobingiz faollashtirildi.", reply_markup=main_menu())
