import logging

from aiogram import Router
from aiogram.types import ErrorEvent

router = Router()
logger = logging.getLogger(__name__)


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    logger.error("event=handler_error err=%s", event.exception, exc_info=True)
    return True
