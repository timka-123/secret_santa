import logging
from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from database import User
from keyboards import (
    CHAT_EXIT_CALLBACK,
    CHAT_TO_RECIPIENT_CALLBACK,
    CHAT_TO_SANTA_CALLBACK,
    chat_exit_keyboard,
    chat_menu_keyboard,
    reply_to_recipient_keyboard,
    reply_to_santa_keyboard,
)
from states import ChatStates

logger = logging.getLogger(__name__)
router = Router()


async def _relay_message(
    message: Message,
    target_telegram_id: int,
    header_html: str,
    reply_markup: InlineKeyboardMarkup,
) -> bool:
    try:
        if message.text is not None:
            await message.bot.send_message(
                chat_id=target_telegram_id,
                text=f"{header_html}\n\n{escape(message.text)}",
                reply_markup=reply_markup,
            )
        else:
            await message.bot.send_message(
                chat_id=target_telegram_id,
                text=header_html,
            )
            await message.copy_to(
                chat_id=target_telegram_id,
                reply_markup=reply_markup,
            )
    except TelegramAPIError as exc:
        logger.warning("Failed to relay chat message to %s: %s", target_telegram_id, exc)
        return False
    return True


@router.message(Command("chat"))
async def chat_command(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await message.answer("Сначала заверши регистрацию через /start.")
        return

    child = await User.get_or_none(id=user.child_id) if user.child_id else None
    santa = await User.get_santa_for(user)

    keyboard = chat_menu_keyboard(
        has_recipient=child is not None,
        has_santa=santa is not None,
    )
    if keyboard is None:
        await message.answer(
            "💬 Анонимный чат станет доступен после жеребьёвки. "
            "В нём можно будет спокойно договориться о передаче подарка."
        )
        return

    await state.clear()
    await message.answer(
        "💬 <b>Анонимный чат для передачи подарка</b>\n\n"
        "Выбери, кому хочешь написать:",
        reply_markup=keyboard,
    )


@router.message(Command("cancel"))
async def cancel_chat_command(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    if current_state in {
        ChatStates.messaging_recipient.state,
        ChatStates.messaging_santa.state,
    }:
        await state.clear()
        await message.answer("✅ Вышел из режима чата. Вернуться можно через /chat или /start.")
        return

    await message.answer("Сейчас нет активного чата.")


@router.callback_query(F.data == CHAT_EXIT_CALLBACK)
async def exit_chat_callback(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await call.answer("Чат закрыт")
    if call.message:
        await call.message.answer(
            "✅ Вышел из режима чата. Вернуться можно через /chat или /start."
        )


@router.callback_query(F.data == CHAT_TO_RECIPIENT_CALLBACK)
async def start_chat_with_recipient(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    recipient = await User.get_or_none(id=user.child_id) if user.child_id else None
    if recipient is None:
        await call.answer("Твой получатель ещё не назначен.", show_alert=True)
        return

    await state.set_state(ChatStates.messaging_recipient)
    await call.answer()
    if call.message:
        await call.message.answer(
            f"🎅 <b>Анонимный чат с получателем ({escape(recipient.full_name)})</b>\n\n"
            "Отправляй сообщения ниже — я передам их от имени Тайного Санты, "
            "не раскрывая тебя. Можно писать текстом или отправлять фото/стикеры.\n\n"
            "Чтобы закончить, нажми кнопку ниже или отправь /cancel.",
            reply_markup=chat_exit_keyboard(),
        )


@router.callback_query(F.data == CHAT_TO_SANTA_CALLBACK)
async def start_chat_with_santa(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    santa = await User.get_santa_for(user)
    if santa is None:
        await call.answer("Твой Тайный Санта ещё не назначен.", show_alert=True)
        return

    await state.set_state(ChatStates.messaging_santa)
    await call.answer()
    if call.message:
        await call.message.answer(
            "🎁 <b>Чат с твоим Тайным Сантой</b>\n\n"
            "Отправляй сообщения ниже — я передам их твоему Санте, "
            "чтобы вы могли договориться, как и когда передать подарок.\n\n"
            "Чтобы закончить, нажми кнопку ниже или отправь /cancel.",
            reply_markup=chat_exit_keyboard(),
        )


@router.message(ChatStates.messaging_recipient)
async def forward_to_recipient(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if message.text and message.text.startswith("/"):
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    recipient = await User.get_or_none(id=user.child_id) if user and user.child_id else None
    if recipient is None:
        await state.clear()
        await message.answer("❌ Не удалось найти твоего получателя. Нажми /start.")
        return

    delivered = await _relay_message(
        message=message,
        target_telegram_id=recipient.telegram_id,
        header_html="🎅 <b>Сообщение от твоего Тайного Санты:</b>",
        reply_markup=reply_to_santa_keyboard(),
    )
    if delivered:
        await message.answer(
            "✅ Анонимно отправлено получателю! Можешь писать дальше или выйти из чата.",
            reply_markup=chat_exit_keyboard(),
        )
    else:
        await message.answer(
            "❌ Не удалось доставить сообщение получателю (возможно, он заблокировал бота).",
            reply_markup=chat_exit_keyboard(),
        )


@router.message(ChatStates.messaging_santa)
async def forward_to_santa(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if message.text and message.text.startswith("/"):
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    santa = await User.get_santa_for(user) if user else None
    if user is None or santa is None:
        await state.clear()
        await message.answer("❌ Не удалось найти твоего Тайного Санту. Нажми /start.")
        return

    delivered = await _relay_message(
        message=message,
        target_telegram_id=santa.telegram_id,
        header_html=f"🎁 <b>Сообщение от твоего получателя ({escape(user.full_name)}):</b>",
        reply_markup=reply_to_recipient_keyboard(),
    )
    if delivered:
        await message.answer(
            "✅ Отправлено твоему Тайному Санте! Можешь писать дальше или выйти из чата.",
            reply_markup=chat_exit_keyboard(),
        )
    else:
        await message.answer(
            "❌ Не удалось доставить сообщение твоему Санте (возможно, он заблокировал бота).",
            reply_markup=chat_exit_keyboard(),
        )
