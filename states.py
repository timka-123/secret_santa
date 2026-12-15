from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    choose_course = State()
    enter_wanted = State()
    enter_dormitory = State()
    enter_room = State()


class ChatStates(StatesGroup):
    messaging_recipient = State()
    messaging_santa = State()


class EditProfileStates(StatesGroup):
    choose_course = State()
    enter_wanted = State()
    enter_dormitory = State()
    enter_room = State()
