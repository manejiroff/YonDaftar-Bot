from decimal import Decimal, InvalidOperation
from datetime import datetime
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from database import get_user, add_expense, get_expense, update_expense, delete_expense
from keyboards import confirm_kb, yes_no, main_menu
from config import TZ
from services.group_service import publish_expense, publish_change
from database import get_active_group

router = Router()


def parse_expense(text):
    lines=[x.strip() for x in text.strip().splitlines() if x.strip()]
    if len(lines) != 3: return None
    name, raw_amount, reason = lines
    raw_amount=raw_amount.lower().replace("рубль", "").replace("руб.", "").replace("руб", "").replace("₽", "").replace(" ", "").replace(",", ".")
    try: amount=Decimal(raw_amount)
    except InvalidOperation: return None
    if not name or not reason or not amount.is_finite() or amount <= 0 or amount > Decimal("999999999999.99"): return None
    return name[:120], amount.quantize(Decimal("0.01")), reason[:500]


def money(value): return f"{float(value):,.2f}".replace(",", " ").replace(".00", "")


def valid_user(tid): return get_user(tid)

@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear(); await message.answer("Amal bekor qilindi.", reply_markup=main_menu())

@router.message(Command("edit"))
async def edit_start(message: Message, state: FSMContext):
    user=valid_user(message.from_user.id)
    if not user: return
    await state.set_state("expense:edit_id")
    await message.answer("Tahrirlamoqchi bo‘lgan xarajat ID raqamini yuboring. Bekor qilish: /cancel")

@router.message(Command("delete"))
async def delete_start(message: Message, state: FSMContext):
    if not valid_user(message.from_user.id): return
    await state.set_state("expense:delete_id")
    await message.answer("O‘chirmoqchi bo‘lgan xarajat ID raqamini yuboring. Bekor qilish: /cancel")

@router.message(Command("delete_all"))
async def delete_all_start(message: Message, state: FSMContext):
    if not valid_user(message.from_user.id): return
    await state.set_state("expense:delete_all")
    await message.answer("⚠️ Barcha xarajatlaringiz butunlay o‘chiriladi. Bu amalni qaytarib bo‘lmaydi. Tasdiqlaysizmi?", reply_markup=yes_no("all"))

@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_(["📊 Hisobot", "⚙️ Sozlamalar", "✏️ Tahrirlash", "🗑 O‘chirish"]))
async def expense_text(message: Message, state: FSMContext):
    user=valid_user(message.from_user.id)
    if not user: return
    current=await state.get_state()
    if current == "expense:edit_id":
        if not message.text.strip().isdigit(): await message.answer("ID faqat raqam bo‘lishi kerak."); return
        row=get_expense(user["id"], int(message.text.strip()))
        if not row: await message.answer("Bunday xarajat topilmadi."); return
        await state.update_data(edit_id=row["id"]); await state.set_state("expense:edit_data")
        await message.answer(f"ID: #{row['id']}\n{row['person_name']}\n{money(row['amount'])} ₽\n{row['reason']}\n\nYangi ma'lumotni yuboring:\nIsm\nSumma\nSabab")
        return
    if current == "expense:edit_data":
        parsed=parse_expense(message.text)
        if not parsed: await message.answer("❌ Format noto‘g‘ri. Ism, summa va sababni uchta alohida qatorda yuboring."); return
        await state.update_data(new_expense=parsed); await state.set_state("expense:edit_confirm")
        data=await state.get_data(); name,amount,reason=data["new_expense"]
        await message.answer(f"Yangi ma'lumot:\nID: #{data['edit_id']}\n{name}\n{money(amount)} ₽\n{reason}", reply_markup=confirm_kb("edit")); return
    if current == "expense:delete_id":
        if not message.text.strip().isdigit(): await message.answer("ID faqat raqam bo‘lishi kerak."); return
        row=get_expense(user["id"],int(message.text.strip()))
        if not row: await message.answer("Bunday xarajat topilmadi."); return
        await state.update_data(delete_id=row["id"]); await state.set_state("expense:delete_confirm")
        await message.answer(f"ID: #{row['id']}\n{row['person_name']}\n{money(row['amount'])} ₽\n{row['reason']}\n\nHaqiqatan ham o‘chirmoqchimisiz?", reply_markup=yes_no("delete")); return
    if current in ("expense:delete_all", "expense:edit_confirm", "expense:delete_confirm", "expense:confirm"):
        return
    parsed=parse_expense(message.text)
    if not parsed:
        await message.answer("❌ Ma'lumot formati noto‘g‘ri.\n\nIsm\nSumma\nSabab\n\nMasalan:\nAsadbek\n10000\nAvans")
        return
    name,amount,reason=parsed
    preview_id = None
    from database import execute
    preview_id=execute("SELECT nextval(pg_get_serial_sequence('expenses','id')) AS id", fetch="one")["id"]
    await state.update_data(expense={"name":name,"amount":str(amount),"reason":reason,"preview_id":preview_id,"message_id":message.message_id})
    if user["save_mode"] == "auto":
        try: saved=add_expense(user["id"],name,amount,reason,message.message_id)
        except Exception:
            await message.answer("Bu xabar avval saqlangan yoki saqlashda xatolik yuz berdi."); return
        await message.answer(f"✅ Xarajat saqlandi.\n\nID: #{saved['id']}\n{name} — {money(amount)} ₽\nSabab: {reason}")
        delivered = await publish_expense(message.bot, user["id"], saved | {"person_name": name, "amount": amount, "reason": reason})
        if not delivered:
            group = get_active_group(user["id"])
            if not group:
                await message.answer("ℹ️ Telegram guruhingiz ulanmagan. Xarajatlar guruhga ham yuborilishi uchun /guruh buyrug‘i orqali guruhni ulang.")
            else:
                await message.answer("⚠️ Xarajat bazaga saqlandi, lekin guruhga yuborilmadi. Guruh sozlamalarini tekshiring.")
    else:
        await state.set_state("expense:confirm")
        now=datetime.now(TZ)
        await message.answer(f"📝 Yangi xarajat\n\nID: #{preview_id}\nIsm: {name}\nSumma: {money(amount)} ₽\nSabab: {reason}\nSana: {now:%d.%m.%Y}\nVaqt: {now:%H:%M}", reply_markup=confirm_kb())

