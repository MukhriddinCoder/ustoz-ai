# Render.com ga joylash (Web Service)

Bu bot Telegram uchun **24/7 ishlaydigan ilova**. Render’da u **Web Service** sifatida ishlaydi:

- ichida Telegram **long polling** jarayoni doimiy ishlaydi;
- shu bilan birga kichik HTTP **status sahifasi** ochiladi;
- Render sizga `https://ustoz-ai.onrender.com` kabi manzil beradi — uni ochsangiz
  **“Bot ishlayapti”** sahifasi ko‘rinadi;
- `/healthz` manzili Render’ning health check’i uchun ishlatiladi.

Botning o‘zi hali ham **cron job emas**. Cron — belgilangan vaqtda ishga tushib, tugab
qoladigan servis. Bot esa doimiy ishlaydigan jarayon.

## Nega cron emas?

Agar botni cron orqali ishga tushirsangiz:

- bot ishga tushadi va cron tugagach o‘chadi — foydalanuvchi xabarlari yo‘qoladi;
- keyingi ishga tushishda Telegram’da `409 Conflict` xatosi bo‘ladi;
- bir vaqtda ikki nusxa ishlasa, ikkalasi ham xabarlarni ololmaydi;
- Render Cron Job persistent diskka ulana olmaydi, ya’ni SQLite baza va fayllar yo‘qoladi.

Shuning uchun bot **web service** ichida doimiy ishlaydi. Eski vaqtinchalik fayllar har
safar ishga tushganda avtomatik tozalanadi (`cleanup_tmp`, `cleanup_usage`).

## Narx

| Xizmat | Narx |
| --- | --- |
| Web Service (`0.5c-512mb`) | ~$7/oy |
| Persistent disk (1 GB) | ~$0.25/oy |
| **Jami** | **~$7.25/oy** |

Pullik web service **uxlab qolmaydi** va 24/7 ishlaydi. Disk bo‘lmasa, SQLite bazasi va
tayyor PPTX/DOCX fayllar har redeploy/restartda o‘chib ketadi — shuning uchun 1 GB disk
majburiy.

> **Free Web Service ishlatilmaydi.** U 15 daqiqa harakatsizlikdan keyin uxlaydi,
> persistent disk qo‘llamaydi va sovuq startda 50 soniyagacha kutdirishi mumkin.
> 1–5 o‘qituvchi uchun barqaror ishlashi uchun $7/oylik plan yetarli.

## 1. Kodni GitHub’ga yuklash

Loyiha papkasida:

```powershell
git init
git add .
git commit -m "Ustoz AI bot"
git branch -M main
git remote add origin https://github.com/USERNAME/ustoz-ai.git
git push -u origin main
```

`.env` fayli hech qachon GitHub’ga tushmasligi kerak. `.gitignore` buni ta’minlaydi.
Render’dagi maxfiy kalitlar **Environment Variables** orqali beriladi.

## 2. Render’da Blueprint yaratish

