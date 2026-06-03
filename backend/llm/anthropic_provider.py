from __future__ import annotations

from typing import Any

from llm.provider import BaseLLMProvider, LLMMessage, UnsupportedCapabilityError


class AnthropicProvider(BaseLLMProvider):
    """Anthropic 厂商适配实现。"""

    provider_name = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        timeout_seconds: int,
        max_retries: int,
        retry_delay_seconds: float,
        base_url: str = "https://api.anthropic.com",
    ) -> None:
        super().__init__(
            api_key=api_key,
            chat_model=chat_model,
            embedding_model=None,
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
            "model": self.chat_model,
            "messages": [
                {
                    "role": message["role"],
                    "content": message["content"],
                }
                for message in conversation
            ],
            "max_tokens": max_tokens or 1024,
            "temperature": temperature,
        }
        if system_prompt:
            payload["system"] = system_prompt

        headers = {
            "content-type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        async def _request() -> str:
            response = await self._post_json(
                f"{self.base_url}/v1/messages",
                headers=headers,
                payload=payload,
            )
            contents = response.get("content", [])
            text_parts = [item.get("text", "") for item in contents if item.get("type") == "text"]
            return "".join(text_parts).strip()

        return await self._with_retry("chat", _request)

    async def embedding(self, texts: list[str]) -> list[list[float]]:
        raise UnsupportedCapabilityError(
            "anthropic does not provide native embeddings; configure EMBEDDING_PROVIDER=openai or gemini",
        )
