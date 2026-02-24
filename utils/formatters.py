from datetime import datetime

from utils.texts import TEXTS


def mode_label(mode: str) -> str:
    return {
        "simple": "Простыми словами",
        "line": "Каждую строку кода",
        "full": "Полный анализ",
    }.get(mode, mode)


def format_profile(stats: dict) -> str:
    return TEXTS["profile_template"].format(
        total=stats["total"],
        last_24h=stats["last_24h"],
        last_7d=stats["last_7d"],
        avg_len=stats["avg_len"],
        top_mode=mode_label(stats["top_mode"]),
        top_lang=stats["top_lang"],
        max_code=stats["max_code"],
        avg_latency=stats["avg_latency"],
    )


def format_history_list(items: list[tuple[int, datetime, str]], page: int, total: int, page_size: int) -> str:
    if not items:
        return TEXTS["history_empty"]

    lines = [TEXTS["history_list_header"].format(page=page + 1)]
    for idx, (req_id, created_at, mode) in enumerate(items, start=1 + page * page_size):
        dt = created_at.strftime("%Y-%m-%d %H:%M")
        lines.append(
            TEXTS["history_item"].format(
                idx=idx,
                dt=dt,
                mode=mode_label(mode),
                id=req_id,
            )
        )
    return "\n".join(lines)


def format_request_detail(created_at: datetime, mode: str, code: str, response: str) -> str:
    dt = created_at.strftime("%Y-%m-%d %H:%M")
    code_short = code if len(code) <= 800 else f"{code[:800]}\n...\n(сокращено)"
    return TEXTS["request_detail_template"].format(
        dt=dt,
        mode=mode_label(mode),
        code=code_short,
        response=response,
    )
