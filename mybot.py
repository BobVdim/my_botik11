import uuid
import asyncio
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

TOKEN = "8391554514:AAGBDf4Qpk9fLlnnroN8stJt6pn2hSLRT4I"
CHANNEL_ID = "@amazing_factsRu"

bot = Bot(token=TOKEN)
dp = Dispatcher()

user_data = {}
alerts_db = {}
scheduled_posts = {}

ALERTS_FILE = "alerts.json"
SCHEDULE_FILE = "scheduled_posts.json"


# === Функции сохранения / загрузки ===
def load_json(filename):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


alerts_db = load_json(ALERTS_FILE)
scheduled_posts = load_json(SCHEDULE_FILE)


# === Главное меню ===
def main_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="📝 Создать новый пост")
    return kb.as_markup(resize_keyboard=True)


@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("Привет! 👋\nЯ помогу тебе создать и запланировать пост в канал.", reply_markup=main_menu())
    user_data[message.from_user.id] = {}


@dp.message(F.text == "📝 Создать новый пост")
async def new_post(message: types.Message):
    uid = message.from_user.id
    user_data[uid] = {"buttons": {}, "button_order": []}
    await message.answer("Отправь текст поста 👇", reply_markup=types.ReplyKeyboardRemove())


@dp.message()
async def collect_data(message: types.Message):
    uid = message.from_user.id
    if uid not in user_data:
        await message.answer("Нажми «📝 Создать новый пост» в меню.", reply_markup=main_menu())
        return

    data = user_data[uid]

    # 1️⃣ Текст поста
    if "text" not in data:
        data["text"] = message.text
        skip_kb = InlineKeyboardBuilder()
        skip_kb.button(text="➡️ Пропустить фото", callback_data="skip_photo")
        await message.answer("Теперь отправь картинку (или пропусти):", reply_markup=skip_kb.as_markup())
        return

    # 2️⃣ Фото
    if "photo" not in data:
        if message.photo:
            data["photo"] = message.photo[-1].file_id
        else:
            await message.answer("Это не фото. Отправь картинку или нажми «Пропустить фото».")
            return
        await message.answer("Теперь добавь первую кнопку.\nВведи текст кнопки 👇")
        data["awaiting"] = "button_text"
        return

    # 3️⃣ Добавление кнопок
    if data.get("awaiting") == "button_text":
        data["current_button"] = {"text": message.text}
        await message.answer("Теперь введи текст для alert 👇")
        data["awaiting"] = "alert_text"
        return

    elif data.get("awaiting") == "alert_text":
        alert_text = message.text
        button_text = data["current_button"]["text"]
        btn_id = str(uuid.uuid4())[:8]

        alerts_db[btn_id] = alert_text
        save_json(ALERTS_FILE, alerts_db)

        data["buttons"][btn_id] = alert_text
        data["button_order"].append((btn_id, button_text))
        data.pop("current_button")
        data["awaiting"] = None

        builder = InlineKeyboardBuilder()
        builder.button(text="➕ Добавить ещё кнопку", callback_data="add_button")
        builder.button(text="➡️ Продолжить", callback_data="done_buttons")
        await message.answer("Кнопка добавлена ✅", reply_markup=builder.as_markup())
        return

    await message.answer("Нажми «📝 Создать новый пост», чтобы начать заново.", reply_markup=main_menu())


@dp.callback_query(F.data == "skip_photo")
async def skip_photo(callback: types.CallbackQuery):
    uid = callback.from_user.id
    if uid not in user_data:
        await callback.answer("Сначала введи текст поста.", show_alert=True)
        return
    user_data[uid]["photo"] = None
    user_data[uid]["awaiting"] = "button_text"
    await callback.message.edit_text("Теперь добавь первую кнопку.\nВведи текст кнопки 👇")
    await callback.answer()


@dp.callback_query(F.data == "add_button")
async def add_button(callback: types.CallbackQuery):
    uid = callback.from_user.id
    user_data[uid]["awaiting"] = "button_text"
    await callback.message.edit_text("Введи текст новой кнопки 👇")
    await callback.answer()


@dp.callback_query(F.data == "done_buttons")
async def done_buttons(callback: types.CallbackQuery):
    uid = callback.from_user.id
    await show_preview(callback.message, uid)
    await callback.answer()


