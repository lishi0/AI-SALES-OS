from __future__ import annotations

from typing import Any
from urllib.parse import quote

from llm.provider import BaseLLMProvider, LLMMessage, LLMProviderError


class GeminiProvider(BaseLLMProvider):
    """Gemini 厂商适配实现。"""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        embedding_model: str,
        timeout_seconds: int,
        max_retries: int,
        retry_delay_seconds: float,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
    ) -> None:
        super().__init__(
            api_key=api_key,
            chat_model=chat_model,
            embedding_model=embedding_model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            retry_delay_seconds=retry_delay_seconds,
        )
        self.base_url = base_url.rstrip("/")

    async def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        self._ensure_api_key()
        self._ensure_chat_model()
        normalized = self._normalize_messages(messages)
        system_prompt, conversation = self._split_system_messages(normalized)

        payload: dict[str, Any] = {
            "contents": [
                {
                    "role": "user" if message["role"] == "user" else "model",
                    "parts": [{"text": message["content"]}],
                }
                for message in conversation
            ],
            "generationConfig": {
                "temperature": temperature,
            },
        }
        if max_tokens is not None:
            payload["generationConfig"]["maxOutputTokens"] = max_tokens
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        headers = {"content-type": "application/json"}
        model = quote(self.chat_model, safe="")
        url = f"{self.base_url}/models/{model}:generateContent?key={self.api_key}"

        async def _request() -> str:
            response = await self._post_json(url, headers=headers, payload=payload)
            candidates = response.get("candidates", [])
            if not candidates:
                raise LLMProviderError("empty chat response")
            content = candidates[0].get("content", {})
            parts = content.get("parts", [])
            text_parts = [part.get("text", "") for part in parts if isinstance(part, dict)]
            return "".join(text_parts).strip()

        return await self._with_retry("chat", _request)

    async def embedding(self, texts: list[str]) -> list[list[float]]:
        self._ensure_api_key()
        self._ensure_embedding_model()
        inputs = [text.strip() for text in texts if text.strip()]
        if not inputs:
            raise LLMProviderError("texts cannot be empty")

        headers = {"content-type": "application/json"}
        model = quote(self.embedding_model, safe="")
        url = f"{self.base_url}/models/{model}:embedContent?key={self.api_key}"

        async def _request_single(text: str) -> list[float]:
            payload = {"content": {"parts": [{"text": text}]}}
            response = await self._post_json(url, headers=headers, payload=payload)
            embedding = response.get("embedding", {})
            values = embedding.get("values", [])
            if not values:
                raise LLMProviderError("empty embedding response")
            return [float(value) for value in values]

        async def _request() -> list[list[float]]:
            results: list[list[float]] = []
            for text in inputs:
                results.append(await _request_single(text))
            return results

        return await self._with_retry("embedding", _request)
