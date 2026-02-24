import logging

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.keyboards.menu import main_menu_kb
from config.settings import get_settings
from storage.db import session_factory
from storage.repository import upsert_user
from utils.photo import resolve_photo
from utils.texts import TEXTS

router = Router()
logger = logging.getLogger(__name__)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    settings = get_settings()
    async with session_factory() as session:
        await upsert_user(session, message.from_user.id, message.from_user.username)
    photo = resolve_photo(
        settings.photo_mode,
        settings.welcome_photo_path,
        settings.welcome_photo_id,
    )

    if photo:
        await message.answer_photo(photo=photo, caption=TEXTS["start"])
    else:
        await message.answer(TEXTS["start"])

    await message.answer(TEXTS["menu"], reply_markup=main_menu_kb())
    logger.info("event=start user_id=%s", message.from_user.id)
