#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🎬 Dava Uzdaub ishga tushirilmoqda..."
echo "   Backend API : http://0.0.0.0:8765 (GitHub Pages / Android APK uchun tayyor)"
echo "   Web Studiya : http://127.0.0.1:3000"
echo ""

cd "$ROOT_DIR/backend"
"$ROOT_DIR/backend/.venv/bin/python" -m uvicorn app.main:app --host 0.0.0.0 --port 8765 &
BACKEND_PID=$!

cd "$ROOT_DIR/frontend"
if [ -d ".next" ]; then
  npx next start -H 0.0.0.0 -p 3000 &
else
  npx next dev -H 0.0.0.0 -p 3000 &
fi
FRONTEND_PID=$!

trap 'echo ""; echo "To‘xtatilmoqda..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true' EXIT INT TERM
wait
