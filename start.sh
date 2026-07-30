#!/bin/bash
#
# SmartPlan AI — скрипт запуска локальной разработки
# Запускает backend (FastAPI) и frontend (Vite) одновременно
#
# Использование:
#   ./start.sh        — запуск серверов
#   ./start.sh stop   — остановка серверов
#   ./start.sh status — проверка состояния
#

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
PID_DIR="/tmp/smartplan_pids"
BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"
BACKEND_LOG="/tmp/smartplan_backend.log"
FRONTEND_LOG="/tmp/smartplan_frontend.log"

mkdir -p "$PID_DIR"

# ─── Утилиты ───────────────────────────────────────

# Остановка процесса по PID-файлу
stop_pid_file() {
    local pid_file=$1
    local name=$2
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file" 2>/dev/null)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            echo "⏹  Остановка $name (PID $pid)..."
            kill "$pid" 2>/dev/null
            sleep 1
            kill -9 "$pid" 2>/dev/null || true
        fi
        rm -f "$pid_file"
    fi
}

# Освобождаем порт
kill_port() {
    local port=$1
    local pid=$(lsof -ti:$port 2>/dev/null || true)
    if [ -n "$pid" ]; then
        echo "⚠️  Порт $port занят (PID $pid), освобождаем..."
        kill -9 $pid 2>/dev/null || true
        sleep 1
    fi
}

# Ждём ответа от URL
wait_for_url() {
    local url=$1
    local name=$2
    local max=$3
    for i in $(seq 1 "$max"); do
        if curl -s "$url" > /dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done
    return 1
}

# ─── Команда: stop ─────────────────────────────────
if [ "$1" = "stop" ]; then
    echo "═══════════════════════════════════════════════════"
    echo "  Остановка серверов SmartPlan AI"
    echo "═══════════════════════════════════════════════════"
    stop_pid_file "$BACKEND_PID_FILE" "backend"
    stop_pid_file "$FRONTEND_PID_FILE" "frontend"
    kill_port 8000
    kill_port 5173
    echo "✅ Готово."
    exit 0
fi

# ─── Команда: status ───────────────────────────────
if [ "$1" = "status" ]; then
    echo "═══════════════════════════════════════════════════"
    echo "  Статус серверов SmartPlan AI"
    echo "═══════════════════════════════════════════════════"
    if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
        echo "  Backend  ✅  http://localhost:8000/docs"
    else
        echo "  Backend  ❌  не запущен"
    fi
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        echo "  Frontend ✅  http://localhost:5173"
    else
        echo "  Frontend ❌  не запущен"
    fi
    echo "═══════════════════════════════════════════════════"
    exit 0
fi

# ─── Команда: start (по умолчанию) ─────────────────

# Сначала останавливаем старые процессы
stop_pid_file "$BACKEND_PID_FILE" "backend"
stop_pid_file "$FRONTEND_PID_FILE" "frontend"
kill_port 8000
kill_port 5173

echo "═══════════════════════════════════════════════════"
echo "  SmartPlan AI — запуск локального сервера"
echo "═══════════════════════════════════════════════════"
echo ""

# ─── Backend ───────────────────────────────────────
echo "🔧 Запуск backend (FastAPI) на http://localhost:8000 ..."
cd "$BACKEND_DIR"

# Используем виртуальное окружение, если оно есть
VENV_DIR="$ROOT_DIR/.venv"
if [ -f "$VENV_DIR/bin/python" ]; then
    PYTHON="$VENV_DIR/bin/python"
    PIP="$VENV_DIR/bin/pip"
    echo "   Используем .venv: $PYTHON"
else
    PYTHON="python3"
    PIP="pip3"
fi

# Проверяем все зависимости
echo "   Проверка зависимостей..."
missing=$($PYTHON -c "
import importlib, sys
mods = ['fastapi', 'uvicorn', 'cv2', 'numpy', 'ultralytics', 'pytesseract', 'sqlalchemy', 'aiosqlite', 'PIL']
miss = [m for m in mods if importlib.util.find_spec(m) is None]
print(' '.join(miss))
" 2>/dev/null)
if [ -n "$missing" ]; then
    echo "📦 Устанавливаем недостающие зависимости: $missing"
    $PIP install -r requirements.txt 2>&1 | tail -5
else
    echo "   ✅ Все зависимости на месте"
fi

# nohup + disown — процесс переживёт закрытие терминала
nohup $PYTHON -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!
disown $BACKEND_PID 2>/dev/null || true
echo "$BACKEND_PID" > "$BACKEND_PID_FILE"
echo "   Backend PID: $BACKEND_PID"

# Ждём запуска backend
echo "   Ожидание запуска..."
if wait_for_url http://localhost:8000/api/health "backend" 15; then
    echo "   ✅ Backend готов!"
else
    echo "   ❌ Backend не запустился за 15 сек. Лог:"
    tail -10 "$BACKEND_LOG"
    echo ""
    echo "   Продолжаем запуск frontend..."
fi

# ─── Frontend ──────────────────────────────────────
echo ""
echo "🎨 Запуск frontend (Vite) на http://localhost:5173 ..."
cd "$FRONTEND_DIR"

# Проверяем node_modules
if [ ! -d "node_modules" ]; then
    echo "📦 Устанавливаем зависимости frontend..."
    npm install 2>&1 | tail -3
fi

nohup npx vite --host 0.0.0.0 --port 5173 > "$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!
disown $FRONTEND_PID 2>/dev/null || true
echo "$FRONTEND_PID" > "$FRONTEND_PID_FILE"
echo "   Frontend PID: $FRONTEND_PID"

# Ждём запуска frontend
echo "   Ожидание запуска..."
if wait_for_url http://localhost:5173 "frontend" 15; then
    echo "   ✅ Frontend готов!"
else
    echo "   ❌ Frontend не запустился за 15 сек. Лог:"
    tail -10 "$FRONTEND_LOG"
fi

echo ""
echo "═══════════════════════════════════════════════════"
echo "  🚀 SmartPlan AI запущен!"
echo ""
echo "  Frontend:  http://localhost:5173"
echo "  Backend:   http://localhost:8000"
echo "  API docs:  http://localhost:8000/docs"
echo ""
echo "  Остановка:  ./start.sh stop"
echo "  Статус:     ./start.sh status"
echo "  Логи:       $BACKEND_LOG / $FRONTEND_LOG"
echo "═══════════════════════════════════════════════════"