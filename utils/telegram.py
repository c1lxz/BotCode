from aiogram.types import Message


async def send_long_text(
    message: Message,
    text: str,
    chunk_size: int = 3500,
    parse_mode: str | None = None,
) -> None:
    if len(text) <= chunk_size:
        await message.answer(text, parse_mode=parse_mode)
        return

    for i in range(0, len(text), chunk_size):
        await message.answer(text[i : i + chunk_size], parse_mode=parse_mode)
