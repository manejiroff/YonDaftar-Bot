from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import get_user, execute
from keyboards import settings_kb

router=Router()

@router.message(Command("settings"))
async def settings(message: Message):
    user=get_user(message.from_user.id)
    if user: await message.answer("⚙️ Sozlamalar",reply_markup=settings_kb(user))

@router.callback_query(F.data=="setting:language")
async def language(call: CallbackQuery):
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="O‘zbekcha",callback_data="lang:uz"),InlineKeyboardButton(text="Русский",callback_data="lang:ru")]])
    await call.message.edit_reply_markup(reply_markup=kb); await call.answer()

@router.callback_query(F.data.startswith("lang:"))
async def set_language(call: CallbackQuery):
    lang=call.data.split(":")[1]
    if lang not in ("uz","ru"): await call.answer(); return
    execute("UPDATE users SET language=%s WHERE telegram_id=%s",(lang,call.from_user.id))
    user=get_user(call.from_user.id)
    await call.message.edit_text("⚙️ Sozlamalar",reply_markup=settings_kb(user)); await call.answer("Saqlandi")

@router.callback_query(F.data=="setting:mode")
async def mode(call: CallbackQuery):
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Manual",callback_data="mode:manual"),InlineKeyboardButton(text="Auto",callback_data="mode:auto")]])
    await call.message.edit_reply_markup(reply_markup=kb); await call.answer()

@router.callback_query(F.data.startswith("mode:"))
async def set_mode(call: CallbackQuery):
    mode=call.data.split(":")[1]
    if mode not in ("manual","auto"): await call.answer(); return
    execute("UPDATE users SET save_mode=%s WHERE telegram_id=%s",(mode,call.from_user.id))
    user=get_user(call.from_user.id)
    await call.message.edit_text("⚙️ Sozlamalar",reply_markup=settings_kb(user)); await call.answer("Saqlandi")
