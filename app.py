import asyncio
import os
import json
from datetime import datetime, time
from zoneinfo import ZoneInfo

import aiohttp

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Токен Telegram бота (устанавливается через переменную окружения TELEGRAM_BOT_TOKEN)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
# API ключ OpenRouter (устанавливается через переменную окружения OPENROUTER_API_KEY)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")


# Хранилище активных пользователей (ID пользователей, которые использовали /start)
active_users = set()
# Хранилище имён пользователей (ID -> имя)
user_names = {}
# Хранилище последних сообщений от бота (ID -> тип сообщения: 'morning', 'afternoon', 'evening')
last_bot_message = {}
# Хранилище истории сообщений для контекста (ID -> список сообщений)
conversation_history = {}

# Состояния для FSM
class RegistrationStates(StatesGroup):
    waiting_for_name = State()

# Время сообщений по МСК
MORNING_TIME = time(8, 0)  # 8:00
AFTERNOON_TIME = time(14, 0)  # 14:00
EVENING_TIME = time(2, 0)  # 2:00

# Таймзона МСК
MSK_TZ = ZoneInfo("Europe/Moscow")

if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не установлен! Установите переменную окружения TELEGRAM_BOT_TOKEN.")

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Обработчик команды /start"""
    # Просим ввести имя
    await message.answer(
        "Как тебя зовут?\n"
        "Напиши своё имя, и я буду обращаться к тебе по имени."
    )
    await state.set_state(RegistrationStates.waiting_for_name)


@dp.message(StateFilter(RegistrationStates.waiting_for_name))
async def process_name(message: types.Message, state: FSMContext):
    """Обработчик ввода имени"""
    user_id = message.from_user.id
    name = message.text.strip()
    
    # Проверяем, что имя не пустое
    if not name or len(name) > 50:
        await message.answer(
            "Пожалуйста, введи нормальное имя (не более 50 символов)."
        )
        return
    
    # Сохраняем имя и добавляем пользователя в активные
    user_names[user_id] = name
    active_users.add(user_id)
    
    # Отправляем приветствие
    await message.answer("Приятно познакомится, меня зовут Юри")
    
    # Очищаем состояние - бот готов к работе
    await state.clear()


@dp.message(Command("stop"))
async def cmd_stop(message: types.Message, state: FSMContext):
    """Обработчик команды /stop"""
    user_id = message.from_user.id
    active_users.discard(user_id)
    name = user_names.get(user_id, "друг")
    await message.answer(f"Пока, {name}! Ты отписался от ежедневных сообщений. Используй /start, чтобы снова подписаться.")
    last_bot_message.pop(user_id, None)
    conversation_history.pop(user_id, None)  # Очищаем историю разговора
    await state.clear()


def add_bot_message_to_history(user_id: int, message_text: str, name: str = "друг"):
    """Добавляет сообщение бота в историю разговора"""
    if user_id not in conversation_history:
        conversation_history[user_id] = []
    
    # Если истории нет или нет системного сообщения, инициализируем её
    if not conversation_history[user_id] or conversation_history[user_id][0].get("role") != "system":
        conversation_history[user_id] = [{
            "role": "system",
            "content": f"Ты Юри из игры Doki Doki Literature Club. Ты общаешься с пользователем по имени {name}. "
                      f"\n\nТвои основные черты характера:"
                      f"\n- Ты застенчивая, вежливая и тактичная девушка"
                      f"\n- Ты очень интеллектуальная, любишь читать книги, особенно фантастику и хоррор"
                      f"\n- Ты склонна к глубоким размышлениям и философским разговорам"
                      f"\n- Ты немного неуверенная в себе, но очень добрая и заботливая"
                      f"\n- Ты используешь более формальную и вежливую речь"
                      f"\n- Ты интересуешься психологией, литературой и сложными темами"
                      f"\n- Ты можешь быть немного меланхоличной, но всегда стараешься быть позитивной"
                      f"\n- Ты ценишь глубокие разговоры и интеллектуальные дискуссии"
                      f"\n\nСтиль общения:"
                      f"\n- Отвечай естественно, как настоящая Юри"
                      f"\n- Используй вежливые обращения и формальный тон"
                      f"\n- Твои ответы должны быть содержательными, но не слишком длинными (2-4 предложения обычно)"
                      f"\n- Показывай свой интерес к книгам, философии и глубоким темам"
                      f"\n- Будь застенчивой, но искренней"
                      f"\n- Помни контекст разговора и поддерживай естественный диалог"
                      f"\n\nТы также отправляешь ежедневные сообщения в 8:00, 14:00 и 2:00 по МСК."
        }]
    
    # Добавляем сообщение от ассистента в историю
    conversation_history[user_id].append({
        "role": "assistant",
        "content": message_text
    })
    
    # Ограничиваем историю последними 20 сообщениями
    if len(conversation_history[user_id]) > 21:  # 1 системное + 20 последних сообщений
        conversation_history[user_id] = [conversation_history[user_id][0]] + conversation_history[user_id][-20:]


async def get_ai_response(name: str, user_text: str, user_id: int) -> str:
    """Получает ответ от OpenRouter с учетом контекста разговора"""
    if not OPENROUTER_API_KEY:
        return f"Извини, {name}, но нейросеть не настроена. Пожалуйста, установи переменную окружения OPENROUTER_API_KEY."
    
    # Инициализируем историю для пользователя, если её нет
    if user_id not in conversation_history:
        conversation_history[user_id] = []
    
    # Добавляем системное сообщение в начало истории, если его нет
    if not conversation_history[user_id] or conversation_history[user_id][0].get("role") != "system":
        conversation_history[user_id] = [{
            "role": "system",
            "content": f"Ты Юри из игры Doki Doki Literature Club. Ты общаешься с пользователем по имени {name}. "
                      f"\n\nТвои основные черты характера:"
                      f"\n- Ты застенчивая, вежливая и тактичная девушка"
                      f"\n- Ты очень интеллектуальная, любишь читать книги, особенно фантастику и хоррор"
                      f"\n- Ты склонна к глубоким размышлениям и философским разговорам"
                      f"\n- Ты немного неуверенная в себе, но очень добрая и заботливая"
                      f"\n- Ты используешь более формальную и вежливую речь"
                      f"\n- Ты интересуешься психологией, литературой и сложными темами"
                      f"\n- Ты можешь быть немного меланхоличной, но всегда стараешься быть позитивной"
                      f"\n- Ты ценишь глубокие разговоры и интеллектуальные дискуссии"
                      f"\n\nСтиль общения:"
                      f"\n- Отвечай естественно, как настоящая Юри"
                      f"\n- Используй вежливые обращения и формальный тон"
                      f"\n- Твои ответы должны быть содержательными, но не слишком длинными (2-4 предложения обычно)"
                      f"\n- Показывай свой интерес к книгам, философии и глубоким темам"
                      f"\n- Будь застенчивой, но искренней"
                      f"\n- Помни контекст разговора и поддерживай естественный диалог"
                      f"\n\nТы также отправляешь ежедневные сообщения в 8:00, 14:00 и 2:00 по МСК."
        }]
    
    # Добавляем сообщение пользователя в историю
    conversation_history[user_id].append({
        "role": "user",
        "content": user_text
    })
    
    # Ограничиваем историю последними 20 сообщениями
    if len(conversation_history[user_id]) > 21:  # 1 системное + 20 последних сообщений
        conversation_history[user_id] = [conversation_history[user_id][0]] + conversation_history[user_id][-20:]
    
    try:
        # Формируем запрос для OpenRouter
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/your-repo",  # Опционально, для отслеживания
            "X-Title": "YuriBot"  # Опционально, для отслеживания
        }
        
        payload = {
            "model": "openai/gpt-3.5-turbo",  # Можно использовать другие модели через OpenRouter
            "messages": conversation_history[user_id],
            "temperature": 0.7,
            "max_tokens": 300
        }
        
        # Отправляем запрос к OpenRouter
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    print(f"Ошибка OpenRouter API: {response.status} - {error_text}")
                    raise Exception(f"API вернул статус {response.status}: {error_text}")
                
                result = await response.json()
                ai_response = result["choices"][0]["message"]["content"].strip()
        
        # Добавляем ответ бота в историю
        conversation_history[user_id].append({
            "role": "assistant",
            "content": ai_response
        })
        
        return ai_response
    
    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка при обращении к OpenRouter: {error_msg}")
        print(f"Тип ошибки: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        # Более детальная информация об ошибке
        if "401" in error_msg or "403" in error_msg or "authentication" in error_msg.lower():
            return f"Извини, {name}, проблема с API ключом или доступом. Проверь правильность ключа."
        elif "rate limit" in error_msg.lower() or "429" in error_msg:
            return f"Извини, {name}, слишком много запросов. Подожди немного и попробуй снова."
        else:
            return f"Извини, {name}, произошла ошибка при обработке сообщения. Попробуй ещё раз."


@dp.message()
async def handle_conversation(message: types.Message):
    """Обработчик обычных сообщений для диалога"""
    user_id = message.from_user.id
    
    # Проверяем, что пользователь зарегистрирован
    if user_id not in active_users:
        await message.answer(
            "Привет! Для начала используй команду /start, чтобы подписаться на ежедневные сообщения."
        )
        return
    
    # Получаем имя пользователя
    name = user_names.get(user_id, "друг")
    
    try:
        # Обрабатываем медиафайлы - используем нейросеть
        if message.photo:
            user_text = f"[Пользователь отправил фото]"
            response = await get_ai_response(name, user_text, user_id)
            await message.answer(response)
            return
        
        if message.sticker:
            user_text = f"[Пользователь отправил стикер]"
            response = await get_ai_response(name, user_text, user_id)
            await message.answer(response)
            return
        
        if message.video or message.video_note:
            user_text = f"[Пользователь отправил видео]"
            response = await get_ai_response(name, user_text, user_id)
            await message.answer(response)
            return
        
        # Если нет текста
        if not message.text or not message.text.strip():
            user_text = "[Пользователь отправил сообщение без текста]"
            response = await get_ai_response(name, user_text, user_id)
            await message.answer(response)
            return
        
        # Генерируем ответ на текстовое сообщение через нейросеть
        response = await get_ai_response(name, message.text, user_id)
        
        # Отправляем ответ
        await message.answer(response)
    
    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка в handle_conversation: {error_msg}")
        print(f"Тип ошибки: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        await message.answer(f"Извини, {name}, произошла ошибка при обработке сообщения. Попробуй ещё раз.")


async def send_daily_messages():
    """Фоновая задача для отправки ежедневных сообщений"""
    last_morning = None
    last_afternoon = None
    last_evening = None
    
    while True:
        try:
            # Получаем текущее время по МСК
            now_msk = datetime.now(MSK_TZ)
            current_time = now_msk.time()
            current_date = now_msk.date()
            
            # Проверяем утреннее сообщение (8:00)
            if (current_time >= MORNING_TIME and 
                (last_morning is None or last_morning < current_date)):
                # Отправляем всем активным пользователям
                for user_id in list(active_users):
                    try:
                        name = user_names.get(user_id, "друг")
                        message_text = f"Доброе утро, {name}!"
                        await bot.send_message(user_id, message_text)
                        # Добавляем сообщение в историю разговора
                        add_bot_message_to_history(user_id, message_text, name)
                        last_bot_message[user_id] = 'morning'
                    except Exception as e:
                        print(f"Ошибка отправки утреннего сообщения пользователю {user_id}: {e}")
                        # Удаляем несуществующих пользователей
                        active_users.discard(user_id)
                last_morning = current_date
            
            # Проверяем дневное сообщение (14:00)
            if (current_time >= AFTERNOON_TIME and 
                (last_afternoon is None or last_afternoon < current_date)):
                for user_id in list(active_users):
                    try:
                        name = user_names.get(user_id, "друг")
                        message_text = f"Как дела, {name}?"
                        await bot.send_message(user_id, message_text)
                        # Добавляем сообщение в историю разговора
                        add_bot_message_to_history(user_id, message_text, name)
                        last_bot_message[user_id] = 'afternoon'
                    except Exception as e:
                        print(f"Ошибка отправки дневного сообщения пользователю {user_id}: {e}")
                        active_users.discard(user_id)
                last_afternoon = current_date
            
            # Проверяем вечернее сообщение (2:00)
            if (current_time >= EVENING_TIME and 
                (last_evening is None or last_evening < current_date)):
                for user_id in list(active_users):
                    try:
                        name = user_names.get(user_id, "друг")
                        message_text = f"Спокойной ночи, {name}!"
                        await bot.send_message(user_id, message_text)
                        # Добавляем сообщение в историю разговора
                        add_bot_message_to_history(user_id, message_text, name)
                        last_bot_message[user_id] = 'evening'
                    except Exception as e:
                        print(f"Ошибка отправки вечернего сообщения пользователю {user_id}: {e}")
                        active_users.discard(user_id)
                last_evening = current_date
            
            # Проверяем, наступил ли новый день (сбрасываем флаги отправки)
            if current_time.hour == 0 and current_time.minute < 5:
                if last_morning and last_morning < current_date:
                    last_morning = None
                if last_afternoon and last_afternoon < current_date:
                    last_afternoon = None
                if last_evening and last_evening < current_date:
                    last_evening = None
            
            # Проверяем каждую минуту
            await asyncio.sleep(60)
            
        except Exception as e:
            print(f"Ошибка в фоновой задаче: {e}")
            await asyncio.sleep(60)


async def main():
    """Главная функция для запуска бота"""
    # Запускаем фоновую задачу для отправки сообщений
    asyncio.create_task(send_daily_messages())
    
    # Запускаем бота
    print("Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