async def show_preview(message: types.Message, uid: int):
    data = user_data[uid]
    builder = InlineKeyboardBuilder()

    for btn_id, btn_text in data["button_order"]:
        builder.button(text=btn_text, callback_data=f"alertid:{btn_id}")

    builder.adjust(len(data["button_order"]))

    if data.get("photo"):
        await message.answer_photo(data["photo"], caption=data["text"], reply_markup=builder.as_markup())
    else:
        await message.answer(data["text"], reply_markup=builder.as_markup())

    confirm_kb = InlineKeyboardBuilder()
    confirm_kb.button(text="✅ Опубликовать сейчас", callback_data="publish_now")
    confirm_kb.button(text="🕒 Запланировать", callback_data="schedule_post")
    confirm_kb.button(text="❌ Отменить", callback_data="publish_no")
    await message.answer("Что делаем с этим постом?", reply_markup=confirm_kb.as_markup())


@dp.callback_query(F.data == "publish_no")
async def cancel_publish(callback: types.CallbackQuery):
    uid = callback.from_user.id
    user_data.pop(uid, None)
    await callback.message.edit_text("❌ Публикация отменена.")
    await callback.answer()


@dp.callback_query(F.data == "publish_now")
async def publish_now(callback: types.CallbackQuery):
    uid = callback.from_user.id
    await publish_to_channel(uid)
    await callback.message.edit_text("✅ Пост опубликован!")
    await callback.answer()


@dp.callback_query(F.data == "schedule_post")
async def ask_schedule_time(callback: types.CallbackQuery):
    uid = callback.from_user.id
    user_data[uid]["awaiting"] = "schedule_time"
    await callback.message.edit_text("🕓 Введи дату и время публикации в формате:\n`10.11.2025 20:30`", parse_mode="Markdown")
    await callback.answer()


@dp.message(F.text.regexp(r"^\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$"))
async def handle_schedule_time(message: types.Message):
    uid = message.from_user.id
    if uid not in user_data or user_data[uid].get("awaiting") != "schedule_time":
        return

    try:
        schedule_time = datetime.strptime(message.text, "%d.%m.%Y %H:%M")
        now = datetime.now()
        if schedule_time <= now:
            await message.answer("⚠️ Укажи время в будущем.")
            return

        post_id = str(uuid.uuid4())[:8]
        scheduled_posts[post_id] = {
            "uid": uid,
            "data": user_data[uid],
            "time": schedule_time.isoformat()
        }
        save_json(SCHEDULE_FILE, scheduled_posts)

        await message.answer(f"✅ Пост запланирован на {schedule_time.strftime('%d.%m.%Y %H:%M')}")
        user_data.pop(uid, None)
    except ValueError:
        await message.answer("❌ Неверный формат. Используй формат: `10.11.2025 20:30`", parse_mode="Markdown")


async def publish_to_channel(uid: int, data_override=None):
    data = data_override or user_data.get(uid)
    if not data:
        return

    kb = InlineKeyboardBuilder()
    for btn_id, btn_text in data["button_order"]:
        kb.button(text=btn_text, callback_data=f"alertid:{btn_id}")
    kb.adjust(len(data["button_order"]))

    if data.get("photo"):
        await bot.send_photo(CHANNEL_ID, data["photo"], caption=data["text"], reply_markup=kb.as_markup())
    else:
        await bot.send_message(CHANNEL_ID, data["text"], reply_markup=kb.as_markup())


async def schedule_checker():
    """Проверяет каждые 30 сек — не пора ли опубликовать пост."""
    while True:
        now = datetime.now()
        to_delete = []
        for post_id, post in scheduled_posts.items():
            schedule_time = datetime.fromisoformat(post["time"])
            if now >= schedule_time:
                await publish_to_channel(post["uid"], post["data"])
                to_delete.append(post_id)

        for post_id in to_delete:
            scheduled_posts.pop(post_id, None)
            save_json(SCHEDULE_FILE, scheduled_posts)

        await asyncio.sleep(30)


@dp.callback_query(F.data.startswith("alertid:"))
async def alert(callback: types.CallbackQuery):
    btn_id = callback.data.split("alertid:")[1]
    text = alerts_db.get(btn_id, "ℹ️ Это пример alert-сообщения.")
    await callback.answer(text, show_alert=True)


async def main():
    print("🚀 Бот запущен и готов к работе!")
    asyncio.create_task(schedule_checker())  # Запускаем проверку отложенных постов
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
