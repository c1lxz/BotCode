from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from utils.texts import TEXTS


def profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=TEXTS["btn_history"], callback_data="history_page:0")],
        ]
    )
