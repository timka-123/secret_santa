from asyncio import get_event_loop
from logging import basicConfig, INFO

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from tortoise import Tortoise

from config import config, tortoise_config
from middlewares import CheckRegMiddleware
from handlers import (
    start_router,
    admin_router
)


bot = Bot(
    token=config.bot_token,
    default=DefaultBotProperties(
        parse_mode="HTML",
        protect_content=True
    )
)
dp = Dispatcher(
    storage=MemoryStorage(),
)


async def main():
    await Tortoise.init(config=tortoise_config)
    await Tortoise.generate_schemas()

    dp.update.outer_middleware.register(CheckRegMiddleware())

    dp.include_routers(
        start_router,
        admin_router
    )
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Перезапустить бота"),
            BotCommand(command="rules", description="Правила игры"),
        ]
    )
    await dp.start_polling(bot)


if __name__ == '__main__':
    basicConfig(level=INFO)
    get_event_loop().run_until_complete(main())
