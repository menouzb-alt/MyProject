import asyncio
from aiogram import Bot, Dispatcher
from aiogram.types import Message
import os

TOKEN = os.getenv("8080590843:AAEvo9MygGH8RN1axbsnmzSIFzbaK_dxx0A")  # Render env variable dan oladi
bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message()
async def echo(message: Message):
    await message.answer(f"Salom jigar 👊 Siz yozdingiz: {message.text}")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
