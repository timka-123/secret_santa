from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Static action callbacks only: recipients are always resolved server-side from from_user.id.
CHAT_TO_RECIPIENT_CALLBACK = "chat:to_recipient"
CHAT_TO_SANTA_CALLBACK = "chat:to_santa"
CHAT_EXIT_CALLBACK = "chat:exit"


def chat_menu_keyboard(has_recipient: bool, has_santa: bool) -> InlineKeyboardMarkup | None:
    builder = InlineKeyboardBuilder()
    if has_recipient:
        builder.row(
            InlineKeyboardButton(
                text="🎅 Написать получателю (анонимно)",
                callback_data=CHAT_TO_RECIPIENT_CALLBACK,
            )
        )
    if has_santa:
        builder.row(
            InlineKeyboardButton(
                text="🎁 Написать моему Санте",
                callback_data=CHAT_TO_SANTA_CALLBACK,
            )
        )
    if not has_recipient and not has_santa:
        return None
    return builder.as_markup()


def chat_with_recipient_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🎅 Написать получателю (анонимно)",
            callback_data=CHAT_TO_RECIPIENT_CALLBACK,
        )
    )
    return builder.as_markup()


def reply_to_santa_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="💬 Ответить Тайному Санте",
            callback_data=CHAT_TO_SANTA_CALLBACK,
        )
    )
    return builder.as_markup()


def reply_to_recipient_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="💬 Ответить получателю (анонимно)",
            callback_data=CHAT_TO_RECIPIENT_CALLBACK,
        )
    )
    return builder.as_markup()


def chat_exit_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="❌ Выйти из чата",
            callback_data=CHAT_EXIT_CALLBACK,
        )
    )
    return builder.as_markup()
