import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = "8391554514:AAGBDf4Qpk9fLlnnroN8stJt6pn2hSLRT4I"

bot = Bot(token=TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def start(message: types.Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔮 Показать факт", callback_data="show_fact")]
        ]
    )
    await message.answer("Привет! 👋 Нажми на кнопку, чтобы увидеть факт.", reply_markup=keyboard)


@dp.callback_query(F.data == "show_fact")
async def show_fact(callback_query: types.CallbackQuery):
    text = (
        "🌌 *Необычный факт:*\n\n"
        "Такое происходит раз в 248 лет и длится около 20 лет.\n"
        "🌍 Астрономия умеет удивлять!"
    )
    await callback_query.answer(text, show_alert=True)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
