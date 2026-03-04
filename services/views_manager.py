import random

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from services.api import get_views
from database.action_data_class import DataInteraction


async def send_view(chat_id: int, bot: Bot, session: DataInteraction):
    views = list(await session.get_views())
    if not views:
        try:
            await get_views(chat_id)
        except Exception:
            ...
        return
    while True:
        if not views:
            try:
                await get_views(chat_id)
            except Exception:
                ...
            return
        view = random.choice(views)
        if view.views >= view.limit:
            views.remove(view)
            continue
        break
    keyboard = None
    if view.text and view.url:
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=view.text, url=view.text)]]
        )
    try:
        await bot.copy_message(
            chat_id=chat_id,
            message_id=view.msg_id,
            from_chat_id=view.chat_id,
            reply_markup=keyboard
        )
    except Exception:
        return
    await session.update_views(view.id)
