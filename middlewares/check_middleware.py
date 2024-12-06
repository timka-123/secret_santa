import asyncio
import logging
from typing import Any, Callable, Dict, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, InlineKeyboardButton, Update
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import User


class CheckRegMiddleware(BaseMiddleware):
    def __init__(self):
        super().__init__()

    async def __call__(
            self, 
            handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
            event: Update, 
            data: Dict[str, Any]
    ):
        event_user = data["event_from_user"]
        if event_user.is_bot:
            return
        user = await User.get_or_none(telegram_id=event_user.id)
        if not user:
            return await event.bot.send_message(event_user.id, "Этот аккаунт не добавлен администратором в базу данных")
        if not user.is_registered:
            if event.callback_query:
                if event.callback_query.data == "confirm":
                    data['user'] = user
                    return await handler(event, data)
            builder = InlineKeyboardBuilder()
            builder.add(
                InlineKeyboardButton(
                    text="Прочитать правила",
                    url="https://telegra.ph/Usloviya-uchastiya-v-igre-Tajnyj-Santa-12-06"
                ),
                InlineKeyboardButton(
                    text="Подтвердить участие",
                    callback_data="confirm"
                )
            )
            return await event.bot.send_message(user.telegram_id, "🎅 Чтобы продолжить, ознакомьтесь и подтвердите свое участие в игре, используя клавиатуру ниже", reply_markup=builder.as_markup())
        data['user'] = user
        return await handler(event, data)
    