# Dava Uzdaub — Kino va Anime Dublyaj & Subtitr Platformasi (Web + Android APK)

🌐 **Jonli Web Platforma (GitHub Pages):** https://muqimovdavronbek.github.io/dava-uzdaub/  
📱 **Android APK (Yuklab olish):** https://github.com/Muqimovdavronbek/dava-uzdaub/releases/latest

**Xitoy (ZH), Ingliz (EN), Rus (RU) va Koreys (KO)** tilidagi **1–2 soatlik film hamda animelarni** o‘zbek tiliga **chiroyli, o‘ziga xos studiya ovozi** va istalgan tilda (**O‘zbekcha, Inglizcha, Ruscha, Koreyscha, Xitoycha, Ikki tilli**) 16:9 **ASS/SRT subtitrlar** bilan tayyorlovchi to‘liq platforma:

- **`backend/`** — FastAPI + FFmpeg + `faster-whisper` (INT8 CPU) + 3 pog‘onali kalitsiz tarjimon + `edge-tts` Neural 6-ovozli DSP studiya + SQLite checkpoint.
- **`frontend/`** — Next.js 15 Dark Cinema Web Platformasi (`Dublyaj`, alohida `Subtitr Yaratish`, `Muharrir`, `Ovozlar & Server`) — **GitHub Pages** static export va lokal rejimda ishlaydi.
- **`mobile/`** — Native Flutter **Android APK** (`Dava Uzdaub`).

---

## Ishga Tushirish

### 1. Lokal kompyuterda (GitHub Pages & Android APK uchun Backend + Web)
```bash
./start.sh
```
- Web Platforma (lokal): `http://127.0.0.1:3000`
- GitHub Pages (onlayn): `https://muqimovdavronbek.github.io/dava-uzdaub/`
- Backend API: `http://0.0.0.0:8000`

### 2. Serverga (Docker) joylash
```bash
docker compose up -d --build
```
