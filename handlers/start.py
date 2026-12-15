import logging
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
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
    COURSE_FRESHMAN_CALLBACK,
    COURSE_OTHER_CALLBACK,
    DORM_NONE_CALLBACK,
    DORM_SKIP_CALLBACK,
    ROOM_SKIP_CALLBACK,
    course_keyboard,
    dormitory_keyboard,
    login_button,
    profile_menu_keyboard,
    room_keyboard,
    rules_keyboard,
)
from states import RegistrationStates
from utils.yandex_id import (
    YandexIdException,
    exchange_code_to_oauth_token,
    get_user_info,
)

logger = logging.getLogger(__name__)
router = Router()

MAX_DORMITORY_LENGTH = 128
MAX_ROOM_LENGTH = 32


def build_rules_text() -> str:
    return (
        "🎅 <b>Правила игры «Тайный Санта»</b>\n\n"
        f"📅 <b>Сбор заявок:</b> до {escape(config.registration_deadline_text)} включительно.\n"
        f"💰 <b>Бюджет подарка:</b> {escape(config.budget_text)}.\n"
        "🎓 <b>Распределение:</b> 1 курс (пекусы) — в своём пуле, остальные курсы — отдельно.\n"
        f"🎄 <b>Вручение подарков:</b> до {escape(config.gift_deadline_text)} "
        "(до Нового года, чтобы все успели получить подарки до разъезда).\n"
        "💬 <b>Передача подарка:</b> каждый договаривается сам, как и когда передать подарок — "
        "для этого после жеребьёвки в боте откроется анонимный чат (/chat)."
    )


async def send_profile_summary(message: Message, user: User) -> None:
    child = await User.get_or_none(id=user.child_id) if user.child_id else None
    santa = await User.get_santa_for(user)

    if child:
        recipient_text = f"{escape(child.display_username)} (<code>{escape(child.full_name)}</code>)"
        wishlist_text = escape(child.want_to_receive) if child.want_to_receive else "не указаны"
        location_text = escape(child.format_location())
        text = (
            "<b>🎅 Добро пожаловать!</b>\n\n"
            f"🎓 Твоя группа: <code>{escape(user.course_group_label)}</code>\n"
            f"✉️ Твой получатель: {recipient_text}\n"
            f"🏠 Общежитие и комната: <code>{location_text}</code>\n"
            f"💠 Пожелания получателя: <code>{wishlist_text}</code>\n\n"
            f"💰 Бюджет: <b>{escape(config.budget_text)}</b>\n"
            f"🎄 Подарок нужно вручить до <b>{escape(config.gift_deadline_text)}</b>.\n"
            "💬 Договориться о передаче можно анонимно через кнопки ниже или /chat."
        )
    else:
        text = (
            "<b>🎅 Добро пожаловать!</b>\n\n"
            "✉️ Твой получатель: <code>не определён, дождитесь жеребьёвки.</code>\n\n"
            f"🎓 Твоя группа: <code>{escape(user.course_group_label)}</code>\n"
            f"🏠 Твои данные: <code>{escape(user.format_location())}</code>\n"
            f"💠 Твои пожелания: <code>{escape(user.want_to_receive)}</code>\n\n"
            f"📅 Сбор заявок до <b>{escape(config.registration_deadline_text)}</b>, "
            f"бюджет <b>{escape(config.budget_text)}</b>, "
            f"дарим до <b>{escape(config.gift_deadline_text)}</b>."
        )

    reply_markup = profile_menu_keyboard(
        has_recipient=child is not None,
        has_santa=santa is not None,
    )
    await message.answer(text=text, reply_markup=reply_markup)


async def prompt_course(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.choose_course)
    await message.answer(
        text=(
            "🎓 <b>Выбери свой курс.</b>\n\n"
            "1 курс (пекусы) и остальные курсы участвуют в разных пулах жеребьёвки:"
        ),
        reply_markup=course_keyboard(),
    )


async def prompt_wanted(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.enter_wanted)
    await message.answer(
        text=(
            "🎁 <b>Укажи пожелания к подарку</b> — просто отправь их сообщением ниже.\n\n"
            f"Ориентируйся на бюджет <b>{escape(config.budget_text)}</b> "
            "(можно также написать, чего точно дарить не стоит)."
        )
    )


