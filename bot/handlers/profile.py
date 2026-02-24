import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.keyboards.profile import profile_kb
from config.settings import get_settings
from storage.db import session_factory
from storage.repository import get_profile_stats, upsert_user
from utils.formatters import format_profile
from utils.photo import resolve_photo
from utils.texts import TEXTS

router = Router()
logger = logging.getLogger(__name__)


async def _render_profile(target: Message | CallbackQuery) -> None:
    settings = get_settings()
    user = target.from_user

    async with session_factory() as session:
        db_user = await upsert_user(session, user.id, user.username)
        stats = await get_profile_stats(session, db_user.id)

    text = format_profile(stats)
    photo = resolve_photo(
        settings.photo_mode,
        settings.profile_photo_path,
        settings.profile_photo_id,
    )

    if isinstance(target, CallbackQuery):
        message = target.message
    else:
        message = target

    if photo:
        await message.answer_photo(photo=photo, caption=text, reply_markup=profile_kb())
    else:
        await message.answer(text, reply_markup=profile_kb())


@router.message(F.text == TEXTS["btn_profile"])
async def show_profile(message: Message) -> None:
    await _render_profile(message)
    logger.info("event=profile_show user_id=%s", message.from_user.id)


@router.callback_query(F.data == "profile_show")
async def show_profile_cb(callback: CallbackQuery) -> None:
    await _render_profile(callback)
    await callback.answer()
    logger.info("event=profile_show_cb user_id=%s", callback.from_user.id)
