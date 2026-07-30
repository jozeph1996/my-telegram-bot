# my-telegram-bot

Простой Telegram-бот на aiogram + Flask, подготовленный для деплоя на Render.

В репозитории:
- `app.py` — основной код (Flask + aiogram polling)
- `requirements.txt` — зависимости (запинены версии, в т.ч. `aiohttp==3.8.5`)
- `render.yaml` — конфигурация для Render (buildCommand обновляет pip/wheel/setuptools перед установкой)
- `runtime.txt` — версия Python: `python-3.11.x`
- `.env.example` — шаблон переменных окружения

Быстрый старт (локально):

1. Клонируйте репозиторий и перейдите в папку:

   git clone https://github.com/jozeph1996/my-telegram-bot.git
   cd my-telegram-bot

2. Создайте виртуальное окружение и активируйте его:

   python -m venv .venv
   source .venv/bin/activate   # macOS/Linux
   .\.venv\Scripts\activate  # Windows (PowerShell)

3. Обновите pip и установите зависимости:

   pip install --upgrade pip setuptools wheel
   pip install -r requirements.txt

4. Создайте файл `.env` по образцу `.env.example` и заполните ваш BOT_TOKEN (не коммитьте `.env`):

   cp .env.example .env
   # затем откройте .env и подставьте real token

5. Запустите локально:

   export BOT_TOKEN=ваш_токен   # macOS/Linux
   set BOT_TOKEN=ваш_токен      # Windows
   python app.py

Открыть в браузере: http://127.0.0.1:5000/ — должна быть страница "Бот работает!"

Деплой на Render (инструкция):

1. Зайдите в https://dashboard.render.com и создайте новый Web Service, подключив этот репозиторий (или используйте уже созданный сервис).
2. В настройках сервиса:
   - Убедитесь, что `runtime.txt` содержит `python-3.10`.
   - Build Command: (настроено в `render.yaml`) `pip install --upgrade pip setuptools wheel && pip install -r requirements.txt`.
   - Start Command: `python app.py`.
3. Добавьте переменную окружения в Settings → Environment → Environment Variables:
   - BOT_TOKEN = ваш_токен_бота
4. Нажмите Manual Deploy → Deploy latest commit и дождитесь логов.

Требуемые шаги при ошибках сборки:
- Если в логах видно `Failed building wheel for ...` или ошибка gcc, убедитесь, что Build Command обновляет `pip setuptools wheel` (в `render.yaml` уже сделано).
- Если всё равно сборка падает — пришлите последние 20-30 строк логов (особенно `ERROR`/`Traceback`) — я помогу.

Полезные команды для отладки:
- Перезапустить ручной деплой на Render: Manual Deploy → Deploy latest commit
- Посмотреть логи: вкладка Logs в сервисе Render

Безопасность:
- Никогда не коммитьте реальный BOT_TOKEN в репозиторий. Используйте переменные окружения или Secret в Render.

Если хотите — я могу:
- продолжить правки в репозитории (README и .gitignore добавлены),
- помочь интерпретировать новые логи после следующего деплоя,
- добавить CI или дополнительные файлы конфигурации.

Удачи — после деплоя пришлите, пожалуйста, последние строки логов, если что-то пойдёт не так, и я поправлю.
