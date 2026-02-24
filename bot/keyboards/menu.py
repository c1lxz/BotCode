from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from utils.texts import TEXTS


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=TEXTS["btn_analyze"])],
            [KeyboardButton(text=TEXTS["btn_profile"])],
        ],
        resize_keyboard=True,
        selective=True,
    )
