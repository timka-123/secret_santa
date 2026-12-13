import asyncio
import logging

import sentry_sdk
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from tortoise import Tortoise

from config import config, tortoise_config
from handlers import admin_router, start_router

logger = logging.getLogger(__name__)


async def main() -> None:
    if config.sentry_dsn:
        sentry_sdk.init(
            dsn=config.sentry_dsn,
            traces_sample_rate=1.0,
            profiles_sample_rate=1.0,
        )

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(
            parse_mode="HTML",
            protect_content=True,
        ),
    )
    dp = Dispatcher(storage=MemoryStorage())

    await Tortoise.init(config=tortoise_config)
    await Tortoise.generate_schemas()

    dp.include_routers(
        start_router,
        admin_router,
    )

    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Перезапустить бота"),
                BotCommand(command="rules", description="Правила игры"),
            ]
        )
        await dp.start_polling(bot)
    finally:
        await Tortoise.close_connections()
        await bot.session.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    asyncio.run(main())
