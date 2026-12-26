import asyncio
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: types.Message):
    builder = ReplyKeyboardBuilder()
    builder.button(text="🎬 Скачать видео")
    builder.button(text="🎵 Скачать MP3")
    builder.adjust(1)

    await message.answer(
        "Привет! Я Vortex Downloader 🤖\n\n"
        "Отправь ссылку на YouTube и выбери нужный формат.",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )

@dp.message()
async def handle_message(message: types.Message):
    if message.text and "youtube.com" in message.text or message.text and "youtu.be" in message.text:
        await message.answer(
            "Ссылка получена! 🎬\n"
            "Функция загрузки будет подключена следующим этапом."
        )
    else:
        await message.answer("Отправь ссылку на YouTube.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())