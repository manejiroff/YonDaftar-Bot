import secrets, string
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from config import ADMIN_ID, TZ
from database import execute

router = Router()

def is_admin(message):
    return message.from_user.id == ADMIN_ID

@router.message(Command("newkey"))
async def newkey(message: Message):
    if not is_admin(message): return
    alphabet = string.ascii_uppercase + string.digits
    while True:
        key = "YD-" + ''.join(secrets.choice(alphabet) for _ in range(4)) + "-" + ''.join(secrets.choice(alphabet) for _ in range(4))
        try:
            execute("INSERT INTO access_keys(key) VALUES(%s)", (key,))
            break
        except Exception:
            continue
    await message.answer(f"🔑 Yangi kalit:\n<code>{key}</code>", parse_mode="HTML")

@router.message(Command("keys"))
async def keys(message: Message):
    if not is_admin(message): return
    rows = execute("SELECT * FROM access_keys ORDER BY id DESC LIMIT 50", fetch="all")
    if not rows:
        await message.answer("Kalitlar mavjud emas."); return
    lines=[]
    for r in rows:
        status = "bekor qilingan" if r["is_revoked"] else (f"ishlatilgan: {r['used_by']}" if r["is_used"] else "ishlatilmagan")
        lines.append(f"{r['key']} | {r['created_at'].astimezone(TZ):%d.%m.%Y} | {status}")
    await message.answer("\n".join(lines))

@router.message(Command("revoke"))
async def revoke(message: Message):
    if not is_admin(message): return
    parts = message.text.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Foydalanish: /revoke YD-XXXX-XXXX"); return
    count = execute("UPDATE access_keys SET is_revoked=TRUE WHERE key=%s AND is_used=FALSE AND is_revoked=FALSE", (parts[1].strip().upper(),))
    await message.answer("✅ Kalit bekor qilindi." if count else "Kalit topilmadi yoki allaqachon ishlatilgan/bekor qilingan.")

@router.message(Command("users"))
async def users(message: Message):
    if not is_admin(message): return
    rows=execute("SELECT telegram_id,full_name,username,activated_at FROM users ORDER BY activated_at DESC", fetch="all")
    if not rows:
        await message.answer("Faol foydalanuvchilar yo‘q."); return
    text="👥 Faol foydalanuvchilar:\n\n"+"\n".join(f"{r['full_name']} | {r['telegram_id']} | @{r['username'] or '-'}" for r in rows[:80])
    await message.answer(text)
