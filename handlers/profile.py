import logging
from contextlib import suppress
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import config
from database import (
    COURSE_GROUP_FRESHMAN,
    COURSE_GROUP_OTHER,
    NO_DORMITORY_VALUE,
    User,
)
from keyboards import (
    EDIT_BACK_CALLBACK,
    EDIT_CANCEL_CALLBACK,
    EDIT_COURSE_CALLBACK,
    EDIT_COURSE_FRESHMAN_CALLBACK,
    EDIT_COURSE_OTHER_CALLBACK,
    EDIT_DORM_NONE_CALLBACK,
    EDIT_DORM_SKIP_CALLBACK,
    EDIT_DORMITORY_CALLBACK,
    EDIT_MENU_CALLBACK,
    EDIT_ROOM_CALLBACK,
    EDIT_ROOM_KEEP_CALLBACK,
    EDIT_ROOM_SKIP_CALLBACK,
    EDIT_WANTED_CALLBACK,
    chat_with_recipient_keyboard,
    edit_cancel_keyboard,
    edit_course_keyboard,
    edit_dormitory_keyboard,
    edit_profile_keyboard,
    edit_room_keyboard,
)
from states import EditProfileStates

from .start import MAX_DORMITORY_LENGTH, MAX_ROOM_LENGTH, send_profile_summary

logger = logging.getLogger(__name__)
router = Router()


def _has_dormitory(user: User) -> bool:
    return bool(user.dormitory and user.dormitory != NO_DORMITORY_VALUE)


async def _is_matched(user: User) -> bool:
    if user.child_id is not None:
        return True
    return (await User.get_santa_for(user)) is not None


async def _notify_santa_about_update(bot: Bot | None, user: User) -> None:
    if bot is None:
        return

    santa = await User.get_santa_for(user)
    if santa is None:
        return

    wishlist_text = escape(user.want_to_receive) if user.want_to_receive else "не указаны"
    location_text = escape(user.format_location())
    text = (
        "🔔 <b>Твой получатель обновил свои данные!</b>\n\n"
        f"🙂 Получатель: <code>{escape(user.full_name)}</code> ({escape(user.display_username)})\n"
        f"🏠 Общежитие и комната: <code>{location_text}</code>\n"
        f"💠 Пожелания: <code>{wishlist_text}</code>"
    )
    try:
        await bot.send_message(
            chat_id=santa.telegram_id,
            text=text,
            reply_markup=chat_with_recipient_keyboard(),
        )
    except TelegramAPIError as exc:
        logger.warning(
            "Failed to notify santa %s about profile update of %s: %s",
            santa.telegram_id,
            user.telegram_id,
            exc,
        )


async def send_edit_profile_menu(
    message: Message,
    user: User,
    notice: str | None = None,
) -> None:
    wishlist_text = escape(user.want_to_receive) if user.want_to_receive else "не указаны"
    location_text = escape(user.format_location())
    is_matched = await _is_matched(user)

    parts: list[str] = []
    if notice:
        parts.append(notice)
    parts.append(
        "✏️ <b>Редактирование своих данных</b>\n\n"
        f"🎓 Курс (пул): <code>{escape(user.course_group_label)}</code>\n"
        f"🏠 Общежитие и комната: <code>{location_text}</code>\n"
        f"💠 Пожелания: <code>{wishlist_text}</code>\n\n"
        "Выбери, что хочешь изменить:"
    )

    await message.answer(
        text="\n\n".join(parts),
        reply_markup=edit_profile_keyboard(
            can_edit_room=_has_dormitory(user),
            can_edit_course=not is_matched,
        ),
    )


