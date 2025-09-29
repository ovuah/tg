import asyncio
import time
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import ChatInviteLink, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.exceptions import TelegramBadRequest

TOKEN = os.environ["TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
ADMIN_ID = int(os.environ["ADMIN_ID"])

bot = Bot(token=TOKEN)
dp = Dispatcher()
users = set()

async def is_user_subscribed(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status not in ["left", "kicked"]
    except TelegramBadRequest:
        return False

async def send_temp_link(message: types.Message):
    subscribed = await is_user_subscribed(message.chat.id)
    if subscribed:
        await message.answer("✅ Вы уже подписаны на канал!")
        return

    expire_time = int(time.time()) + 10
    link: ChatInviteLink = await bot.create_chat_invite_link(
        chat_id=CHANNEL_ID,
        expire_date=expire_time,
        member_limit=1
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Подпишись на канал", url=link.invite_link)]
        ]
    )

    sent_message = await message.answer(
        "Подпишись на канал, чтобы получить доступ:",
        reply_markup=keyboard
    )

    await asyncio.sleep(10)

    try:
        await bot.revoke_chat_invite_link(CHANNEL_ID, link.invite_link)
    except Exception:
        pass

    await sent_message.edit_text("⏰ Время истекло!")

@dp.message(CommandStart())
async def start_handler(message: types.Message):
    users.add(message.chat.id)
    asyncio.create_task(send_temp_link(message))

@dp.message()
async def admin_commands(message: types.Message):
    if message.chat.id == ADMIN_ID and message.text.startswith("/send "):
        text_to_send = message.text.replace("/send ", "", 1)
        sent_count = 0

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Подпишись на канал", url=f"https://t.me/+{CHANNEL_ID}")]
            ]
        )

        for user_id in users:
            try:
                await bot.send_message(user_id, text_to_send, reply_markup=keyboard)
                sent_count += 1
            except Exception:
                pass

        await message.answer(f"Рассылка завершена ✅ Отправлено {sent_count} пользователям")

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))