async def prompt_dormitory(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.enter_dormitory)
    await message.answer(
        text=(
            "🏠 <b>Укажи своё общежитие.</b>\n\n"
            "Напиши его текстом (например: <code>4-ка</code>, <code>Общежитие №14</code>) "
            "или выбери один из вариантов ниже:"
        ),
        reply_markup=dormitory_keyboard(),
    )


async def prompt_room(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.enter_room)
    await message.answer(
        text=(
            "🚪 <b>Последний шаг — номер комнаты.</b>\n\n"
            "Напиши номер своей комнаты текстом или нажми кнопку ниже, "
            "если не хочешь указывать эту информацию:"
        ),
        reply_markup=room_keyboard(),
    )


async def finish_registration(message: Message, user: User, state: FSMContext) -> None:
    user.is_registered = True
    await user.save()
    await state.clear()
    await message.answer(
        "✅ <b>Регистрация завершена!</b> Теперь ты участвуешь в Тайном Санте.\n\n"
        f"После закрытия заявок ({escape(config.registration_deadline_text)}) пройдёт жеребьёвка "
        "и откроется анонимный чат для передачи подарка."
    )
    await send_profile_summary(message, user)


async def continue_registration(message: Message, user: User, state: FSMContext) -> None:
    if not user.course_group:
        await prompt_course(message, state)
        return

    if not user.want_to_receive:
        await prompt_wanted(message, state)
        return

    await prompt_dormitory(message, state)


@router.callback_query(F.data == "results")
async def show_result(call: CallbackQuery):
    return await call.answer("Зачилься. Пока что кнопка не работает.")


@router.message(CommandStart())
async def start_command(message: Message, command: CommandObject, state: FSMContext) -> None:
    tg_user = message.from_user
    if tg_user is None:
        return

    user = await User.get_by_telegram_id(tg_user.id)

    if user is None and not config.is_registration_open():
        await state.clear()
        await message.answer(
            f"⏰ <b>Сбор заявок завершён ({escape(config.registration_deadline_text)}).</b>\n\n"
            "Новые участники уже не принимаются. До встречи в следующем году!"
        )
        return

    if user is None and command.args:
        code = command.args.strip()
        try:
            access_token = await exchange_code_to_oauth_token(code)
            user_info = await get_user_info(access_token)
        except YandexIdException as exc:
            logger.warning("Yandex ID auth failed for telegram_id=%s: %s", tg_user.id, exc)
            await message.answer(
                text=(
                    f"❌ Произошла ошибка при авторизации: <code>{escape(str(exc))}</code>.\n\n"
                    "Попробуем ещё раз?"
                ),
                reply_markup=login_button(),
            )
            return

        existing_by_email = await User.get_or_none(email=user_info.email)
        if existing_by_email and existing_by_email.telegram_id != tg_user.id:
            await message.answer(
                "❌ Эта почта <code>phystech.edu</code> уже привязана к другому Telegram-аккаунту."
            )
            return

        user = await User.create(
            telegram_id=tg_user.id,
            username=tg_user.username,
            email=user_info.email,
            name=user_info.first_name,
            surname=user_info.last_name,
            is_registered=False,
        )

    if user is None:
        await message.answer(
            text=(
                "👋 <b>Привет!</b>\n\n"
                "Чтобы принять участие в Тайном Санте, пройди авторизацию через аккаунт Яндекса "
                "с почтой на домене <code>phystech.edu</code> по кнопке ниже. "
                "После этого ты вернёшься сюда, и мы продолжим регистрацию.\n\nНемного о правилах:\n"
                f"📅 Сбор заявок: до <b>{escape(config.registration_deadline_text)}</b>\n"
                f"💰 Стоимость подарка должна быть в диапозоне <b>{escape(config.budget_text)}</b>\n"
                "🎓 Разделение: 1 курс отдельно, остальные курсы отдельно\n"
                f"🎄 Вручить подарок нужно до <b>{escape(config.gift_deadline_text)}</b>\n"
                "💬 О передаче подарка можно будет договориться через этого бота."
            ),
            reply_markup=login_button(),
        )
        return

    if user.username != tg_user.username:
        user.username = tg_user.username
        await user.save(update_fields=["username"])

    if not user.is_registered:
        if not config.is_registration_open():
            await state.clear()
            await message.answer(
                f"⏰ <b>Сбор заявок завершён ({escape(config.registration_deadline_text)}).</b>\n\n"
                "Увы, завершить регистрацию уже не получится."
            )
            return
        await continue_registration(message, user, state)
        return

    await state.clear()
    await send_profile_summary(message, user)


