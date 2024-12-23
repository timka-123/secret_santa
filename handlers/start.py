from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from database import User
from states import AllStates


router = Router()


@router.callback_query(F.data == "confirm")
async def confirm_part(call: CallbackQuery, state: FSMContext, user: User):
    user.is_registered = True
    await user.save()
    await state.set_state(AllStates.enter_wanted)
    await call.message.edit_text(
        text="<b>🤔 Регистрация успешна!</b> Однако, тебе нужно указать пожелания к подарку. Пожалуйста, введи их ниже"
    )


@router.callback_query(F.data == "results")
async def show_result(call: CallbackQuery, user: User):
    child = await User.get(child_id=user.child_id)
    await call.message.answer(f"Твой тайный санта - @{child.username} ({child.name} {child.surname})")


@router.message(Command("start"))
async def start_command(message: Message, user: User, state: FSMContext):
    if not user.want_to_receive:
        await message.answer("<b>🤔 Регистрация успешна!</b> Однако, тебе нужно указать пожелания к подарку. Пожалуйста, введи их ниже")
        await state.set_state(AllStates.enter_wanted)
        return
    try:
        child = await User.get(id=user.child_id)
    except:
        child = None
    await message.answer(
        text=f"""<b>🎅 Добро пожаловать!</b>
        
✉️ Если коротко, то твой получатель: {'@' + child.username + f' (<code>{child.name} {child.surname}</code>)' if child else '<code>не определен, дождитесь жеребьевки.</code>'}

💠 Пожелания получателя: <code>{child.want_to_receive}</code>"""
    )


@router.message(Command("rules"))
async def rules(message: Message, user: User, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(
            text="Прочитать правила",
            url="https://telegra.ph/Usloviya-uchastiya-v-igre-Tajnyj-Santa-12-06"
    ))
    await message.answer("🎅 <b>С правилами можно ознакомиться по кнопке ниже.</b>", reply_markup=builder.as_markup())


@router.message(AllStates.enter_wanted)
async def apply_wanted(message: Message, user: User, state: FSMContext):
    await state.set_state(AllStates.enter_number)
    user.want_to_receive = message.text
    await user.save()
    await message.answer("🙂 <b>Последний шаг.</b> Пожалуйста, введи свой номер шкафчика")


@router.message(AllStates.enter_number)
async def apply_number(message: Message, user: User, state: FSMContext):
    await state.clear()
    try:
        int(message.text)
    except Exception as e:
        return await message.answer("❌ <b>Ошибка!</b> Пожалуйста, введите корректный номер шкафчика")
    user.number = int(message.text)
    user.is_registered = True
    await user.save()
    await message.answer("✅ <b>Успешно!</b> Теперь вы можете начать пользоваться ботом")
    await start_command(message, user, state)
