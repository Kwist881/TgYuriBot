# YuriBot - Telegram бот с нейросетью

Бот для Telegram, который общается с пользователями с помощью нейросети через OpenRouter.

## Установка

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Получите необходимые ключи:
   - **Токен Telegram бота**: 
     - Напишите [@BotFather](https://t.me/BotFather) в Telegram
     - Создайте нового бота командой `/newbot`
     - Скопируйте полученный токен
   - **API ключ OpenRouter**: 
     - Зарегистрируйтесь на [OpenRouter](https://openrouter.ai/)
     - Создайте API ключ в разделе Keys

3. Установите переменные окружения:

   **Windows (постоянная установка):**
   - Откройте "Параметры системы" → "Дополнительные параметры системы" → "Переменные среды"
   - В разделе "Переменные пользователя" создайте две переменные:
     - `TELEGRAM_BOT_TOKEN` - токен вашего Telegram бота
     - `OPENROUTER_API_KEY` - ваш API ключ OpenRouter
   - Нажмите "ОК" и перезапустите терминал

   **Windows (временная установка для текущей сессии):**
   - PowerShell:
     ```powershell
     $env:TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
     $env:OPENROUTER_API_KEY="your-api-key-here"
     ```
   - CMD:
     ```cmd
     set TELEGRAM_BOT_TOKEN=your-telegram-bot-token
     set OPENROUTER_API_KEY=your-api-key-here
     ```
   
   **Linux/Mac:**
   ```bash
   export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
   export OPENROUTER_API_KEY="your-api-key-here"
   # Для постоянной установки добавьте в ~/.bashrc или ~/.zshrc:
   echo 'export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"' >> ~/.bashrc
   echo 'export OPENROUTER_API_KEY="your-api-key-here"' >> ~/.bashrc
   ```
   
   **Или используйте скрипт запуска:**
   - Отредактируйте `start_bot.ps1` и укажите свои ключи
   - Запустите: `.\start_bot.ps1`

4. Запустите бота:
```bash
python app.py
```

## Функции

- Ежедневные сообщения в 8:00, 14:00 и 2:00 по МСК
- Общение с пользователями через нейросеть через OpenRouter
- Сохранение контекста разговора
- Персонализация по имени пользователя
- Бот отвечает в стиле Юри из игры Doki Doki Literature Club

## О персонаже

Бот общается в стиле Юри из игры Doki Doki Literature Club:
- Застенчивая, вежливая и интеллектуальная девушка
- Любит читать книги, особенно фантастику и хоррор
- Склонна к глубоким размышлениям и философским разговорам
- Использует формальную и вежливую речь
- Интересуется психологией, литературой и сложными темами

## Примечание

Бот использует OpenRouter для доступа к различным языковым моделям. По умолчанию используется `openai/gpt-3.5-turbo`. 
Вы можете изменить модель в коде (строка с `model="openai/gpt-3.5-turbo"`). 
Доступные модели: `openai/gpt-4`, `anthropic/claude-3-opus`, `google/gemini-pro` и многие другие.

## Как получить API ключ OpenRouter:

1. Зарегистрируйтесь на [OpenRouter](https://openrouter.ai/)
2. Перейдите в раздел Keys
3. Создайте новый API ключ
4. Используйте этот ключ как `OPENROUTER_API_KEY`

## ⚠️ Безопасность

**ВАЖНО:** Никогда не коммитьте следующие файлы в репозиторий:
- Токены и API ключи в коде
- Файл `.env` (если используете)
- Файл `start_bot.ps1` с реальными ключами

Все секретные данные должны храниться только в переменных окружения или в файлах, которые добавлены в `.gitignore`.

