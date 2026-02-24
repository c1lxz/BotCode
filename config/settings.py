from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    bot_token: str = Field(alias="BOT_TOKEN")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    db_url: str = Field(default="sqlite+aiosqlite:///./data/bot.db", alias="DB_URL")

    photo_mode: str = Field(default="file", alias="PHOTO_MODE")
    welcome_photo_path: str = Field(default="assets/welcome.png", alias="WELCOME_PHOTO_PATH")
    welcome_photo_id: str = Field(default="", alias="WELCOME_PHOTO_ID")
    analyzing_photo_path: str = Field(default="assets/analyzing.png", alias="ANALYZING_PHOTO_PATH")
    analyzing_photo_id: str = Field(default="", alias="ANALYZING_PHOTO_ID")
    profile_photo_path: str = Field(default="assets/profile.png", alias="PROFILE_PHOTO_PATH")
    profile_photo_id: str = Field(default="", alias="PROFILE_PHOTO_ID")

    code_min_len: int = Field(default=20, alias="CODE_MIN_LEN")
    code_max_len: int = Field(default=4000, alias="CODE_MAX_LEN")
    line_mode_max_lines: int = Field(default=120, alias="LINE_MODE_MAX_LINES")

    rate_limit_max: int = Field(default=3, alias="RATE_LIMIT_MAX")
    rate_limit_window_sec: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SEC")

    ai_timeout_sec: int = Field(default=30, alias="AI_TIMEOUT_SEC")
    ai_max_retries: int = Field(default=2, alias="AI_MAX_RETRIES")
    ai_temperature: float = Field(default=0.2, alias="AI_TEMPERATURE")
    ai_max_tokens: int = Field(default=1200, alias="AI_MAX_TOKENS")

    history_limit: int = Field(default=50, alias="HISTORY_LIMIT")
    history_page_size: int = Field(default=5, alias="HISTORY_PAGE_SIZE")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
