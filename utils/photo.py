import os
from typing import Optional, Union

from aiogram.types import FSInputFile


PhotoType = Optional[Union[FSInputFile, str]]


def resolve_photo(
    mode: str,
    file_path: str,
    file_id: str,
) -> PhotoType:
    if mode == "file":
        if file_path and os.path.exists(file_path):
            return FSInputFile(file_path)
        return None
    if mode == "file_id":
        return file_id or None
    return None
