from aiogram.fsm.state import State, StatesGroup


class AllStates(StatesGroup):
    enter_wanted = State()
    enter_number = State()
