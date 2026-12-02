# Ustoz AI

Telegram orqali o'qituvchilar uchun **prezentatsiya (PPTX)** va **dars ishlanmasi (DOCX)** yaratuvchi bot.

- 5–11-sinflar, barcha fanlar
- Mavzuni matn sifatida yozish yoki darslik sahifasini rasmga olish
- Slaydlar soni va tilni tanlash (o'zbek, rus, ingliz)
- O'qituvchi yuborgan rasmlarni slaydlarga joylash
- Ixtiyoriy AI illyustratsiyalar
- Barcha sozlamalar Telegram orqali: API kalit, model, kunlik limit, foydalanuvchilar, xabar yuborish
- Saqlangan materiallar kutubxonasi

## Tez boshlash (Windows)

1. Python 3.11 o'rnatilgan bo'lishi kerak.
2. `install.bat` faylini ishga tushiring. U `.venv` yaratadi va kutubxonalarni o'rnatadi.
3. `.env.example` dan nusxa olib, nomini `.env` qiling va to'ldiring:
   - `BOT_TOKEN` — [@BotFather](https://t.me/BotFather) dan olingan token
   - `OPENROUTER_API_KEY` — [openrouter.ai/keys](https://openrouter.ai/keys) dan olingan kalit
   - `ADMIN_IDS` — o'z Telegram ID ingiz (ixtiyoriy; bo'sh bo'lsa birinchi `/start` bosgan foydalanuvchi admin bo'ladi)
4. `run.bat` faylini ishga tushiring.
5. Brauzerda `http://localhost:10000` ni oching — **“Bot ishlayapti”** status sahifasi chiqadi.

Tokenni hech qachon chatga yubormang. Kalitni keyinchalik botning **Admin panel → AI sozlamalari** bo'limidan ham kiritish mumkin — u bazada saqlanadi va xabarlarda ko'rsatilmaydi.

## Qo'lda ishga tushirish

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# .env faylini tahrirlang
python bot.py
```

Linux/macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# .env faylini tahrirlang
python bot.py
```

## Buyruqlar

| Buyruq | Vazifasi |
| --- | --- |
| `/start` | Botni ishga tushirish / ro'yxatdan o'tish |
| `/new` | Yangi dars materiali |
| `/library` | Saqlangan materiallar |
| `/settings` | Profil sozlamalari |
| `/help` | Yordam |
| `/cancel` | Joriy amalni bekor qilish |
| `/id` | Telegram ID ni ko'rsatish |
| `/admin` | Admin panel (faqat adminlar) |
| `/grant <id>` | Foydalanuvchini admin qilish |
| `/revoke <id>` | Adminlikdan olish |

## Admin panel

Admin panelda:

- **Statistika** — foydalanuvchilar, materiallar, bugungi va haftalik hisobot, top fanlar
- **AI sozlamalari** — OpenRouter API kaliti, matn/vision modeli, rasm modeli, AI rasmlar, kunlik limit
- **Xabar yuborish** — barcha foydalanuvchilarga broadcast
- **Foydalanuvchilar** — oxirgi foydalanuvchilar va ularning materiallari soni

Modelni almashtirishda tezkor variantlar mavjud:

- `google/gemini-3.5-flash` (tavsiya etiladi)
- `google/gemini-3.1-flash-lite`
- `google/gemini-3.1-pro-preview`
- yoki istalgan boshqa OpenRouter model ID si

Model almashtirilganda matn va vision modellari birgalikda yangilanadi. Rasm modeli alohida **«🎨 Rasm modeli»** tugmasi orqali o'zgartiriladi va faqat AI illyustratsiyalar yoqilganda ishlatiladi.

## Muhit o'zgaruvchilari

| O'zgaruvchi | Tavsif | Standart |
| --- | --- | --- |
| `BOT_TOKEN` | Telegram bot tokeni (majburiy) | — |
| `OPENROUTER_API_KEY` | OpenRouter API kaliti | — |
| `ADMIN_IDS` | Adminlar Telegram ID lari, vergul bilan | bo'sh |
| `DAILY_LIMIT` | Bir foydalanuvchiga kunlik material limiti | `5` |
| `MAX_IMAGES` | Bitta darsga maksimal rasm soni | `6` |
| `OPENROUTER_TEXT_MODEL` | Matn modeli | `google/gemini-3.5-flash` |
| `OPENROUTER_VISION_MODEL` | Rasm/OCR modeli | `google/gemini-3.5-flash` |
| `OPENROUTER_IMAGE_MODEL` | AI illyustratsiya modeli | `google/gemini-3.1-flash-image` |
| `AI_IMAGES_ENABLED` | AI rasmlar standart holati | `false` |
| `REQUEST_TIMEOUT` | AI javobini kutish vaqti, sekund | `240` |
| `BOT_NAME` | OpenRouter so'rovlarida ko'rinadigan nom | `Ustoz AI` |
| `SITE_URL` | OpenRouter referer manzili | `https://t.me/ustoz_ai` |
| `TIMEZONE` | Kunlik limit hisobi uchun vaqt mintaqasi | `Asia/Tashkent` |
| `LOG_LEVEL` | Log darajasi | `INFO` |
| `PORT` | Status sahifasi porti (Render o'zi beradi) | `10000` |

## Ma'lumotlar

- Baza: `data/ustoz.db`
- Tayyor fayllar: `data/output/<telegram_id>/`
- Vaqtinchalik fayllar: `data/tmp/<telegram_id>/` (48 soatdan keyin avtomatik tozalanadi)
- Loglar: `data/bot.log`

## Sinovlar

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Sinovlar PPTX/DOCX generatorlarini barcha slayd turlari va uch tilda, shuningdek status
sahifasi va `/healthz` manzilini tekshiradi. Tarmoq yoki API kaliti talab qilinmaydi.

## Docker (ixtiyoriy)

```bash
docker compose up -d --build
```

`docker-compose.yml` `.env` faylini o'qiydi, `data/` papkasini konteynerga bog'laydi va
status sahifasini `http://localhost:10000` da ochadi.

## Render.com ga joylash

Render'da bot **Web Service** sifatida ishlaydi (cron job emas). Ichida Telegram long
polling va kichik status sahifasi ishlaydi. Deploydan keyin Render bergan manzilni
ochsangiz **“Bot ishlayapti”** sahifasi chiqadi; `/healthz` esa Render health check uchun.

Tayyor `render.yaml`, `Dockerfile` va `DEPLOY_RENDER.md` bor. Qisqacha: GitHub'ga push
qiling → Render'da **New + → Blueprint** → `BOT_TOKEN`, `OPENROUTER_API_KEY`, `ADMIN_IDS`
ni kiriting → **Apply**. 1 GB persistent disk `/app/data` ga ulanadi. Narxi taxminan
$7.25/oy; free web service uxlab qolgani uchun tavsiya etilmaydi.

To'liq qo'llanma: [DEPLOY_RENDER.md](DEPLOY_RENDER.md).

## Ichki tuzilma

```
bot.py                    — kirish nuqtasi, logging, routerlar
app/config.py             — muhit sozlamalari
app/db.py                 — SQLite (foydalanuvchilar, materiallar, limit, sozlamalar)
app/keyboards.py          — tugmalar
app/texts.py              — o'zbekcha interfeys matnlari va lokalizatsiya
app/middlewares.py        — foydalanuvchi konteksti va admin filtri
app/handlers/             — admin, common, create, library, settings
app/services/openrouter.py— OpenRouter API, JSON tahlili, xatoliklar
app/services/content.py   — AI javobini normallashtirish
app/services/generator.py — to'liq kit yaratish orkestratori
app/services/presentation.py — PPTX konstruktori
app/services/lesson_plan.py  — DOCX konstruktori
app/services/deck_ui.py   — slayd vizual primitivlari
app/services/media.py     — rasm ishlov berish, tozalash
app/webstatus.py          — “Bot ishlayapti” status sahifasi va /healthz
tests/test_builders.py    — generator sinovlari
```
