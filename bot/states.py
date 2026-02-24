from aiogram.fsm.state import State, StatesGroup


class AnalyzeStates(StatesGroup):
    waiting_for_code = State()
