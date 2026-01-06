import asyncio
import sqlite3
import os
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.asyncio import AsyncIOScheduler

TOKEN = "8499257265:AAGWvUtFojeH6tICSzdpr5soHBOMACZtHls"
CHAT_ID = 512099420  # временно, узнаем дальше

bot = Bot(TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler(timezone="Europe/Kyiv")

db = sqlite3.connect("payments.db")
cursor = db.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (
    user_id INTEGER,
    username TEXT,
    month TEXT,
    paid INTEGER,
    PRIMARY KEY (user_id, month)
)
""")
db.commit()

def month_key():
    return datetime.now().strftime("%Y-%m")

def month_name():
    return datetime.now().strftime("%B %Y")

keyboard = InlineKeyboardMarkup(
    inline_keyboard=[[InlineKeyboardButton(text="✅ Я оплатил", callback_data="paid")]]
)

@dp.callback_query(lambda c: c.data == "paid")
async def paid_callback(call: types.CallbackQuery):
    user = call.from_user
    month = month_key()

    cursor.execute(
        "SELECT paid FROM payments WHERE user_id=? AND month=?",
        (user.id, month)
    )
    if cursor.fetchone():
        await call.answer("Ты уже отмечен", show_alert=True)
        return

    cursor.execute(
        "INSERT INTO payments VALUES (?, ?, ?, 1)",
        (user.id, user.username, month)
    )
    db.commit()
    await call.answer("Оплата подтверждена ✅")

@dp.message(Command("status"))
async def status(message: types.Message):
    month = month_key()
    cursor.execute(
        "SELECT username FROM payments WHERE month=? AND paid=1",
        (month,)
    )
    paid = [f"@{u[0]}" for u in cursor.fetchall() if u[0]]
    text = f"📊 Оплаты за {month_name()}\n\n"
    text += "✅ Оплатили:\n" + ("\n".join(paid) if paid else "—")
    await message.answer(text)

@dp.message(Command("mark"))
async def mark_paid(message: types.Message):
    if not message.entities:
        await message.answer("Используй: /mark @username")
        return
    username = message.text.split("@")[-1]
    month = month_key()
    cursor.execute(
        "INSERT OR REPLACE INTO payments (user_id, username, month, paid) "
        "VALUES ((SELECT user_id FROM payments WHERE username=? LIMIT 1), ?, ?, 1)",
        (username, username, month)
    )
    db.commit()
    await message.answer(f"✅ @{username} отмечен как оплативший")

async def reminder():
    await bot.send_message(
        CHAT_ID,
        f"🔔 Оплата подписок за {month_name()}\n\n"
        "После того как оплатите,\n"
        "подтвердите оплату ниже кнопкой\n"
        "«Я оплатил»",
        reply_markup=keyboard
    )

async def main():
    for day in [30, 6, 7, 8]:
        scheduler.add_job(reminder, "cron", day=day, hour=10, minute=0)
    scheduler.start()
    await dp.start_polling(bot)
asyncio.run(main())

