from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    enter_wanted = State()
    enter_dormitory = State()
    enter_room = State()
