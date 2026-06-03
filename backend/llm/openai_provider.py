from __future__ import annotations

from typing import Any

from openai import AsyncOpenAI

from llm.provider import BaseLLMProvider, LLMMessage, LLMProviderError


class OpenAIProvider(BaseLLMProvider):
    """OpenAI 厂商适配实现。"""

    provider_name = "openai"

    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        embedding_model: str,
        timeout_seconds: int,
        max_retries: int,
        retry_delay_seconds: float,
        base_url: str = "",
    ) -> None:
        super().__init__(
            api_key=api_key,
            chat_model=chat_model,
            embedding_model=embedding_model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            retry_delay_seconds=retry_delay_seconds,
        )
        self.base_url = base_url.strip()
        self._client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url or None,
            timeout=self.timeout_seconds,
            max_retries=0,
        )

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

        async def _request() -> str:
            response = await self._client.chat.completions.create(
                model=self.chat_model,
                messages=normalized,  # type: ignore[arg-type]
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            if not content:
                raise LLMProviderError("empty chat response")
            if isinstance(content, str):
                return content
            return "".join(
                part.text
                for part in content
                if getattr(part, "type", "") == "text" and getattr(part, "text", "")
            )

        return await self._with_retry("chat", _request)

    async def embedding(self, texts: list[str]) -> list[list[float]]:
        self._ensure_api_key()
        self._ensure_embedding_model()
        inputs = [text.strip() for text in texts if text.strip()]
        if not inputs:
            raise LLMProviderError("texts cannot be empty")

        async def _request() -> list[list[float]]:
            response = await self._client.embeddings.create(
                model=self.embedding_model,
                input=inputs,
            )
            return [list(item.embedding) for item in response.data]

        return await self._with_retry("embedding", _request)