1. [dashboard.render.com](https://dashboard.render.com) ga kiring.
2. **New +** → **Blueprint**.
3. GitHub reponi tanlang.
4. Render `render.yaml` faylini o‘qiydi va `ustoz-ai` nomli **web service** hamda
   1 GB disk yaratishni taklif qiladi.
5. Quyidagi maxfiy o‘zgaruvchilarni kiriting:
   - `BOT_TOKEN` — @BotFather’dan olingan token
   - `OPENROUTER_API_KEY` — OpenRouter kaliti
   - `ADMIN_IDS` — o‘z Telegram ID ingiz (vergul bilan bir nechta). Bo‘sh qoldirsangiz,
     botga birinchi `/start` bosgan foydalanuvchi admin bo‘ladi.
6. **Apply** / **Create** tugmasini bosing.

`render.yaml` allaqachon quyidagilarni sozlaydi:

- `type: web` — HTTP status sahifasi bilan doimiy web service
- `healthCheckPath: /healthz` — Render bot tirikligini shu manzildan tekshiradi
- `plan: 0.5c-512mb` — 1–5 o‘qituvchi uchun yetarli minimal pullik plan
- `region: frankfurt` — O‘zbekistonga eng yaqin region
- `dockerCommand: python bot.py`
- disk: `/app/data` (baza, fayllar va loglar shu yerda saqlanadi) — disk ulangani uchun
  servis bitta instansiyada ishlaydi

Portni qo‘lda sozlash shart emas: Render `PORT` muhit o‘zgaruvchisini o‘zi beradi,
kod esa shu portga ulanadi (lokalda standart `10000`).

## 3. Tekshirish

Deploy tugagach **Logs** bo‘limini oching. Quyidagiga o‘xshash yozuvlar bo‘lishi kerak:

```
Status sahifasi: http://0.0.0.0:10000
Bot ishga tushdi: @your_bot (id=...)
AI: model=google/gemini-3.5-flash | kalit=bor | AI rasmlar=o'chirilgan
```

Keyin:

1. Render bergan manzilni oching: `https://ustoz-ai.onrender.com`
   — **“Bot ishlayapti”** sahifasi chiqishi kerak.
2. `https://ustoz-ai.onrender.com/healthz` — JSON javob:
   ```json
   {"status": "ok", "bot": "@your_bot", "ai_ready": true, "uptime_seconds": 42}
   ```
3. Telegram’da botga `/start` yuboring.

Status sahifasida faqat bot nomi, uptime, ishga tushgan vaqt va AI holati ko‘rsatiladi.
API kalit yoki boshqa maxfiy ma’lumotlar sahifada chiqmaydi.

## 4. Yangilanishlar

Kodni o‘zgartirib GitHub’ga push qilsangiz, Render avtomatik qayta deploy qiladi
(`autoDeployTrigger: commit`). Deploy paytida bot qisqa vaqt o‘chadi — bu normal.

## Muhim qoidalar

- **Bitta instansiya.** Botni bir vaqtda lokal kompyuterda ham, Render’da ham ishga
  tushirmang. Telegram bitta tokenga bir nechta polling ulanishini qabul qilmaydi:
  `409 Conflict` xatosi chiqadi.
- **Diskni o‘chirmang.** Disk yo‘qolsa, foydalanuvchilar, materiallar va sozlamalar
  (jumladan admin panel orqali kiritilgan API kalit) yo‘qoladi.
- **Redeploy paytida FSM holati yo‘qoladi.** Tugallanmagan suhbatlar (masalan, slayd
  sonini tanlash) qaytadan boshlanadi; bazadagi tayyor materiallar saqlanib qoladi.
- **512 MB RAM** 1–5 o‘qituvchi va haftasiga ~40 dars uchun yetarli. Agar bir vaqtda
  ko‘p odam material yaratsa va servis `Out of memory` bilan qayta ishga tushsa,
  planni `1c-2g` ($25/oy) ga oshiring.
- Status sahifasi ochiq manzilda turadi, lekin unda maxfiy ma’lumot yo‘q.

## Muammolarni tuzatish

| Muammo | Sabab va yechim |
| --- | --- |
| Sahifa ochilmaydi, `502` | Servis hali ishga tushmagan yoki crash bo‘lgan. **Logs** ni tekshiring. |
| `409 Conflict` | Boshqa joyda shu token bilan bot ishlayapti. Lokal botni to‘xtating yoki ikkinchi Render servisini o‘chiring. |
| `Unauthorized` | `BOT_TOKEN` noto‘g‘ri yoki bekor qilingan. @BotFather’dan yangisini oling. |
| `OpenRouter API kaliti kiritilmagan` | `OPENROUTER_API_KEY` Render env’da yo‘q. Qo‘shing yoki bot admin panelidan kiriting. |
| Baza/fayllar restartdan keyin yo‘q | Disk `/app/data` ga ulanmagan. Render’da service → Disks bo‘limini tekshiring. |
| `Port already in use` | `PORT` noto‘g‘ri berilgan yoki boshqa jarayon band qilgan. Render’da `PORT` ni o‘zgartirmang. |
| Deploy build’da xato | Loglarni tekshiring. Dockerfile Python 3.11 va kerakli tizim paketlarini o‘zi o‘rnatadi. |
| Material 30–90 soniya tayyorlanadi | Bu normal. AI javobi uchun `REQUEST_TIMEOUT=240` berilgan. |

## Lokal kompyuterda ishlatish

Bot lokal kompyuterda ham ishlaydi — Telegram polling uchun tashqi IP yoki port ochish
shart emas, faqat internet kerak. Status sahifasi lokalda
`http://localhost:10000` manzilida ochiladi.

1. `run.bat` orqali ishga tushiring.
2. Brauzerda `http://localhost:10000` ni oching.
3. Windows Task Scheduler’da “At log on” triggeri bilan `run.bat` ni qo‘shing.
4. Kompyuter kutubxona/energiya tejash rejimida uxlab qolmasin.
5. Render’dagi botni vaqtincha to‘xtating — aks holda `409 Conflict` bo‘ladi.

Docker bilan lokal ishga tushirish:

```bash
docker compose up -d --build
```

So‘ng `http://localhost:10000` ni oching.
