import asyncio

from google import genai
from google.genai import types

from config.settings import Settings


class GeminiClient:
    def __init__(self, settings: Settings) -> None:
        self._client = genai.Client(api_key=settings.gemini_api_key or None)
        self._timeout = settings.ai_timeout_sec

    async def generate(
        self,
        *,
        model: str,
        prompt: str,
        system_instruction: str,
        temperature: float,
        max_tokens: int,
    ):
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_tokens,
            candidate_count=1,
        )

        def _call():
            return self._client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )

        return await asyncio.wait_for(asyncio.to_thread(_call), timeout=self._timeout)
