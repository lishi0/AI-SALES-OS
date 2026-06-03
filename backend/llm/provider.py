from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any, Literal, TypedDict
from urllib import error, request


class LLMMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMProviderError(Exception):
    """LLM 调用失败时抛出的统一异常。"""


class UnsupportedCapabilityError(LLMProviderError):
    """当前厂商不支持指定能力时抛出。"""


class BaseLLMProvider(ABC):
    """LLM 统一抽象基类。"""

    provider_name: str = "base"

    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        embedding_model: str | None,
        timeout_seconds: int,
        max_retries: int,
        retry_delay_seconds: float,
    ) -> None:
        self.api_key = api_key.strip()
        self.chat_model = chat_model.strip()
        self.embedding_model = embedding_model.strip() if embedding_model else None
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(1, max_retries)
        self.retry_delay_seconds = max(0.1, retry_delay_seconds)

    @abstractmethod
    async def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        """执行对话生成。"""

    @abstractmethod
    async def embedding(self, texts: list[str]) -> list[list[float]]:
        """执行向量化。"""

    def _ensure_api_key(self) -> None:
        if not self.api_key:
            raise LLMProviderError(f"{self.provider_name} api key is not configured")

    def _ensure_chat_model(self) -> None:
        if not self.chat_model:
            raise LLMProviderError(f"{self.provider_name} chat model is not configured")

    def _ensure_embedding_model(self) -> None:
        if not self.embedding_model:
            raise LLMProviderError(f"{self.provider_name} embedding model is not configured")

    def _normalize_messages(self, messages: list[LLMMessage]) -> list[LLMMessage]:
        normalized: list[LLMMessage] = []
        for message in messages:
            role = message["role"]
            content = message["content"].strip()
            if not content:
                continue
            normalized.append({"role": role, "content": content})
        if not normalized:
            raise LLMProviderError("messages cannot be empty")
        return normalized

    def _split_system_messages(self, messages: list[LLMMessage]) -> tuple[str, list[LLMMessage]]:
        system_parts: list[str] = []
        conversation: list[LLMMessage] = []
        for message in messages:
            if message["role"] == "system":
                system_parts.append(message["content"])
            else:
                conversation.append(message)
        return "\n\n".join(system_parts).strip(), conversation

    async def _with_retry(self, operation_name: str, coro_factory: Any) -> Any:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return await coro_factory()
            except UnsupportedCapabilityError:
                raise
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt >= self.max_retries:
                    break
                await asyncio.sleep(self.retry_delay_seconds * attempt)
        raise LLMProviderError(f"{self.provider_name} {operation_name} failed: {last_error}") from last_error

    async def _post_json(self, url: str, *, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")

        def _send() -> dict[str, Any]:
            req = request.Request(url, data=body, headers=headers, method="POST")
            try:
                with request.urlopen(req, timeout=self.timeout_seconds) as response:
                    raw = response.read().decode("utf-8")
            except error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="ignore")
                raise LLMProviderError(f"http {exc.code}: {detail}") from exc
            except error.URLError as exc:
                raise LLMProviderError(f"network error: {exc.reason}") from exc
            return json.loads(raw)

        return await asyncio.to_thread(_send)
