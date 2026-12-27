from datetime import datetime, timedelta, time
from decimal import Decimal
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from database import get_user, report_expenses, list_expenses
from keyboards import report_kb
from services.pdf_service import create_pdf
from config import TZ
import os

router=Router()
PERIODS={"bugun":"Bugun","3kun":"Oxirgi 3 kalendar kun","1hafta":"Oxirgi 7 kun","15kun":"Oxirgi 15 kun","1oy":"Oxirgi 30 kun","butun_davr":"Butun davr"}
COMMANDS={"bugun":"bugun","3kun":"3kun","1hafta":"1hafta","15kun":"15kun","1oy":"1oy","butun_davr":"butun_davr"}

def since_for(period):
    now=datetime.now(TZ)
    if period=="bugun": return datetime.combine(now.date(),time.min,tzinfo=TZ)
    if period=="3kun": return datetime.combine(now.date()-timedelta(days=2),time.min,tzinfo=TZ)
    if period=="1hafta": return now-timedelta(days=7)
    if period=="15kun": return now-timedelta(days=15)
    if period=="1oy": return now-timedelta(days=30)
    return None

def fmt_money(v): return f"{float(v):,.2f}".replace(","," ").replace(".00","")

def render(rows, period, page=0):
    chunk=rows[page*15:(page+1)*15]
    if not chunk: return "Bu davrda xarajatlar mavjud emas."
    lines=[f"📊 {PERIODS[period]} hisoboti",""]
    for r in chunk:
        dt=r["created_at"].astimezone(TZ).strftime("%d.%m.%Y %H:%M")
        lines.append(f"#{r['id']} | {dt}\n{r['person_name']} — {fmt_money(r['amount'])} ₽\nSabab: {r['reason']}")
    total=sum((Decimal(str(r["amount"])) for r in rows),Decimal("0"))
    lines += ["",f"Jami: {fmt_money(total)} ₽",f"Sahifa: {page+1}/{max(1,(len(rows)+14)//15)}"]
    return "\n".join(lines)

async def send_report(message, period):
    user=get_user(message.from_user.id)
    if not user: return
    rows=report_expenses(user["id"],since_for(period))
    if not rows: await message.answer("Bu davrda xarajatlar mavjud emas."); return
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️",callback_data=f"page:{period}:0"),InlineKeyboardButton(text="➡️",callback_data=f"page:{period}:1")],[InlineKeyboardButton(text="📄 PDF olish",callback_data=f"pdf:{period}")]])
    await message.answer(render(rows,period),reply_markup=kb)

for cmd,period in COMMANDS.items():
    async def handler(message: Message, p=period): await send_report(message,p)
    router.message.register(handler,Command(cmd))

@router.callback_query(F.data.startswith("page:"))
async def page(call: CallbackQuery):
    _,period,page_s=call.data.split(":"); page_no=int(page_s)
    user=get_user(call.from_user.id)
    if not user: await call.answer(); return
    rows=report_expenses(user["id"],since_for(period))
    max_page=max(0,(len(rows)-1)//15); page_no=max(0,min(page_no,max_page))
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️",callback_data=f"page:{period}:{max(0,page_no-1)}"),InlineKeyboardButton(text="➡️",callback_data=f"page:{period}:{min(max_page,page_no+1)}")],[InlineKeyboardButton(text="📄 PDF olish",callback_data=f"pdf:{period}")]])
    await call.message.edit_text(render(rows,period,page_no),reply_markup=kb); await call.answer()

@router.callback_query(F.data.startswith("pdf:"))
async def pdf(call: CallbackQuery):
    user=get_user(call.from_user.id)
    if not user: await call.answer(); return
    period=call.data.split(":",1)[1]
    rows=report_expenses(user["id"],since_for(period))
    if not rows: await call.answer("Bu davrda xarajatlar yo‘q.",show_alert=True); return
    total=sum((Decimal(str(r["amount"])) for r in rows),Decimal("0"))
    path=create_pdf(rows,PERIODS.get(period,"Butun davr"),total)
    try: await call.message.answer_document(FSInputFile(path,filename="yondaftar_hisobot.pdf"))
    finally:
        if os.path.exists(path): os.remove(path)
    await call.answer()
