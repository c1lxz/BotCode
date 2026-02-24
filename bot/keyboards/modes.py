from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from utils.texts import TEXTS


def explanation_modes_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=TEXTS["btn_mode_simple"], callback_data="mode_simple")],
            [InlineKeyboardButton(text=TEXTS["btn_mode_line"], callback_data="mode_line")],
            [InlineKeyboardButton(text=TEXTS["btn_mode_full"], callback_data="mode_full")],
        ]
    )
