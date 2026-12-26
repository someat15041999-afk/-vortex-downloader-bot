import os
import asyncio
import uuid
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from yt_dlp import YoutubeDL

TOKEN = os.getenv("BOT_TOKEN")
DOWNLOAD_DIR = Path("/tmp/vortex_downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

bot = Bot(token=TOKEN)
dp = Dispatcher()


class DownloadState(StatesGroup):
    waiting_video = State()
    waiting_mp3 = State()
    waiting_quality = State()


menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎬 Скачать видео")],
        [KeyboardButton(text="🎵 Скачать MP3")],
        [KeyboardButton(text="❌ Отмена")]
    ],
    resize_keyboard=True
)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я Vortex Downloader.\n\n"
        "Отправь ссылку на разрешённое для скачивания видео.",
        reply_markup=menu
    )


@dp.message(F.text == "❌ Отмена")
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=menu)


@dp.message(F.text == "🎬 Скачать видео")
async def video_start(message: Message, state: FSMContext):
    await state.set_state(DownloadState.waiting_video)
    await message.answer("Отправь ссылку на видео.")


@dp.message(F.text == "🎵 Скачать MP3")
async def mp3_start(message: Message, state: FSMContext):
    await state.set_state(DownloadState.waiting_mp3)
    await message.answer("Отправь ссылку на видео для извлечения аудио.")


@dp.message(DownloadState.waiting_video)
async def video_link(message: Message, state: FSMContext):
    await state.update_data(url=message.text)
    await state.set_state(DownloadState.waiting_quality)

    quality_menu = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="360p"), KeyboardButton(text="480p")],
            [KeyboardButton(text="720p"), KeyboardButton(text="1080p")],
            [KeyboardButton(text="❌ Отмена")]
        ],
        resize_keyboard=True
    )

    await message.answer("Выбери качество видео:", reply_markup=quality_menu)


async def download_file(url, mode, quality=None):
    filename = str(uuid.uuid4())
    output = str(DOWNLOAD_DIR / filename)

    options = {
        "outtmpl": output + ".%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "max_filesize": 49 * 1024 * 1024,
    }

    if mode == "video":
        options["format"] = (
            f"bestvideo[height<={quality}]+bestaudio/"
            f"best[height<={quality}]"
        )
        options["merge_output_format"] = "mp4"
    else:
        options["format"] = "bestaudio/best"

    def run_download():
        with YoutubeDL(options) as ydl:
            ydl.download([url])

    await asyncio.to_thread(run_download)

    files = list(DOWNLOAD_DIR.glob(filename + ".*"))

    if not files:
        raise Exception("Файл не найден после скачивания.")

    return files[0]


@dp.message(DownloadState.waiting_quality)
async def video_quality(message: Message, state: FSMContext):
    if message.text not in ["360p", "480p", "720p", "1080p"]:
        await message.answer("Выбери качество кнопкой.")
        return

    data = await state.get_data()
    await state.clear()

    status = await message.answer("⏳ Скачиваю видео...")

    try:
        file = await download_file(data["url"], "video", message.text[:-1])

        await status.edit_text("📤 Отправляю видео...")

        if file.stat().st_size > 49 * 1024 * 1024:
            raise Exception("Файл превышает лимит отправки Telegram.")

        from aiogram.types import FSInputFile
        await message.answer_video(FSInputFile(file), caption="Готово! 🎬")

        file.unlink(missing_ok=True)

    except Exception as e:
        await status.edit_text(f"Не удалось скачать видео: {e}")


@dp.message(DownloadState.waiting_mp3)
async def mp3_download(message: Message, state: FSMContext):
    await state.clear()
    status = await message.answer("⏳ Скачиваю аудио...")

    try:
        file = await download_file(message.text, "audio")

        if file.stat().st_size > 49 * 1024 * 1024:
            raise Exception("Файл превышает лимит отправки Telegram.")

        from aiogram.types import FSInputFile
        await message.answer_document(
            FSInputFile(file),
            caption="Аудио скачано! 🎵"
        )

        file.unlink(missing_ok=True)
        await status.delete()

    except Exception as e:
        await status.edit_text(f"Не удалось скачать аудио: {e}")


async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в Railway Variables")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
