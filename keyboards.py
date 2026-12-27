from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def main_menu():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📊 Hisobot"), KeyboardButton(text="⚙️ Sozlamalar")],[KeyboardButton(text="✏️ Tahrirlash"), KeyboardButton(text="🗑 O‘chirish")]], resize_keyboard=True)


def confirm_kb(prefix="expense"):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Saqlash", callback_data=f"{prefix}:yes"),InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"{prefix}:no")]])


def yes_no(prefix):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Ha",callback_data=f"{prefix}:yes"),InlineKeyboardButton(text="❌ Yo‘q",callback_data=f"{prefix}:no")]])


def report_kb(period):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📄 PDF olish",callback_data=f"pdf:{period}")]])


def settings_kb(user):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"Til: {'O‘zbekcha' if user['language']=='uz' else 'Русский'}",callback_data="setting:language")],
        [InlineKeyboardButton(text=f"Saqlash: {'Manual' if user['save_mode']=='manual' else 'Auto'}",callback_data="setting:mode")]
    ])
