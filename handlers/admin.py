import logging
import random
from html import escape
from uuid import uuid4

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import config
from database import (
    COURSE_GROUP_FRESHMAN,
    COURSE_GROUP_LABELS,
    COURSE_GROUP_OTHER,
    User,
)
from keyboards import chat_with_recipient_keyboard

logger = logging.getLogger(__name__)

router = Router()
router.message.filter(F.from_user.id == config.admin_id)


@router.message(Command("stats"))
async def stats(message: Message) -> None:
    registered = await User.filter(is_registered=True).all()
    freshman_count = sum(1 for u in registered if u.course_group == COURSE_GROUP_FRESHMAN)
    other_count = sum(1 for u in registered if u.course_group == COURSE_GROUP_OTHER)
    unassigned_count = sum(1 for u in registered if u.course_group is None)
    matched_count = sum(1 for u in registered if u.child_id is not None)
    waiting_count = len(registered) - matched_count

    status_label = "открыт" if config.is_registration_open() else "закрыт"
    await message.answer(
        "<b>📊 Статистика Тайного Санты</b>\n\n"
        f"• Сбор заявок: <b>{status_label}</b> (до {escape(config.registration_deadline_text)})\n"
        f"• Всего зарегистрировано: <b>{len(registered)}</b>\n"
        f"• {COURSE_GROUP_LABELS[COURSE_GROUP_FRESHMAN]}: <b>{freshman_count}</b>\n"
        f"• {COURSE_GROUP_LABELS[COURSE_GROUP_OTHER]}: <b>{other_count}</b>\n"
        f"• Без указания курса: <b>{unassigned_count}</b>\n\n"
        f"• Уже распределены: <b>{matched_count}</b>\n"
        f"• Ждут жеребьёвку: <b>{waiting_count}</b>"
    )


@router.message(Command("redeem"))
async def redeem(message: Message) -> None:
    status_msg = await message.answer("<i>Подождите...</i>")

    users = await User.filter(is_registered=True, child=None).all()
    if len(users) <= 1:
        await status_msg.edit_text("Недостаточно участников для жеребьёвки.")
        return

    pools: dict[str, list[User]] = {
        COURSE_GROUP_FRESHMAN: [],
        COURSE_GROUP_OTHER: [],
    }
    without_group: list[User] = []

    for user in users:
        if user.course_group in pools:
            pools[user.course_group].append(user)
        else:
            without_group.append(user)

    distributed_summary: list[str] = []
    skipped_summary: list[str] = []
    failed: list[str] = []
    total_distributed = 0

    for group_key, pool in pools.items():
        group_label = COURSE_GROUP_LABELS[group_key]
        if not pool:
            continue
        if len(pool) == 1:
            lone_user = pool[0]
            skipped_summary.append(
                f"• {group_label}: только 1 участник "
                f"({escape(lone_user.full_name)}, {escape(lone_user.display_username)}) — пропущен"
            )
            continue

        random.shuffle(pool)
        for i, user in enumerate(pool):
            pair = pool[(i + 1) % len(pool)]
            user.child = pair
            await user.save(update_fields=["child_id"])

            text = (
                "<b>🎉 Нашёл для тебя цель!</b>\n\n"
                f"🙂 Цель: <code>{escape(pair.full_name)}</code> ({escape(pair.display_username)})\n"
                f"🏠 Общежитие и комната: <code>{escape(pair.format_location())}</code>\n"
                f"✉️ Пожелания: <code>{escape(pair.want_to_receive)}</code>\n\n"
                f"💰 Бюджет подарка: <b>{escape(config.budget_text)}</b>\n"
                f"🎄 Вручить подарок нужно до <b>{escape(config.gift_deadline_text)}</b> "
                "(чтобы никто не успел уехать домой).\n"
                "💬 Договориться о передаче можно анонимно по кнопке ниже или через /chat."
            )
            try:
                sent = await message.bot.send_message(
                    chat_id=user.telegram_id,
                    text=text,
                    reply_markup=chat_with_recipient_keyboard(),
                )
                try:
                    await sent.pin(disable_notification=True)
                except TelegramAPIError as pin_exc:
                    logger.debug("Failed to pin message for %s: %s", user.telegram_id, pin_exc)
            except TelegramAPIError as exc:
                logger.warning("Failed to notify user %s during redeem: %s", user.telegram_id, exc)
                failed.append(f"{user.display_username} ({user.telegram_id})")

        total_distributed += len(pool)
        distributed_summary.append(f"• {group_label}: {len(pool)}")

    if total_distributed == 0:
        lines = ["⚠️ Не удалось провести жеребьёвку — нет пулов с 2+ участниками."]
    else:
        lines = [
            f"✅ Жеребьёвка завершена! Всего распределено: <b>{total_distributed}</b>.",
            "",
            *distributed_summary,
        ]

    if skipped_summary:
        lines.extend(["", "⚠️ Пропущенные пулы:", *skipped_summary])

    if without_group:
        lines.append(
            f"\n⚠️ Без указания курса (не распределены): {len(without_group)} "
            "— " + ", ".join(escape(u.display_username) for u in without_group)
        )

    if failed:
        lines.extend(["", "⚠️ Не удалось отправить сообщение:", *failed])

    await status_msg.edit_text("\n".join(lines))


@router.message(Command("adduser"))
async def add_user(message: Message, command: CommandObject) -> None:
    parts = (command.args or "").split()
    if len(parts) < 4:
        await message.reply(
            "Использование: <code>/adduser telegram_id username name surname [freshman|other]</code>"
        )
        return

    try:
        telegram_id = int(parts[0])
    except ValueError:
        await message.reply("❌ telegram_id должен быть числом.")
        return

    course_group: str | None = None
    if len(parts) >= 5 and parts[-1] in {COURSE_GROUP_FRESHMAN, COURSE_GROUP_OTHER}:
        course_group = parts.pop()

    username = parts[1].lstrip("@") or None
    name = parts[2]
    surname = " ".join(parts[3:])

    await User.create(
        id=uuid4(),
        telegram_id=telegram_id,
        username=username,
        name=name,
        surname=surname,
        course_group=course_group,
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

    await status_msg.edit_text(
        f"✅ Рассылка завершена. Отправлено: {sent_count}, ошибок: {failed_count}."
    )
