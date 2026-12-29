from config import TZ
from database import get_active_group


def format_expense(expense, heading="📒 YONDAFTAR | XARAJAT"):
    created = expense["created_at"].astimezone(TZ)
    amount = f'{float(expense["amount"]):,.2f}'.replace(",", " ").replace(".00", "")
    return (
        f"{heading}\n\n"
        f"🆔 ID: #{expense['id']}\n"
        f"👤 Ishchi: {expense['person_name']}\n"
        f"💰 Summa: {amount} ₽\n"
        f"📝 Sabab: {expense['reason']}\n"
        f"📅 Sana: {created:%d.%m.%Y}\n"
        f"🕒 Vaqt: {created:%H:%M}"
    )


async def send_to_user_group(bot, user_id, text):
    group = get_active_group(user_id)
    if not group:
        return False
    try:
        await bot.send_message(group["chat_id"], text)
        return True
    except Exception:
        # Asosiy xarajat saqlanganicha qoladi; guruh muammosi alohida loglanadi.
        import logging
        logging.exception("Guruhga xabar yuborilmadi: user_id=%s", user_id)
        return False


async def publish_expense(bot, user_id, expense):
    return await send_to_user_group(bot, user_id, format_expense(expense))


async def publish_change(bot, user_id, expense_id, description):
    return await send_to_user_group(
        bot,
        user_id,
        f"📌 YONDAFTAR | O'ZGARISH\n\n🆔 Xarajat: #{expense_id}\n{description}"
    )
