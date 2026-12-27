import os
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID_RAW = os.getenv("ADMIN_ID", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
TIMEZONE_NAME = os.getenv("TIMEZONE", "Europe/Moscow").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN .env yoki Railway Variables ichida berilmagan")
if not ADMIN_ID_RAW.isdigit():
    raise RuntimeError("ADMIN_ID musbat Telegram ID bo‘lishi kerak")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL .env yoki Railway Variables ichida berilmagan")

ADMIN_ID = int(ADMIN_ID_RAW)
TZ = ZoneInfo(TIMEZONE_NAME)
