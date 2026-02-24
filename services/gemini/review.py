import asyncio
import logging
import re
import time

from services.gemini.client import GeminiClient

logger = logging.getLogger(__name__)


class AIError(Exception):
    pass


class AITimeout(AIError):
    pass


class AIRateLimit(AIError):
    pass


class AIQuota(AIError):
    pass


class AIAccessDenied(AIError):
    pass


class AIEmpty(AIError):
    pass


class CodeReviewService:
    def __init__(self, client: GeminiClient, settings) -> None:
        self.client = client
        self.settings = settings

    async def review(self, *, mode: str, code: str, language: str | None) -> tuple[str, int | None, int]:
        system, prompt = self._build_prompt(mode=mode, code=code, language=language)
        start = time.perf_counter()

        for attempt in range(self.settings.ai_max_retries + 1):
            try:
                resp = await self.client.generate(
                    model=self.settings.gemini_model,
                    prompt=prompt,
                    system_instruction=system,
                    temperature=self.settings.ai_temperature,
                    max_tokens=self.settings.ai_max_tokens,
                )
                latency_ms = int((time.perf_counter() - start) * 1000)
                content = (getattr(resp, "text", "") or "").strip()
                if not content:
                    raise AIEmpty()
                if mode == "full":
                    content = self._normalize_full_response(content)
                    content = self._enforce_full_structure(content)
                tokens = None
                usage = getattr(resp, "usage_metadata", None)
                if usage is not None:
                    tokens = getattr(usage, "total_token_count", None) or None
                return content, tokens, latency_ms
            except asyncio.TimeoutError as exc:
                logger.warning("event=ai_timeout attempt=%s", attempt)
                if attempt >= self.settings.ai_max_retries:
                    raise AITimeout() from exc
                await asyncio.sleep(0.5 * (2**attempt))
            except Exception as exc:
                if self._is_access_denied_error(exc):
                    logger.warning("event=ai_access_denied err=%s", exc)
                    raise AIAccessDenied() from exc
                if self._is_quota_error(exc):
                    logger.warning("event=ai_quota err=%s", exc)
                    raise AIQuota() from exc
                if self._is_rate_limit_error(exc):
                    logger.warning("event=ai_rate_limit attempt=%s err=%s", attempt, exc)
                    if attempt >= self.settings.ai_max_retries:
                        raise AIRateLimit() from exc
                    await asyncio.sleep(1.0 * (2**attempt))
                    continue
                logger.warning("event=ai_error attempt=%s err=%s", attempt, exc)
                if attempt >= self.settings.ai_max_retries:
                    raise AIError() from exc
                await asyncio.sleep(0.5 * (2**attempt))

        raise AIError()

    def _is_rate_limit_error(self, exc: Exception) -> bool:
        msg = str(exc).lower()
        status = getattr(exc, "status_code", None)
        response = getattr(exc, "response", None)
        if status is None and response is not None:
            status = getattr(response, "status_code", None)
        return status == 429 or "rate limit" in msg or "429" in msg or "resource_exhausted" in msg

    def _is_quota_error(self, exc: Exception) -> bool:
        msg = str(exc).lower()
        return "insufficient_quota" in msg or "quota" in msg or "resource_exhausted" in msg

    def _is_access_denied_error(self, exc: Exception) -> bool:
        msg = str(exc).lower()
        status = getattr(exc, "status_code", None)
        response = getattr(exc, "response", None)
        if status is None and response is not None:
            status = getattr(response, "status_code", None)
        return status == 403 or "permission denied" in msg or "access denied" in msg or "forbidden" in msg

    def _build_prompt(self, *, mode: str, code: str, language: str | None) -> tuple[str, str]:
        lang = language or "неизвестно"
        system = (
            "Ты — Senior Backend Developer и ревьюер. Пиши по-русски, ясно и кратко. "
            "Не выдумывай факты. Используй списки, где уместно. "
            "Не используй code fences."
        )

        if mode == "simple":
            prompt = (
                "Объясни простыми словами, что делает код и для чего он нужен. "
                "Без разбора по строкам. 5–8 предложений. "
                f"Язык кода: {lang}.\n\nКод:\n{code}"
            )
        elif mode == "line":
            numbered = "\n".join(f"{idx + 1}: {line}" for idx, line in enumerate(code.splitlines()))
            prompt = (
                "Объясни, что делает каждая строка кода. "
                "Формат: `N: объяснение`. Кратко. "
                f"Язык кода: {lang}.\n\nКод с номерами:\n{numbered}"
            )
        else:
            prompt = (
                "Сделай полный анализ. Структура строго с заголовками:\n"
                "Что делает код (Кратко)\nСлабые места (Если есть)\nЧто можно улучшить\nОценка\n\n"
                "В разделе «Что делает код (Кратко)» — 2–4 предложения. "
                "В разделах «Слабые места (Если есть)» и «Что можно улучшить» — 2–6 пунктов. "
                "Если слабых мест нет, напиши «Не найдено» и 1–2 причины. "
                "В разделе «Оценка» укажи балл 1–10 и 1–2 предложения. "
                "Не используй Markdown: никаких #, ** или списков-заголовков. "
                f"Язык кода: {lang}.\n\nКод:\n{code}"
            )

        return system, prompt

    def _normalize_full_response(self, text: str) -> str:
        headings = {
            "что делает код (кратко)": "Что делает код (Кратко)",
            "кратко что делает код": "Что делает код (Кратко)",
            "что делает код": "Что делает код (Кратко)",
            "слабые места (если есть)": "Слабые места (Если есть)",
            "слабые места": "Слабые места (Если есть)",
            "что можно улучшить": "Что можно улучшить",
            "оценка": "Оценка",
            "оценка кода": "Оценка",
        }

        normalized: list[str] = []
        for line in text.splitlines():
            raw = line.strip()
            if not raw:
                normalized.append(line)
                continue

            candidate = re.sub(r"^#{1,6}\s*", "", raw)
            if candidate.startswith("**") and candidate.endswith("**") and len(candidate) >= 4:
                candidate = candidate[2:-2].strip()
            key = candidate.lower()
            key = re.sub(r"[:—-]+$", "", key).strip()

            if key in headings:
                normalized.append(headings[key])
            else:
                normalized.append(line)

        return "\n".join(normalized)
    def _enforce_full_structure(self, text: str) -> str:
        required = [
            "??? ?????? ??? (??????)",
            "?????? ????? (???? ????)",
            "??? ????? ????????",
            "??????",
        ]
        aliases = [
            ("??? ?????? ??? (??????)", "??? ?????? ??? (??????)"),
            ("?????? ??? ?????? ???", "??? ?????? ??? (??????)"),
            ("??? ?????? ???", "??? ?????? ??? (??????)"),
            ("?????? ????? (???? ????)", "?????? ????? (???? ????)"),
            ("?????? ?????", "?????? ????? (???? ????)"),
            ("??? ????? ????????", "??? ????? ????????"),
            ("?????? ????", "??????"),
            ("??????", "??????"),
        ]
        aliases.sort(key=lambda item: len(item[0]), reverse=True)

        defaults = {
            "??? ?????? ??? (??????)": "??? ??????. ?????? ?? ??????? ??????? ????????.",
            "?????? ????? (???? ????)": "?? ???????. ?????? ?? ??????? ?????? ?????.",
            "??? ????? ????????": "??? ??????. ?????? ?? ???? ????????????.",
            "??????": "5/10. ?????? ?? ??????? ??????.",
        }

        sections: dict[str, list[str]] = {key: [] for key in required}
        current: str | None = None
        found_heading = False

        def _strip_markup(value: str) -> str:
            value = re.sub(r"^#{1,6}\s*", "", value)
            value = re.sub(r"^[-*?]\s*", "", value)
            value = re.sub(r"^\d+[.)]\s*", "", value)
            if value.startswith("**") and value.endswith("**") and len(value) >= 4:
                value = value[2:-2].strip()
            return value.strip()

        for line in text.splitlines():
            raw = line.strip()
            if not raw:
                if current is not None:
                    sections[current].append(line)
                continue

            candidate = _strip_markup(raw)
            candidate_lower = candidate.lower()
            matched = False
            for alias, canonical in aliases:
                alias_lower = alias.lower()
                if candidate_lower.startswith(alias_lower):
                    rest = candidate[len(alias):].strip()
                    if rest[:1] in {":", "-", "?"}:
                        rest = rest[1:].strip()
                    current = canonical
                    found_heading = True
                    if rest:
                        sections[current].append(rest)
                    matched = True
                    break

            if matched:
                continue

            if current is not None:
                clean_line = re.sub(r"^#{1,6}\s*", "", line)
                sections[current].append(clean_line)

        if not found_heading:
            sections["??? ?????? ??? (??????)"] = [text.strip()] if text.strip() else []

        def _trim(lines: list[str]) -> list[str]:
            start = 0
            end = len(lines)
            while start < end and not lines[start].strip():
                start += 1
            while end > start and not lines[end - 1].strip():
                end -= 1
            return lines[start:end]

        output: list[str] = []
        for heading in required:
            output.append(heading)
            body = _trim(sections.get(heading, []))
            if not body:
                output.append(defaults[heading])
            else:
                output.extend(body)
            output.append("")

        if output and output[-1] == "":
            output.pop()

        return "\n".join(output)

