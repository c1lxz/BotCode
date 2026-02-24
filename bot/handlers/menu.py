import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.types import Message

from utils.texts import TEXTS
from bot.states import AnalyzeStates

router = Router()
logger = logging.getLogger(__name__)


@router.message(F.text == TEXTS["btn_analyze"])
async def menu_analyze(message: Message, state: FSMContext) -> None:
    await state.set_state(AnalyzeStates.waiting_for_code)
    await message.answer(TEXTS["ask_code"])
    logger.info("event=menu_analyze user_id=%s", message.from_user.id)


@router.message(
    StateFilter(None),
    F.text & ~F.text.in_([TEXTS["btn_analyze"], TEXTS["btn_profile"]]),
)
async def menu_fallback(message: Message) -> None:
    text = message.text or ""
    if text.startswith("/"):
        return
    await message.answer(TEXTS["menu_hint"])
    logger.info("event=menu_fallback user_id=%s text=%s", message.from_user.id, text)