@router.message(Command("edit"))
async def edit_profile_command(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await message.answer("Сначала заверши регистрацию через /start.")
        return

    await state.clear()
    await send_edit_profile_menu(message, user)


@router.message(Command("cancel"), StateFilter(EditProfileStates))
async def cancel_profile_edit_command(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return

    data = await state.get_data()
    dormitory_updated = bool(data.get("dormitory_updated"))
    await state.clear()

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await message.answer("✅ Редактирование отменено.")
        return

    if dormitory_updated:
        await _notify_santa_about_update(message.bot, user)
        await send_edit_profile_menu(
            message,
            user,
            notice="✅ Общежитие обновлено, изменение комнаты отменено.",
        )
        return

    await message.answer("✅ Редактирование отменено. Вернуться можно через /edit или /start.")


@router.callback_query(F.data == EDIT_MENU_CALLBACK)
async def open_edit_profile_menu(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    await state.clear()
    await call.answer()
    if call.message:
        await send_edit_profile_menu(call.message, user)


@router.callback_query(F.data == EDIT_BACK_CALLBACK)
async def back_to_profile(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    await state.clear()
    await call.answer()
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        await send_profile_summary(call.message, user)


@router.callback_query(F.data == EDIT_CANCEL_CALLBACK)
async def cancel_profile_edit(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    dormitory_updated = bool(data.get("dormitory_updated"))
    await state.clear()

    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    if dormitory_updated:
        await _notify_santa_about_update(call.bot, user)

    await call.answer("Отменено")
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        notice = "✅ Общежитие обновлено, изменение комнаты отменено." if dormitory_updated else None
        await send_edit_profile_menu(call.message, user, notice=notice)


@router.callback_query(F.data == EDIT_COURSE_CALLBACK)
async def start_edit_course(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    if await _is_matched(user):
        await call.answer("После жеребьёвки изменить курс уже нельзя.", show_alert=True)
        return

    await state.set_state(EditProfileStates.choose_course)
    await call.answer()
    if call.message:
        await call.message.answer(
            "🎓 <b>Изменение курса</b>\n\n"
            f"Сейчас указано: <code>{escape(user.course_group_label)}</code>\n\n"
            "1 курс (пекусы) и остальные курсы участвуют в разных пулах жеребьёвки. "
            "Выбери нужный вариант:",
            reply_markup=edit_course_keyboard(),
        )


@router.callback_query(
    EditProfileStates.choose_course,
    F.data.in_({EDIT_COURSE_FRESHMAN_CALLBACK, EDIT_COURSE_OTHER_CALLBACK}),
)
async def save_edited_course(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    if await _is_matched(user):
        await state.clear()
        await call.answer("После жеребьёвки изменить курс уже нельзя.", show_alert=True)
        return

    user.course_group = (
        COURSE_GROUP_FRESHMAN
        if call.data == EDIT_COURSE_FRESHMAN_CALLBACK
        else COURSE_GROUP_OTHER
    )
    await user.save(update_fields=["course_group"])
    await state.clear()
    await call.answer("Сохранено")
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        await send_edit_profile_menu(call.message, user, notice="✅ Курс обновлён!")


@router.message(EditProfileStates.choose_course, ~F.text.startswith("/"))
async def edit_course_text_fallback(message: Message) -> None:
    await message.answer(
        "Пожалуйста, выбери свой курс с помощью кнопок ниже:",
        reply_markup=edit_course_keyboard(),
    )


@router.callback_query(F.data == EDIT_WANTED_CALLBACK)
async def start_edit_wanted(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    await state.set_state(EditProfileStates.enter_wanted)
    await call.answer()
    if call.message:
        current = escape(user.want_to_receive) if user.want_to_receive else "не указаны"
        await call.message.answer(
            "🎁 <b>Изменение пожеланий к подарку</b>\n\n"
            f"Сейчас указано: <code>{current}</code>\n\n"
            "Отправь новые пожелания сообщением ниже "
            f"(бюджет — <b>{escape(config.budget_text)}</b>):",
            reply_markup=edit_cancel_keyboard(),
        )


@router.message(EditProfileStates.enter_wanted, ~F.text.startswith("/"))
async def save_edited_wanted(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if not message.text or not message.text.strip():
        await message.answer(
            "❌ Пожалуйста, отправь пожелания к подарку текстом.",
            reply_markup=edit_cancel_keyboard(),
        )
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await message.answer("Сначала заверши регистрацию через /start.")
        return

    user.want_to_receive = message.text.strip()
    await user.save(update_fields=["want_to_receive"])
    await state.clear()
    await _notify_santa_about_update(message.bot, user)
    await send_edit_profile_menu(message, user, notice="✅ Пожелания обновлены!")


@router.callback_query(F.data == EDIT_DORMITORY_CALLBACK)
async def start_edit_dormitory(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    await state.set_state(EditProfileStates.enter_dormitory)
    await state.update_data(dormitory_updated=False)
    await call.answer()
    if call.message:
        await call.message.answer(
            "🏠 <b>Изменение общежития</b>\n\n"
            f"Сейчас указано: <code>{escape(user.format_location())}</code>\n\n"
            "Напиши название/номер общежития текстом (например: <code>4-ка</code>, <code>Общежитие №14</code>) "
            "или выбери один из вариантов ниже:",
            reply_markup=edit_dormitory_keyboard(),
        )


@router.message(EditProfileStates.enter_dormitory, ~F.text.startswith("/"))
async def save_edited_dormitory_text(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if not message.text or not message.text.strip():
        await message.answer(
            "❌ Пожалуйста, напиши название/номер общежития текстом или выбери вариант ниже.",
            reply_markup=edit_dormitory_keyboard(),
        )
        return

    dormitory = message.text.strip()
    if len(dormitory) > MAX_DORMITORY_LENGTH:
        await message.answer(
            f"❌ Слишком длинное название (максимум {MAX_DORMITORY_LENGTH} символов). Попробуй короче.",
            reply_markup=edit_dormitory_keyboard(),
        )
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await message.answer("Сначала заверши регистрацию через /start.")
        return

    user.dormitory = dormitory
    await user.save(update_fields=["dormitory"])
    await state.update_data(dormitory_updated=True)
    await state.set_state(EditProfileStates.enter_room)
    await message.answer(
        f"✅ Общежитие обновлено: <code>{escape(dormitory)}</code>.\n\n"
        "🚪 Теперь укажи номер комнаты текстом или выбери вариант ниже:",
        reply_markup=edit_room_keyboard(current_room=user.room_number),
    )


@router.callback_query(
    EditProfileStates.enter_dormitory,
    F.data.in_({EDIT_DORM_NONE_CALLBACK, EDIT_DORM_SKIP_CALLBACK}),
)
async def save_edited_dormitory_choice(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    user.dormitory = NO_DORMITORY_VALUE if call.data == EDIT_DORM_NONE_CALLBACK else None
    user.room_number = None
    await user.save(update_fields=["dormitory", "room_number"])
    await state.clear()
    await _notify_santa_about_update(call.bot, user)
    await call.answer("Сохранено")
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        await send_edit_profile_menu(call.message, user, notice="✅ Данные об общежитии обновлены!")


@router.callback_query(F.data == EDIT_ROOM_CALLBACK)
async def start_edit_room(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    if not _has_dormitory(user):
        await call.answer("Сначала укажи общежитие.", show_alert=True)
        return

    await state.set_state(EditProfileStates.enter_room)
    await state.update_data(dormitory_updated=False)
    await call.answer()
    if call.message:
        current_room = escape(user.room_number) if user.room_number else "не указана"
        await call.message.answer(
            "🚪 <b>Изменение номера комнаты</b>\n\n"
            f"Общежитие: <code>{escape(user.dormitory or '')}</code>\n"
            f"Текущая комната: <code>{current_room}</code>\n\n"
            "Напиши новый номер комнаты текстом или выбери вариант ниже:",
            reply_markup=edit_room_keyboard(),
        )


@router.message(EditProfileStates.enter_room, ~F.text.startswith("/"))
async def save_edited_room_text(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if not message.text or not message.text.strip():
        await message.answer(
            "❌ Пожалуйста, укажи номер комнаты текстом или выбери вариант ниже.",
            reply_markup=edit_room_keyboard(),
        )
        return

    room = message.text.strip()
    if len(room) > MAX_ROOM_LENGTH:
        await message.answer(
            f"❌ Слишком длинный номер комнаты (максимум {MAX_ROOM_LENGTH} символов). Попробуй короче.",
            reply_markup=edit_room_keyboard(),
        )
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await message.answer("Сначала заверши регистрацию через /start.")
        return

    data = await state.get_data()
    dormitory_updated = bool(data.get("dormitory_updated"))

    user.room_number = room
    await user.save(update_fields=["room_number"])
    await state.clear()
    await _notify_santa_about_update(message.bot, user)

    notice = "✅ Общежитие и комната обновлены!" if dormitory_updated else "✅ Комната обновлена!"
    await send_edit_profile_menu(message, user, notice=notice)


@router.callback_query(EditProfileStates.enter_room, F.data == EDIT_ROOM_SKIP_CALLBACK)
async def save_edited_room_skip(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    data = await state.get_data()
    dormitory_updated = bool(data.get("dormitory_updated"))

    user.room_number = None
    await user.save(update_fields=["room_number"])
    await state.clear()
    await _notify_santa_about_update(call.bot, user)
    await call.answer("Сохранено")
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        notice = (
            "✅ Общежитие обновлено, комната скрыта."
            if dormitory_updated
            else "✅ Номер комнаты убран."
        )
        await send_edit_profile_menu(call.message, user, notice=notice)


@router.callback_query(EditProfileStates.enter_room, F.data == EDIT_ROOM_KEEP_CALLBACK)
async def keep_current_room(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None or not user.is_registered:
        await state.clear()
        await call.answer("Сначала заверши регистрацию через /start.", show_alert=True)
        return

    data = await state.get_data()
    dormitory_updated = bool(data.get("dormitory_updated"))
    await state.clear()

    if dormitory_updated:
        await _notify_santa_about_update(call.bot, user)

    await call.answer("Сохранено")
    if call.message:
        with suppress(TelegramAPIError):
            await call.message.edit_reply_markup(reply_markup=None)
        await send_edit_profile_menu(call.message, user, notice="✅ Общежитие обновлено!")
