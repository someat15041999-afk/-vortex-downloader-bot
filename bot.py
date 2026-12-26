import asyncio
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


class DownloadState(StatesGroup):
    waiting_link = State()
    waiting_quality = State()


def main_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="🎬 Скачать видео")
    builder.button(text="🎵 Скачать MP3")
    builder.button(text="❌ Отмена")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


@dp.message(CommandStart())
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я Vortex Downloader 🤖\n\n"
        "Выбери, что хочешь получить:",
        reply_markup=main_menu()
    )


@dp.message(lambda message: message.text == "🎬 Скачать видео")
async def video(message: types.Message, state: FSMContext):
    await state.update_data(format="video")
    await state.set_state(DownloadState.waiting_link)
    await message.answer("🎬 Отправь ссылку на своё видео или видео, которое разрешено скачивать.")


@dp.message(lambda message: message.text == "🎵 Скачать MP3")
async def audio(message: types.Message, state: FSMContext):
    await state.update_data(format="audio")
    await state.set_state(DownloadState.waiting_link)
    await message.answer("🎵 Отправь ссылку на разрешённое для скачивания видео.")


@dp.message(lambda message: message.text == "❌ Отмена")
async def cancel(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=main_menu())


@dp.message(DownloadState.waiting_link)
async def get_link(message: types.Message, state: FSMContext):
    link = message.text.strip() if message.text else ""

    if "youtube.com" not in link and "youtu.be" not in link:
        await message.answer("❗ Отправь корректную ссылку YouTube.")
        return

    await state.update_data(link=link)
    data = await state.get_data()

    if data["format"] == "audio":
        await message.answer(
            "🎵 Ссылка получена!\n"
            "Обработку MP3 подключим следующим этапом."
        )
        await state.clear()
        return

    builder = InlineKeyboardBuilder()

    for quality in ["360p", "480p", "720p", "1080p"]:
        builder.button(text=quality, callback_data=f"quality_{quality}")

    builder.adjust(2)

    await state.set_state(DownloadState.waiting_quality)
    await message.answer(
        "⚙️ Выбери качество видео:",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(DownloadState.waiting_quality)
async def choose_quality(callback: types.CallbackQuery, state: FSMContext):
    quality = callback.data.replace("quality_", "")

    await callback.message.edit_text(
        f"✅ Выбрано качество: {quality}\n\n"
        "Функцию загрузки подключим следующим этапом."
    )

    await callback.answer()
    await state.clear()


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
