from __future__ import annotations

import os
from dataclasses import dataclass, field

from openai import OpenAI


@dataclass(slots=True)
class LLMClient:
    model: str
    api_key: str | None = None
    _client: OpenAI = field(init=False, repr=False)

    def __post_init__(self) -> None:
        key = self.api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        self._client = OpenAI(api_key=key)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_output_tokens: int = 1200,
    ) -> str:
        if not hasattr(self, "_client"):
            raise RuntimeError("LLM client is not initialized.")
        try:
            response = self._client.responses.create(
                model=self.model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            if getattr(response, "output_text", None):
                return response.output_text.strip()
        except Exception:
            pass

        fallback = self._client.chat.completions.create(
            model=self.model,
            temperature=temperature,
            max_tokens=max_output_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return fallback.choices[0].message.content.strip()
