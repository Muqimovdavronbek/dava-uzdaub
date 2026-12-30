# UzDub Studio — Kino va Anime Dublyaj & Subtitr Platformasi (Web + Android APK)

**Xitoy (ZH), Ingliz (EN), Rus (RU) va Koreys (KO)** tilidagi **1–2 soatlik film hamda animelarni** o‘zbek tiliga **chiroyli, o‘ziga xos studiya ovozi** va istalgan tilda (**O‘zbekcha, Inglizcha, Ruscha, Koreyscha, Xitoycha, Ikki tilli**) 16:9 **ASS/SRT subtitrlar** bilan tayyorlovchi to‘liq ekotizim:

- **`backend/`** — FastAPI + FFmpeg + `faster-whisper` (INT8 CPU) + 3 pog‘onali kalitsiz tarjimon + `edge-tts` Neural 6-ovozli DSP studiya + SQLite checkpoint (uzilgan joydan davom ettirish).
- **`frontend/`** — Next.js 15 Dark Cinema Web Platformasi (`Dublyaj Studiya`, alohida `Subtitr Yaratish`, `Muharrir`, `Ovoz Studiyasi`).
- **`mobile/`** — Native Flutter **Android APK** (`UzDub Studio`) — telefondan video yuklash, Dublyaj va Subtitr sozlash (`ZH→EN`, `ZH→UZ`, `EN→UZ`, Ikki tilli, shrift `42/52/64px`, `Pastda/Tepada`), jonli progress, tahrirlash va SRT/ASS/Video ulashish.

---

## Asosiy Imkoniyatlar

- **100% API-kalitsiz tayyor (Zero-Config):** Ochasiz va darhol ishlatasiz (ixtiyoriy ravishda Settings orqali Gemini Pro kalit ham qo‘shish mumkin).
- **1–2 soatlik filmlar (8 GB RAM uchun optimallashgan):** 10 daqiqalik sukunat chunking, SQLite checkpoint (Pauza/Davom ettirish), 30 soniyalik streaming audio miks va `-c:v copy` tezkor 16:9 eksport.
- **Alohida Subtitr Yaratish (`/subtitles`):** Subtitri yo‘q videodan audiodan o‘zi subtitr chiqaradi — istalgan juftlikda (`Xitoy → Ingliz`, `Xitoy → O‘zbek`, `Ingliz → O‘zbek`, `Ikki tilli`), shrift o‘lchami va ekran joyini (`Pastda`/`Tepada`) sozlash hamda 1 klikda o‘zbekcha dublyajga o‘tkazish!
- **6 xil o‘zbekcha studiya ovozi + Fon musiqasi:** `Kino Diktor Bariton`, `Bosh Qahramon Erkak/Ayol`, `Yosh Anime`, `Qizaloq Anime`, `Vazmin Ayol` + `sidechaincompress` orqali asl BGM/SFX saqlanadi.

---

## Ishga Tushirish

### 1. Lokal kompyuterda (Web + Mobil Wi-Fi uchun)
```bash
./start.sh
```
- Web Platforma: `http://127.0.0.1:3000`
- Backend API (Android APK ulanishi uchun): `http://<kompyuter-IP>:8000`

### 2. Serverga (Docker) joylash
```bash
docker compose up -d --build
```

### 3. Android APK yig‘ish
```bash
cd mobile
flutter build apk --release
```
Tayyor APK: `mobile/build/app/outputs/flutter-apk/app-release.apk`
