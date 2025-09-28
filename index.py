import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
import asyncio

API_TOKEN = "8080590843:AAEvo9MygGH8RN1axbsnmzSIFzbaK_dxx0A"  # BotFather dan olgan token
NGROK_URL = "https://supersaintly-subarcuated-jeanmarie.ngrok-free.dev"  # ngrok HTTPS link

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ID raqamingizni yozing",
                              web_app=WebAppInfo(url=f"{NGROK_URL}/miniapp"))]
    ])
    await message.answer("Salom! 👋 Mini Appni ochish uchun tugmani bosing:", reply_markup=keyboard)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
