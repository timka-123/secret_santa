from urllib.parse import urlencode

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import config

COURSE_FRESHMAN_CALLBACK = "course:freshman"
COURSE_OTHER_CALLBACK = "course:other"
DORM_NONE_CALLBACK = "dorm:none"
DORM_SKIP_CALLBACK = "dorm:skip"
ROOM_SKIP_CALLBACK = "room:skip"


def login_button() -> InlineKeyboardMarkup:
    params = {
        "response_type": "code",
        "client_id": config.yandex_id_client_id,
    }
    if config.yandex_id_redirect_uri:
        params["redirect_uri"] = config.yandex_id_redirect_uri

    url = f"https://oauth.yandex.ru/authorize?{urlencode(params)}"
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔐 Авторизоваться через Яндекс ID", url=url))
    return builder.as_markup()


def course_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🐣 1 курс (пекус)", callback_data=COURSE_FRESHMAN_CALLBACK)
    )
    builder.row(
        InlineKeyboardButton(text="🎓 2 курс и старше", callback_data=COURSE_OTHER_CALLBACK)
    )
    return builder.as_markup()


def dormitory_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🏠 Не живу в общежитии", callback_data=DORM_NONE_CALLBACK)
    )
    builder.row(
        InlineKeyboardButton(text="🙈 Не хочу указывать", callback_data=DORM_SKIP_CALLBACK)
    )
    return builder.as_markup()


def room_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🙈 Не хочу указывать", callback_data=ROOM_SKIP_CALLBACK)
    )
    return builder.as_markup()


def rules_keyboard() -> InlineKeyboardMarkup | None:
    if not config.rules_url:
        return None
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📖 Подробные правила", url=config.rules_url))
    return builder.as_markup()
