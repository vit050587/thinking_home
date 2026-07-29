#!/bin/bash
#
# SmartPlan AI — скрипт деплоя на GitHub Pages
# Собирает frontend и публикует в корень репозитория
#
# Использование:
#   ./deploy.sh          # Собрать и подготовить
#   ./deploy.sh --push   # Собрать, подготовить и запушить
#

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
BUILD_DIR="$FRONTEND_DIR/dist"

echo "═══════════════════════════════════════════════════"
echo "  SmartPlan AI — деплой на GitHub Pages"
echo "═══════════════════════════════════════════════════"

# 1. Сборка frontend
echo ""
echo "📦 1. Сборка frontend..."
cd "$FRONTEND_DIR"

if [ ! -d "node_modules" ]; then
    echo "   Устанавливаем зависимости..."
    npm install 2>&1 | tail -2
fi

npm run build 2>&1
echo "   ✅ Frontend собран в $BUILD_DIR"

# 2. Копируем в корень репозитория
echo ""
echo "📋 2. Копирование в корень репозитория..."
cd "$ROOT_DIR"

# Создаём бэкап старого index.html
if [ -f "index.html" ] && [ ! -f "index.html.backup" ]; then
    cp index.html index.html.backup
    echo "   📄 Старый index.html сохранён как index.html.backup"
fi

# Копируем все файлы сборки
cp -r "$BUILD_DIR"/* "$ROOT_DIR"/
echo "   ✅ Файлы скопированы в корень репозитория"

# Создаём .nojekyll (для путей с подчёркиванием)
touch "$ROOT_DIR/.nojekyll"
echo "   ✅ .nojekyll создан"

# 404.html для поддержки SPA (HashRouter)
cat > "$ROOT_DIR/404.html" << 'EOF'
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SmartPlan AI</title>
  <script>
    // Перенаправление на главную с хэшем
    sessionStorage.redirect = location.href;
  </script>
  <meta http-equiv="refresh" content="0;URL='/thinking_home/'">
</head>
<body>
  <p>Перенаправление...</p>
</body>
</html>
EOF
echo "   ✅ 404.html создан"

# 3. Статус изменений
echo ""
echo "📊 3. Изменения для коммита:"
cd "$ROOT_DIR"
git status --short | head -20

# 4. Пуш (если --push)
if [ "$1" == "--push" ]; then
    echo ""
    echo "🚀 4. Публикация на GitHub Pages..."
    git add -A
    git commit -m "Deploy SmartPlan AI SaaS to GitHub Pages"
    git push origin master
    echo ""
    echo "═══════════════════════════════════════════════════"
    echo "  ✅ Деплой завершён!"
    echo "  Сайт будет доступен через 1-2 минуты:"
    echo "  https://vit050587.github.io/thinking_home/"
    echo "═══════════════════════════════════════════════════"
else
    echo ""
    echo "═══════════════════════════════════════════════════"
    echo "  ✅ Файлы подготовлены к деплою!"
    echo "  Для публикации выполните:"
    echo "    ./deploy.sh --push"
    echo ""
    echo "  Или вручную:"
    echo "    git add -A"
    echo "    git commit -m 'Deploy SmartPlan AI'"
    echo "    git push origin master"
    echo "═══════════════════════════════════════════════════"
fi