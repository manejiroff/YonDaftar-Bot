import os
import tempfile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import mm
from xml.sax.saxutils import escape
from config import TZ

FONT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "DejaVuSans.ttf")
pdfmetrics.registerFont(TTFont("DejaVu", FONT))


def create_pdf(rows, period_label, total):
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    doc = SimpleDocTemplate(path, pagesize=landscape(A4), rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="UzTitle", parent=styles["Title"], fontName="DejaVu", alignment=TA_CENTER, fontSize=17, leading=22))
    styles.add(ParagraphStyle(name="Uz", parent=styles["Normal"], fontName="DejaVu", fontSize=8, leading=11))
    story = [Paragraph("YONDAFTAR BOT", styles["UzTitle"]), Paragraph("XARAJATLAR HISOBOTI", styles["UzTitle"]), Spacer(1, 8)]
    story += [Paragraph(f"Hisobot davri: {period_label}", styles["Uz"]), Paragraph(f"Yaratilgan sana: {__import__('datetime').datetime.now(TZ).strftime('%d.%m.%Y %H:%M')}", styles["Uz"]), Spacer(1, 10)]
    data = [["ID", "Sana", "Ism", "Sabab", "Summa (RUB)"]]
    for r in rows:
        dt = r["created_at"].astimezone(TZ).strftime("%d.%m.%Y %H:%M")
        data.append([f"#{r['id']}", dt, escape(str(r["person_name"])), escape(str(r["reason"])), f"{float(r['amount']):,.2f}".replace(","," ")])
    table = Table(data, repeatRows=1, colWidths=[18*mm,38*mm,42*mm,115*mm,32*mm])
    table.setStyle(TableStyle([("FONTNAME",(0,0),(-1,-1),"DejaVu"),("FONTSIZE",(0,0),(-1,-1),8),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#263445")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#cbd2d9")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f3f6f8")]),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ALIGN",(-1,1),(-1,-1),"RIGHT"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story += [table, Spacer(1, 12), Paragraph(f"<b>Jami xarajat: {float(total):,.2f} RUB</b>".replace(","," "), styles["Uz"])]
    doc.build(story)
    return path
