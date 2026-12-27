# Yondaftar Bot

Telegram orqali qurilish xarajatlarini qayd etish uchun sodda bot. Python, Aiogram 3 va PostgreSQL ishlatadi.

## Lokal ishga tushirish

1. Python 3.11+ o‘rnating.
2. PostgreSQL database yarating.
3. `.env.example` faylidan `.env` nusxa oling va `BOT_TOKEN`, `ADMIN_ID`, `DATABASE_URL` qiymatlarini kiriting.
4. Kutubxonalarni o‘rnating: `pip install -r requirements.txt`
5. Botni ishga tushiring: `python main.py`

## Railway deploy

1. Railway'da yangi project oching.
2. PostgreSQL service qo‘shing.
3. GitHub repository'ni alohida service sifatida ulang.
4. Bot service Variables ichida quyidagilarni kiriting:
   - `BOT_TOKEN`: BotFather tokeni
   - `ADMIN_ID`: administrator Telegram ID
   - `DATABASE_URL`: Railway PostgreSQL service'ning `DATABASE_URL` reference qiymati
   - `TIMEZONE`: `Europe/Moscow`
5. Start Command: `python main.py`
6. Deploy qiling. Webhook yoki domen kerak emas. Railway service restart siyosatini `ON_FAILURE` yoki `ALWAYS` qilib qo‘ying.

Railway PostgreSQL odatda `postgresql://...` ko‘rinishidagi URL beradi. `psycopg2` bu formatni to‘g‘ridan-to‘g‘ri qabul qiladi.

## Buyruqlar

- `/start` - kirish / faollashtirish
- `/newkey`, `/keys`, `/revoke YD-XXXX-XXXX`, `/users` - admin buyruqlari
- `/bugun`, `/3kun`, `/1hafta`, `/15kun`, `/1oy`, `/butun_davr` - hisobot
- `/edit`, `/delete`, `/delete_all`, `/cancel` - yozuvlarni boshqarish
- `/settings` - til va saqlash rejimi

## Xarajat formati

```text
Asadbek
10000
Avans
```

Har bir maydon alohida qatorda yuboriladi. Summa RUB deb olinadi.

## Backup

Railway PostgreSQL uchun Railway dashboard'dagi Backups/PITR imkoniyatlarini yoqing (tarifga qarab mavjudligi farq qiladi). Qo‘lda backup olish uchun PostgreSQL'ga ulangan kompyuterda:

```bash
pg_dump "$DATABASE_URL" --format=custom --file=yondaftar_backup.dump
```

Tiklash:

```bash
pg_restore --clean --if-exists --dbname "$DATABASE_URL" yondaftar_backup.dump
```

Backup faylini bot repository'siga joylamang; xavfsiz joyda saqlang.

## Muhim eslatma

Hozirgi versiyada Aiogram FSM holatlari RAM'da saqlanadi. Bot qayta ishga tushsa, ayni paytda ochiq turgan tasdiqlash/tahrirlash dialogi bekor bo‘ladi, ammo PostgreSQL'dagi saqlangan xarajatlar va sozlamalar saqlanib qoladi. Tasdiqlanmagan xarajatlar database'ga yozilmaydi.
