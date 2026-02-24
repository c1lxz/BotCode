# BotCode Telegram Bot

Telegram-бот на `aiogram` для разбора и ревью кода через Gemini API.

Бот принимает код одним сообщением, предлагает режим анализа и возвращает объяснение на русском языке. История запросов и метрики пользователя сохраняются в SQLite.

## Возможности

- Анализ кода в 3 режимах:
- `simple` — простое объяснение, что делает код
- `line` — построчное объяснение
- `full` — полный разбор (что делает код, слабые места, улучшения, оценка)
- Ограничения на длину кода и rate limit на пользователя
- История запросов с пагинацией
- Профиль пользователя со статистикой (кол-во запросов, средняя длина кода, популярный режим и т.д.)
- Сохранение запросов/ответов в SQLite (`SQLAlchemy + aiosqlite`)
- Отправка длинных ответов частями (чтобы не упираться в лимиты Telegram)
- Поддержка картинок для экранов `start / analyzing / profile` через локальные файлы или `file_id`

## Стек

- Python 3.11+
- `aiogram` 3.x
- `SQLAlchemy` 2.x + `aiosqlite`
- `pydantic-settings`
- `google-genai` (Gemini)
- Docker / Docker Compose

## Как работает

1. Пользователь нажимает `Анализ кода`.
2. Отправляет код одним сообщением.
3. Выбирает режим объяснения.
4. Бот вызывает Gemini API.
5. Ответ отправляется пользователю и сохраняется в БД.
6. В профиле доступна статистика и история запросов.

## Структура проекта

```text
.
├─ main.py                 # Точка входа
├─ bot/
│  ├─ handlers/            # Telegram handlers (start, menu, analyze, profile, history, errors)
│  ├─ keyboards/           # Reply/inline клавиатуры
│  └─ states.py            # FSM состояния
├─ config/
│  └─ settings.py          # Настройки из .env (pydantic-settings)
├─ services/gemini/
│  ├─ client.py            # Клиент Gemini API
│  └─ review.py            # Логика промптов, ретраи, нормализация ответа
├─ storage/
│  ├─ db.py                # Async engine/session, init_db()
│  └─ repository.py        # CRUD и статистика
├─ domain/models/          # SQLAlchemy модели User/Request
├─ utils/                  # Тексты, логирование, rate limit, форматтеры, фото, Telegram utils
├─ assets/                 # Изображения для сообщений бота
├─ data/                   # SQLite база (по умолчанию)
├─ Dockerfile
├─ docker-compose.yml
└─ requirements.txt
```

## Переменные окружения

Проект читает настройки из `.env` (см. `config/settings.py`).

Минимально обязательно:

- `BOT_TOKEN` — токен Telegram-бота
- `GEMINI_API_KEY` — ключ Gemini API (если пустой, анализ кода будет отключен)

Основные настройки:

- `GEMINI_MODEL` (по умолчанию `gemini-2.5-flash`)
- `DB_URL` (по умолчанию `sqlite+aiosqlite:///./data/bot.db`)
- `PHOTO_MODE` (`file` или `file_id`)
- `WELCOME_PHOTO_PATH`, `ANALYZING_PHOTO_PATH`, `PROFILE_PHOTO_PATH`
- `WELCOME_PHOTO_ID`, `ANALYZING_PHOTO_ID`, `PROFILE_PHOTO_ID`
- `CODE_MIN_LEN`, `CODE_MAX_LEN`
- `LINE_MODE_MAX_LINES`
- `RATE_LIMIT_MAX`, `RATE_LIMIT_WINDOW_SEC`
- `AI_TIMEOUT_SEC`, `AI_MAX_RETRIES`, `AI_TEMPERATURE`, `AI_MAX_TOKENS`
- `HISTORY_LIMIT`, `HISTORY_PAGE_SIZE`

Пример `.env`:

```env
BOT_TOKEN=your_telegram_bot_token
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
DB_URL=sqlite+aiosqlite:///./data/bot.db

PHOTO_MODE=file
WELCOME_PHOTO_PATH=assets/welcome.png
ANALYZING_PHOTO_PATH=assets/analyzing.png
PROFILE_PHOTO_PATH=assets/profile.png

CODE_MIN_LEN=20
CODE_MAX_LEN=4000
LINE_MODE_MAX_LINES=120

RATE_LIMIT_MAX=3
RATE_LIMIT_WINDOW_SEC=60

AI_TIMEOUT_SEC=30
AI_MAX_RETRIES=2
AI_TEMPERATURE=0.2
AI_MAX_TOKENS=1200

HISTORY_LIMIT=50
HISTORY_PAGE_SIZE=5
```

## Локальный запуск

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

При первом запуске бот автоматически создаст таблицы в БД (`init_db()` в `main.py`).

## Запуск через Docker

```bash
docker compose up --build -d
```

Что монтируется:

- `./data -> /app/data` (SQLite база)
- `./assets -> /app/assets` (изображения)

## Особенности реализации

- Используется `MemoryStorage` для FSM (состояния не переживают перезапуск процесса).
- Rate limit реализован in-memory (`utils/rate_limit.py`), также сбрасывается при перезапуске.
- Для Gemini есть ретраи и отдельная обработка ошибок: timeout / quota / rate limit / access denied.
- Язык кода определяется простой эвристикой (`utils/lang_detect.py`) и передается в промпт.

## Что можно улучшить

- Добавить `.env.example` в репозиторий
- Добавить тесты (repository, formatters, review service)
- Перенести FSM/rate limit в Redis для production
- Добавить CI (lint/test)
- Нормализовать кодировку текстовых ресурсов, если в некоторых окружениях русские строки отображаются некорректно

