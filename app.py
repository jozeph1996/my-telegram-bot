import os
import logging
from flask import Flask, request, jsonify
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.middleware.logging import LoggingMiddleware
from aiogram.utils import executor
import asyncio

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise ValueError("BOT_TOKEN не найден в переменных окружения!")

bot = Bot(token=TOKEN)
dp = Dispatcher(bot)
dp.middleware.setup(LoggingMiddleware())

# Flask приложение для Render
app = Flask(__name__)

# Команда /start
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    await message.reply("Привет! Я бот для обработки видео. Отправь мне видеофайл, и я его обработаю.")

# Обработка видео
@dp.message_handler(content_types=['video'])
async def handle_video(message: types.Message):
    await message.reply("Видео получено! Скоро я научусь его обрабатывать.")

# Проверка здоровья для Render
@app.route('/')
def index():
    return "Бот работает!", 200

@app.route('/health')
def health():
    return "OK", 200

# Запуск бота в фоновом режиме
def run_bot():
    executor.start_polling(dp, skip_updates=True)

if __name__ == '__main__':
    # Запускаем бота в фоновом потоке
    import threading
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.start()
    
    # Запускаем Flask сервер
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
