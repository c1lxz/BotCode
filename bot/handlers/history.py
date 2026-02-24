import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.keyboards.history import history_item_kb, history_page_kb
from config.settings import get_settings
from storage.db import session_factory
from storage.repository import get_history_count, get_history_page, get_request_by_id, upsert_user
from utils.formatters import format_history_list, format_request_detail, mode_label
from utils.telegram import send_long_text
from utils.texts import TEXTS

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(F.data.startswith("history_page:"))
async def history_page(callback: CallbackQuery) -> None:
    settings = get_settings()
    page_str = callback.data.split(":", 1)[1]
    page = max(int(page_str), 0)

    async with session_factory() as session:
        db_user = await upsert_user(session, callback.from_user.id, callback.from_user.username)
        total = await get_history_count(session, db_user.id)
        if total == 0:
            await callback.message.answer(TEXTS["history_empty"])
            await callback.answer()
            return

        limit = settings.history_page_size
        max_page = max((total - 1) // limit, 0)
        page = min(page, max_page)
        offset = page * limit
        items = await get_history_page(session, db_user.id, limit, offset)

    has_prev = page > 0
    has_next = (offset + limit) < total

    list_items = [(r.id, r.created_at, r.mode) for r in items]
    text = format_history_list(list_items, page, total, limit)
    kb_items = [(r.id, f"id#{r.id} • {mode_label(r.mode)}") for r in items]
    keyboard = history_page_kb(kb_items, page, has_prev, has_next)

    await callback.message.answer(text, reply_markup=keyboard)
    await callback.answer()
    logger.info("event=history_page user_id=%s page=%s", callback.from_user.id, page)


@router.callback_query(F.data.startswith("history_open:"))
async def history_open(callback: CallbackQuery) -> None:
    req_id = int(callback.data.split(":", 1)[1])

    async with session_factory() as session:
        db_user = await upsert_user(session, callback.from_user.id, callback.from_user.username)
        req = await get_request_by_id(session, db_user.id, req_id)

    if not req:
        await callback.message.answer(TEXTS["history_not_found"])
        await callback.answer()
        return

    text = format_request_detail(req.created_at, req.mode, req.code, req.response)
    await send_long_text(callback.message, text, parse_mode=None)
    await callback.message.answer(TEXTS["history_actions"], reply_markup=history_item_kb())
    await callback.answer()
    logger.info("event=history_open user_id=%s req_id=%s", callback.from_user.id, req_id)
