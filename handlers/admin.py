import logging
import random
from html import escape
from uuid import uuid4

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import config
from database import User

logger = logging.getLogger(__name__)

router = Router()
router.message.filter(F.from_user.id == config.admin_id)


@router.message(Command("redeem"))
async def redeem(message: Message) -> None:
    status_msg = await message.answer("<i>Подождите...</i>")

    users = await User.filter(is_registered=True, child=None).all()
    if len(users) <= 1:
        await status_msg.edit_text("Недостаточно участников для жеребьёвки.")
        return

    random.shuffle(users)
    failed: list[str] = []

    for i, user in enumerate(users):
        pair = users[(i + 1) % len(users)]
        user.child = pair
        await user.save(update_fields=["child_id"])

        text = (
            "<b>🎉 Нашёл для тебя цель!</b>\n\n"
            f"🙂 Цель: <code>{escape(pair.full_name)}</code> ({escape(pair.display_username)})\n"
            f"🏠 Общежитие и комната: <code>{escape(pair.format_location())}</code>\n"
            f"✉️ Пожелания: <code>{escape(pair.want_to_receive)}</code>"
        )
        try:
            sent = await message.bot.send_message(chat_id=user.telegram_id, text=text)
            await sent.pin(disable_notification=True)
        except TelegramAPIError as exc:
            logger.warning("Failed to notify user %s during redeem: %s", user.telegram_id, exc)
            failed.append(f"{user.display_username} ({user.telegram_id})")

    summary = f"✅ Жеребьёвка завершена! Распределено участников: {len(users)}."
    if failed:
        summary += "\n\n⚠️ Не удалось отправить сообщение:\n" + "\n".join(failed)
    await status_msg.edit_text(summary)


@router.message(Command("adduser"))
async def add_user(message: Message, command: CommandObject) -> None:
    parts = (command.args or "").split()
    if len(parts) < 4:
        await message.reply("Использование: <code>/adduser telegram_id username name surname</code>")
        return

    try:
        telegram_id = int(parts[0])
    except ValueError:
        await message.reply("❌ telegram_id должен быть числом.")
        return

    username = parts[1].lstrip("@") or None
    name = parts[2]
    surname = " ".join(parts[3:])

    await User.create(
        id=uuid4(),
        telegram_id=telegram_id,
        username=username,
        name=name,
        surname=surname,
    )
    await message.reply("✅ Пользователь добавлен.")


@router.message(Command("send"))
async def send_to_everyone(message: Message, command: CommandObject) -> None:
    broadcast_text = (command.args or "").strip()
    if not broadcast_text:
        await message.reply("Укажите текст рассылки: <code>/send Текст сообщения</code>")
        return

    status_msg = await message.answer("⏳")
    users = await User.filter(is_registered=True).all()
    sent_count = 0
    failed_count = 0

    for user in users:
        try:
            await message.bot.send_message(chat_id=user.telegram_id, text=broadcast_text)
            sent_count += 1
        except TelegramAPIError as exc:
            logger.warning("Failed to send broadcast to %s: %s", user.telegram_id, exc)
            failed_count += 1

    await status_msg.edit_text(f"✅ Отправлено: {sent_count}, ошибок: {failed_count}.")


# @router.message(Command("export"))
# async def export_users(message: Message) -> None:
#     users = await User.filter(is_registered=True).all()
#     text = "<b>Список пользователей</b>\n\n"
#     for user in users:
#         child = await User.get_or_none(id=user.child_id) if user.child_id else None
#         child_info = (
#             f"{escape(child.display_username)} ({escape(child.full_name)})"
#             if child
#             else "не назначен"
#         )
#         text += f"{escape(user.display_username)} ({escape(user.full_name)}) -> {child_info}\n"
#     await message.reply(text)


@router.message(Command("send_results"))
async def send_results(message: Message) -> None:
    status_msg = await message.answer("⏳")
    users = await User.filter(is_registered=True).all()
    sent_count = 0
    failed_count = 0

    for user in users:
        builder = InlineKeyboardBuilder()
        builder.add(
            InlineKeyboardButton(text="Посмотреть", callback_data="results")
        )
        try:
            await message.bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    "👋 Всем привет!\n\n"
                    "К сожалению, всё хорошее заканчивается, и наша игра тоже. "
                    "Хотим поблагодарить всех, кто активно принимал участие в ней.\n\n"
                    "Мы подготовили кнопку для того, чтобы посмотреть, кто тебе дарил(а).\n\n"
                    "P.S. Это автоматическая рассылка, не отвечайте на неё."
                ),
                reply_markup=builder.as_markup(),
            )
            sent_count += 1
        except TelegramAPIError as exc:
            logger.warning("Failed to send results to %s: %s", user.telegram_id, exc)
            failed_count += 1

    await status_msg.edit_text(f"✅ Рассылка завершена. Отправлено: {sent_count}, ошибок: {failed_count}.")
