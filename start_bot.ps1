# Скрипт запуска бота с установкой переменных окружения
# Установите ваши ключи перед запуском

# Токен Telegram бота (получите у @BotFather)
$env:TELEGRAM_BOT_TOKEN="your-telegram-bot-token-here"

# API ключ OpenRouter (получите на https://openrouter.ai/)
$env:OPENROUTER_API_KEY="your-openrouter-api-key-here"

Write-Host "Запуск бота..." -ForegroundColor Green
python app.py

