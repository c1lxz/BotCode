from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from utils.texts import TEXTS


def history_page_kb(items: list[tuple[int, str]], page: int, has_prev: bool, has_next: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for req_id, label in items:
        rows.append([InlineKeyboardButton(text=label, callback_data=f"history_open:{req_id}")])

    nav_row: list[InlineKeyboardButton] = []
    if has_prev:
        nav_row.append(InlineKeyboardButton(text=TEXTS["btn_prev"], callback_data=f"history_page:{page-1}"))
    if has_next:
        nav_row.append(InlineKeyboardButton(text=TEXTS["btn_next"], callback_data=f"history_page:{page+1}"))
    if nav_row:
        rows.append(nav_row)

    rows.append([InlineKeyboardButton(text=TEXTS["btn_back_profile"], callback_data="profile_show")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def history_item_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=TEXTS["btn_back_history"], callback_data="history_page:0")],
            [InlineKeyboardButton(text=TEXTS["btn_back_profile"], callback_data="profile_show")],
        ]
    )
