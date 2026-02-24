import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.modes import explanation_modes_kb
from bot.states import AnalyzeStates
from config.settings import get_settings
from services.gemini.client import GeminiClient
from services.gemini.review import (
    AIEmpty,
    AIError,
    AIAccessDenied,
    AIQuota,
    AIRateLimit,
    AITimeout,
    CodeReviewService,
)
from storage.db import session_factory
from storage.repository import add_request, cleanup_history, upsert_user
from utils.lang_detect import detect_language
from utils.photo import resolve_photo
from utils.rate_limit import RateLimiter
from utils.telegram import send_long_text
from utils.texts import TEXTS

router = Router()
logger = logging.getLogger(__name__)
settings = get_settings()
rate_limiter = RateLimiter(settings.rate_limit_max, settings.rate_limit_window_sec)
ai_client = GeminiClient(settings)
review_service = CodeReviewService(ai_client, settings)


@router.message(AnalyzeStates.waiting_for_code)
async def receive_code(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()

    if not text:
        await message.answer(TEXTS["err_empty"])
        return
    if len(text) < settings.code_min_len:
        await message.answer(TEXTS["err_too_short"])
        return
    if len(text) > settings.code_max_len:
        await message.answer(TEXTS["err_too_long"])
        return

    await state.update_data(code=text)
    await message.answer(TEXTS["choose_mode"], reply_markup=explanation_modes_kb())
    logger.info("event=code_received user_id=%s len=%s", message.from_user.id, len(text))


@router.callback_query(F.data.in_({"mode_simple", "mode_line", "mode_full"}))
async def choose_mode(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    code = data.get("code")

    if not code:
        await callback.message.answer(TEXTS["ask_code"])
        await state.set_state(AnalyzeStates.waiting_for_code)
        await callback.answer()
        return

    if not rate_limiter.allow(callback.from_user.id):
        await callback.message.answer(TEXTS["err_rate_limit"])
        await callback.answer()
        return

    mode = callback.data.replace("mode_", "")
    if mode == "line":
        lines = code.splitlines()
        if len(lines) > settings.line_mode_max_lines:
            await callback.message.answer(TEXTS["err_line_too_long"])
            await callback.answer()
            return

    if not settings.gemini_api_key:
        await callback.message.answer(TEXTS["err_ai_missing"])
        await callback.answer()
        return

    photo = resolve_photo(
        settings.photo_mode,
        settings.analyzing_photo_path,
        settings.analyzing_photo_id,
    )
    if photo:
        await callback.message.answer_photo(photo=photo, caption=TEXTS["analyzing"])
    else:
        await callback.message.answer(TEXTS["analyzing"])
    await callback.answer()

    language = detect_language(code)
    logger.info(
        "event=ai_call user_id=%s mode=%s lang=%s len=%s",
        callback.from_user.id,
        mode,
        language,
        len(code),
    )
    try:
        response, tokens, latency_ms = await review_service.review(
            mode=mode, code=code, language=language
        )
    except AITimeout:
        await callback.message.answer(TEXTS["err_ai_timeout"])
        await callback.answer()
        return
    except AIRateLimit:
        await callback.message.answer(TEXTS["err_ai_rate"])
        await callback.answer()
        return
    except AIAccessDenied:
        await callback.message.answer(TEXTS["err_ai_access_denied"])
        await callback.answer()
        return
    except AIQuota:
        await callback.message.answer(TEXTS["err_ai_quota"])
        await callback.answer()
        return
    except AIEmpty:
        await callback.message.answer(TEXTS["err_ai_empty"])
        await callback.answer()
        return
    except AIError:
        await callback.message.answer(TEXTS["err_ai_generic"])
        await callback.answer()
        return

    async with session_factory() as session:
        db_user = await upsert_user(session, callback.from_user.id, callback.from_user.username)
        req = await add_request(
            session,
            db_user.id,
            mode,
            code,
            response,
            language,
            tokens,
            latency_ms,
        )
        await cleanup_history(session, db_user.id, settings.history_limit)
        logger.info("event=db_write user_id=%s req_id=%s", callback.from_user.id, req.id)

    await send_long_text(callback.message, f"{TEXTS['done']}\n\n{response}", parse_mode=None)

    await state.clear()
    logger.info(
        "event=analyze_done user_id=%s mode=%s tokens=%s latency_ms=%s",
        callback.from_user.id,
        mode,
        tokens,
        latency_ms,
    )
