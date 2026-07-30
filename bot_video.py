from aiogram import types
import os
import uuid
import logging
import subprocess
from app import dp, bot

# Простой state для выбора режима пользователем
USER_MODE = {}  # chat_id -> mode

@dp.message_handler(lambda message: message.text in ["Make short reel", "Make music reel", "Make story"])
async def handle_menu(message: types.Message):
    mode = message.text
    USER_MODE[message.chat.id] = mode
    await message.reply(f"Режим '{mode}' выбран. Пожалуйста, отправьте видео (mp4/mov) или фото (jpg/png/heic). Можно также приложить mp3, если хотите заменить звук.")


def _save_file(file: types.File, dest_path: str):
    # file: aiogram.types.File
    file_path = file.file_path
    # используем bot.download_file_by_id (async) рекомендуется, but here file is already File object
    return

@dp.message_handler(content_types=['video', 'document', 'photo', 'audio'])
async def handle_upload(message: types.Message):
    chat_id = message.chat.id
    mode = USER_MODE.get(chat_id)
    if not mode:
        await message.reply("Пожалуйста, сначала выберите действие из меню (Make short reel / Make music reel / Make story).")
        return

    await message.reply("Файл получен, загружаю и обрабатываю. Подождите, это может занять несколько секунд...")

    # Создаем временную папку
    tmp_dir = os.path.join("/tmp", f"tgproc_{uuid.uuid4().hex}")
    os.makedirs(tmp_dir, exist_ok=True)

    input_path = None
    audio_path = None
    track_name = None

    # Сохраняем присланные файлы
    try:
        if message.video:
            f = await bot.get_file(message.video.file_id)
            input_path = os.path.join(tmp_dir, "input_video.mp4")
            await f.download(destination=input_path)
        elif message.document:
            f = await bot.get_file(message.document.file_id)
            filename = message.document.file_name or "file"
            input_path = os.path.join(tmp_dir, filename)
            await f.download(destination=input_path)
        elif message.photo:
            # берем самое большое фото
            photo = message.photo[-1]
            f = await bot.get_file(photo.file_id)
            input_path = os.path.join(tmp_dir, "input_photo.jpg")
            await f.download(destination=input_path)
        elif message.audio:
            f = await bot.get_file(message.audio.file_id)
            audio_path = os.path.join(tmp_dir, "input_audio.mp3")
            await f.download(destination=audio_path)

        # Если сообщение содержит также аудио или документ + audio in caption? For simplicity skip.

        # If user previously uploaded audio in same chat - not implemented persistence; user can send audio after video to reprocess.

        # Если нет видео (например, прислали фото), it will be handled as image->video in processing.

        out_path = os.path.join(tmp_dir, "out.mp4")

        cmd = ["python3", "scripts/make_video.py", "--mode", mode, "--out", out_path]
        if input_path:
            cmd.extend(["--input", input_path])
        if audio_path:
            cmd.extend(["--audio", audio_path])
        # track name from caption (if provided)
        if message.caption:
            cmd.extend(["--track", message.caption])

        # Запускаем обработку
        proc = subprocess.run(cmd, capture_output=True, text=True)
        logging.info("make_video stdout: %s", proc.stdout)
        logging.info("make_video stderr: %s", proc.stderr)

        if proc.returncode != 0 or not os.path.exists(out_path):
            await message.reply("Не удалось обработать видео. Посмотрите логи и попробуйте другой файл.")
            return

        # Отправляем результат
        await bot.send_chat_action(chat_id, action=types.ChatActions.UPLOAD_VIDEO)
        with open(out_path, "rb") as f:
            await bot.send_video(chat_id, f, caption="Готово! Вот ваш ролик.")

    except Exception as e:
        logging.exception("Ошибка при обработке файлов: %s", e)
        await message.reply("Произошла ошибка при обработке. Подробности в логах сервера.")
    finally:
        # Очистка временных файлов
        try:
            import shutil
            shutil.rmtree(tmp_dir)
        except Exception:
            pass
