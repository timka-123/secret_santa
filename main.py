import asyncio
import logging

import sentry_sdk
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from tortoise import Tortoise

from config import config, tortoise_config
from handlers import admin_router, chat_router, profile_router, start_router

logger = logging.getLogger(__name__)


async def ensure_schema_columns() -> None:
    conn = Tortoise.get_connection("default")
    await conn.execute_script(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS course_group VARCHAR(16);"
    )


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
    await ensure_schema_columns()

    dp.include_routers(
        start_router,
        profile_router,
        chat_router,
        admin_router,
    )

    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Профиль / Перезапустить бота"),
                BotCommand(command="edit", description="Изменить свои данные (курс, общага, комната, пожелания)"),
                BotCommand(command="chat", description="Анонимный чат с Сантой или получателем"),
                BotCommand(command="rules", description="Правила игры"),
                BotCommand(command="cancel", description="Отменить редактирование или выйти из чата"),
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