@router.callback_query(F.data.in_(["expense:yes","expense:no","edit:yes","edit:no","delete:yes","delete:no","all:yes","all:no"]))
async def confirmations(call: CallbackQuery, state: FSMContext):
    user=get_user(call.from_user.id)
    if not user: await call.answer(); return
    data=await state.get_data(); action,choice=call.data.split(":")
    try:
        if action=="expense":
            if choice=="yes" and data.get("expense"):
                e=data["expense"]
                saved=add_expense(user["id"],e["name"],e["amount"],e["reason"],e["message_id"],e["preview_id"])
                await call.message.edit_text(f"✅ Xarajat saqlandi.\nID: #{saved['id']}\n{e['name']} — {money(e['amount'])} ₽\nSabab: {e['reason']}")
                delivered = await publish_expense(call.bot, user["id"], saved | {"person_name": e["name"], "amount": e["amount"], "reason": e["reason"]})
                if not delivered:
                    group = get_active_group(user["id"])
                    if not group:
                        await call.message.answer("ℹ️ Telegram guruhingiz ulanmagan. Guruhni ulash uchun /guruh buyrug‘ini yuboring.")
                    else:
                        await call.message.answer("⚠️ Xarajat bazaga saqlandi, lekin guruhga yuborilmadi. Guruh sozlamalarini tekshiring.")
            else: await call.message.edit_text("❌ Xarajat bekor qilindi.")
            await state.clear()
        elif action=="edit":
            if choice=="yes" and data.get("new_expense"):
                n,a,r=data["new_expense"]
                update_expense(user["id"],data["edit_id"],n,a,r)
                await call.message.edit_text(f"✅ #{data['edit_id']} yangilandi.")
                await publish_change(call.bot, user["id"], data["edit_id"], f"✏️ Yangi ma'lumot: {n} — {money(a)} ₽\nSabab: {r}")
            else: await call.message.edit_text("O‘zgarish bekor qilindi.")
            await state.clear()
        elif action=="delete":
            if choice=="yes":
                delete_expense(user["id"],data["delete_id"])
                await call.message.edit_text("🗑 Xarajat o‘chirildi.")
                await publish_change(call.bot, user["id"], data["delete_id"], "🗑 Ushbu xarajat bazadan o‘chirildi.")
            else: await call.message.edit_text("O‘chirish bekor qilindi.")
            await state.clear()
        elif action=="all":
            if choice=="yes":
                from database import execute
                execute("DELETE FROM expenses WHERE user_id=%s",(user["id"],))
                await call.message.edit_text("Barcha xarajatlar o‘chirildi.")
                await publish_change(call.bot, user["id"], "*", "🗑 Foydalanuvchining barcha xarajatlari bazadan o‘chirildi.")
            else: await call.message.edit_text("Amal bekor qilindi.")
            await state.clear()
    except Exception:
        await call.message.answer("Amalni bajarishda xatolik. Qayta tekshirib ko‘ring.")
    await call.answer()
