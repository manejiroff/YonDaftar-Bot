
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import (
    BotCommand,
    BotCommandScopeDefault,
    BotCommandScopeChat,
)
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ADMIN_ID
from database import init_db

from handlers import (
    start,
    admin,
    expenses,
    reports,
    settings,
    groups,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger(__name__)


# Oddiy foydalanuvchilar uchun komandalar
USER_COMMANDS = [
    BotCommand(command="start", description="Botni boshlash"),
    BotCommand(command="settings", description="Sozlamalar"),
    BotCommand(command="bugun", description="Bugungi hisobot"),
    BotCommand(command="3kun", description="3 kunlik hisobot"),
    BotCommand(command="1hafta", description="Haftalik hisobot"),
    BotCommand(command="15kun", description="15 kunlik hisobot"),
    BotCommand(command="1oy", description="Oylik hisobot"),
    BotCommand(command="butun_davr", description="Barcha xarajatlar"),
    BotCommand(command="edit", description="Xarajatni tahrirlash"),
    BotCommand(command="delete", description="Xarajatni o'chirish"),
    BotCommand(command="delete_all", description="Barcha xarajatlarni o'chirish"),
    BotCommand(command="guruh", description="Telegram guruhni ulash"),
]


# Admin uchun umumiy + admin komandalar
ADMIN_COMMANDS = USER_COMMANDS + [
    BotCommand(command="newkey", description="Yangi kalit yaratish"),
    BotCommand(command="keys", description="Kalitlar ro'yxati"),
    BotCommand(command="revoke", description="Kalitni bekor qilish"),
    BotCommand(command="users", description="Faol foydalanuvchilar"),
]


async def setup_commands(bot: Bot):
    # Barcha foydalanuvchilar uchun
    await bot.set_my_commands(
        USER_COMMANDS,
        scope=BotCommandScopeDefault()
    )

    # Faqat admin Telegram akkaunti uchun
    await bot.set_my_commands(
        ADMIN_COMMANDS,
        scope=BotCommandScopeChat(chat_id=ADMIN_ID)
    )

    logger.info("Telegram komandalar menyusi sozlandi")


async def main():
    logger.info("Yondaftar Bot ishga tushmoqda...")

    # Database jadvallarini yaratish
    init_db()
    logger.info("PostgreSQL tayyor")

    bot = Bot(token=BOT_TOKEN)

    dp = Dispatcher(storage=MemoryStorage())

    # Handlerlarni ulash
    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(expenses.router)
    dp.include_router(reports.router)
    dp.include_router(settings.router)
    dp.include_router(groups.router)

    try:
        # Telegram komandalarini o'rnatish
        await setup_commands(bot)

        logger.info("Admin ID: %s", ADMIN_ID)
        logger.info("Bot polling boshlanmoqda...")

        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )

    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
