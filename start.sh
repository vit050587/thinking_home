#!/bin/bash
#
# SmartPlan AI — скрипт запуска локальной разработки
# Запускает backend (FastAPI) и frontend (Vite) одновременно
#

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "═══════════════════════════════════════════════════"
echo "  SmartPlan AI — запуск локального сервера"
echo "═══════════════════════════════════════════════════"
echo ""

# Проверяем, что порты свободны
kill_port() {
    local port=$1
    local pid=$(lsof -ti:$port 2>/dev/null || true)
    if [ -n "$pid" ]; then
        echo "⚠️  Порт $port занят, освобождаем..."
        kill -9 $pid 2>/dev/null || true
        sleep 1
    fi
}

kill_port 8000
kill_port 5173

# ─── Backend ───────────────────────────────────────
echo "🔧 Запуск backend (FastAPI) на http://localhost:8000 ..."
cd "$BACKEND_DIR"

# Проверяем зависимости
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "📦 Устанавливаем зависимости backend..."
    pip3 install -r requirements.txt greenlet 2>&1 | tail -3
fi

python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/smartplan_backend.log 2>&1 &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Ждём запуска backend
echo "   Ожидание запуска..."
for i in $(seq 1 10); do
    if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
        echo "   ✅ Backend готов!"
        break
    fi
    sleep 1
done

# ─── Frontend ──────────────────────────────────────
echo ""
echo "🎨 Запуск frontend (Vite) на http://localhost:5173 ..."
cd "$FRONTEND_DIR"

# Проверяем node_modules
if [ ! -d "node_modules" ]; then
    echo "📦 Устанавливаем зависимости frontend..."
    npm install 2>&1 | tail -3
fi

npx vite --host 0.0.0.0 --port 5173 > /tmp/smartplan_frontend.log 2>&1 &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

# Ждём запуска frontend
for i in $(seq 1 10); do
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo "   ✅ Frontend готов!"
        break
    fi
    sleep 1
done

echo ""
echo "═══════════════════════════════════════════════════"
echo "  🚀 SmartPlan AI запущен!"
echo ""
echo "  Frontend:  http://localhost:5173"
echo "  Backend:   http://localhost:8000"
echo "  API docs:  http://localhost:8000/docs"
echo ""
echo "  Для остановки: Ctrl+C или kill $BACKEND_PID $FRONTEND_PID"
echo "═══════════════════════════════════════════════════"

# Обработка Ctrl+C
trap "echo ''; echo 'Останавливаем серверы...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Готово.'; exit 0" INT TERM

# Ждём
wait