@router.message(Command("rules"))
async def rules_command(message: Message) -> None:
    await message.answer(
        build_rules_text(),
        reply_markup=rules_keyboard(),
    )


@router.callback_query(
    RegistrationStates.choose_course,
    F.data.in_({COURSE_FRESHMAN_CALLBACK, COURSE_OTHER_CALLBACK}),
)
async def apply_course_choice(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None:
        await state.clear()
        await call.answer("Пользователь не найден. Нажми /start.", show_alert=True)
        return

    if not config.is_registration_open():
        await state.clear()
        await call.answer("Сбор заявок уже завершён.", show_alert=True)
        return

    user.course_group = (
        COURSE_GROUP_FRESHMAN
        if call.data == COURSE_FRESHMAN_CALLBACK
        else COURSE_GROUP_OTHER
    )
    await user.save(update_fields=["course_group"])
    await call.answer()
    if call.message:
        await call.message.edit_reply_markup(reply_markup=None)
        await continue_registration(call.message, user, state)


@router.message(RegistrationStates.choose_course)
async def apply_course_text_fallback(message: Message) -> None:
    await message.answer(
        "Пожалуйста, выбери свой курс с помощью кнопок ниже:",
        reply_markup=course_keyboard(),
    )


@router.message(RegistrationStates.enter_wanted)
async def apply_wanted(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer("❌ Пожалуйста, отправь пожелания к подарку текстом.")
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None:
        await state.clear()
        await message.answer("Сначала пройди авторизацию через /start.")
        return

    if not config.is_registration_open():
        await state.clear()
        await message.answer(
            f"⏰ Сбор заявок уже завершён ({escape(config.registration_deadline_text)})."
        )
        return

    user.want_to_receive = message.text.strip()
    await user.save(update_fields=["want_to_receive"])
    await prompt_dormitory(message, state)


@router.message(RegistrationStates.enter_dormitory)
async def apply_dormitory_text(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer(
            "❌ Пожалуйста, напиши название/номер общежития текстом или выбери вариант на кнопках ниже.",
            reply_markup=dormitory_keyboard(),
        )
        return

    dormitory = message.text.strip()
    if len(dormitory) > MAX_DORMITORY_LENGTH:
        await message.answer(
            f"❌ Слишком длинное название (максимум {MAX_DORMITORY_LENGTH} символов). Попробуй короче."
        )
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None:
        await state.clear()
        await message.answer("Сначала пройди авторизацию через /start.")
        return

    user.dormitory = dormitory
    await user.save(update_fields=["dormitory"])
    await prompt_room(message, state)


@router.callback_query(
    RegistrationStates.enter_dormitory,
    F.data.in_({DORM_NONE_CALLBACK, DORM_SKIP_CALLBACK}),
)
async def apply_dormitory_choice(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None:
        await state.clear()
        await call.answer("Пользователь не найден. Нажми /start.", show_alert=True)
        return

    if call.data == DORM_NONE_CALLBACK:
        user.dormitory = NO_DORMITORY_VALUE
    else:
        user.dormitory = None

    user.room_number = None
    await call.answer()
    if call.message:
        await call.message.edit_reply_markup(reply_markup=None)
        await finish_registration(call.message, user, state)


@router.message(RegistrationStates.enter_room)
async def apply_room_text(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer(
            "❌ Пожалуйста, укажи номер комнаты текстом или нажми «Не хочу указывать».",
            reply_markup=room_keyboard(),
        )
        return

    room = message.text.strip()
    if len(room) > MAX_ROOM_LENGTH:
        await message.answer(
            f"❌ Слишком длинный номер комнаты (максимум {MAX_ROOM_LENGTH} символов). Попробуй короче."
        )
        return

    user = await User.get_by_telegram_id(message.from_user.id)
    if user is None:
        await state.clear()
        await message.answer("Сначала пройди авторизацию через /start.")
        return

    user.room_number = room
    await finish_registration(message, user, state)


@router.callback_query(RegistrationStates.enter_room, F.data == ROOM_SKIP_CALLBACK)
async def apply_room_skip(call: CallbackQuery, state: FSMContext) -> None:
    user = await User.get_by_telegram_id(call.from_user.id)
    if user is None:
        await state.clear()
        await call.answer("Пользователь не найден. Нажми /start.", show_alert=True)
        return

    user.room_number = None
    await call.answer()
    if call.message:
        await call.message.edit_reply_markup(reply_markup=None)
        await finish_registration(call.message, user, state)
