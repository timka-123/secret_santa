from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .chat import CHAT_TO_RECIPIENT_CALLBACK, CHAT_TO_SANTA_CALLBACK

EDIT_MENU_CALLBACK = "edit:menu"
EDIT_COURSE_CALLBACK = "edit:course"
EDIT_COURSE_FRESHMAN_CALLBACK = "edit:course:freshman"
EDIT_COURSE_OTHER_CALLBACK = "edit:course:other"
EDIT_DORMITORY_CALLBACK = "edit:dormitory"
EDIT_ROOM_CALLBACK = "edit:room"
EDIT_WANTED_CALLBACK = "edit:wanted"
EDIT_BACK_CALLBACK = "edit:back"
EDIT_CANCEL_CALLBACK = "edit:cancel"
EDIT_DORM_NONE_CALLBACK = "edit:dorm:none"
EDIT_DORM_SKIP_CALLBACK = "edit:dorm:skip"
EDIT_ROOM_SKIP_CALLBACK = "edit:room:skip"
EDIT_ROOM_KEEP_CALLBACK = "edit:room:keep"


def profile_menu_keyboard(has_recipient: bool, has_santa: bool) -> InlineKeyboardMarkup:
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
    builder.row(
        InlineKeyboardButton(
            text="✏️ Изменить свои данные",
            callback_data=EDIT_MENU_CALLBACK,
        )
    )
    return builder.as_markup()


def edit_profile_keyboard(
    can_edit_room: bool,
    can_edit_course: bool = True,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if can_edit_course:
        builder.row(
            InlineKeyboardButton(
                text="🎓 Изменить курс",
                callback_data=EDIT_COURSE_CALLBACK,
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="🏠 Изменить общежитие",
            callback_data=EDIT_DORMITORY_CALLBACK,
        )
    )
    if can_edit_room:
        builder.row(
            InlineKeyboardButton(
                text="🚪 Изменить комнату",
                callback_data=EDIT_ROOM_CALLBACK,
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="🎁 Изменить пожелания",
            callback_data=EDIT_WANTED_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="⬅️ Назад к профилю",
            callback_data=EDIT_BACK_CALLBACK,
        )
    )
    return builder.as_markup()


def edit_course_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🐣 1 курс (пекус)",
            callback_data=EDIT_COURSE_FRESHMAN_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🎓 2 курс и старше",
            callback_data=EDIT_COURSE_OTHER_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=EDIT_CANCEL_CALLBACK,
        )
    )
    return builder.as_markup()


def edit_dormitory_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="🏠 Не живу в общежитии",
            callback_data=EDIT_DORM_NONE_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🙈 Не хочу указывать",
            callback_data=EDIT_DORM_SKIP_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=EDIT_CANCEL_CALLBACK,
        )
    )
    return builder.as_markup()


def edit_room_keyboard(current_room: str | None = None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if current_room:
        builder.row(
            InlineKeyboardButton(
                text=f"✅ Оставить текущую ({current_room})",
                callback_data=EDIT_ROOM_KEEP_CALLBACK,
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="🙈 Не хочу указывать",
            callback_data=EDIT_ROOM_SKIP_CALLBACK,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=EDIT_CANCEL_CALLBACK,
        )
    )
    return builder.as_markup()


def edit_cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data=EDIT_CANCEL_CALLBACK,
        )
    )
    return builder.as_markup()
