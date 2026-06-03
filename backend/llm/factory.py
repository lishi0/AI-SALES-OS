from __future__ import annotations

from llm.anthropic_provider import AnthropicProvider
from llm.gemini_provider import GeminiProvider
from llm.openai_provider import OpenAIProvider
from llm.provider import BaseLLMProvider, LLMMessage, LLMProviderError
from core.config import settings


class _CompositeLLMProvider(BaseLLMProvider):
    """组合式 Provider，允许聊天与向量分别使用不同厂商。"""

    provider_name = "composite"

    def __init__(self, *, chat_provider: BaseLLMProvider, embedding_provider: BaseLLMProvider) -> None:
        super().__init__(
            api_key="composite",
            chat_model=chat_provider.chat_model,
            embedding_model=embedding_provider.embedding_model,
            timeout_seconds=chat_provider.timeout_seconds,
            max_retries=chat_provider.max_retries,
            retry_delay_seconds=chat_provider.retry_delay_seconds,
        )
        self.chat_provider = chat_provider
        self.embedding_provider = embedding_provider

    async def chat(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        return await self.chat_provider.chat(messages, temperature=temperature, max_tokens=max_tokens)

    async def embedding(self, texts: list[str]) -> list[list[float]]:
        return await self.embedding_provider.embedding(texts)


class LLMFactory:
    """根据配置创建 LLM Provider。"""

    @classmethod
    def create(
        cls,
        provider_name: str | None = None,
        embedding_provider_name: str | None = None,
    ) -> BaseLLMProvider:
        chat_provider_name = (provider_name or settings.llm_provider).strip().lower()
        resolved_embedding_provider = cls._resolve_embedding_provider(
            chat_provider_name,
            embedding_provider_name or settings.embedding_provider,
        )
        chat_provider = cls._build_provider(chat_provider_name)
        embedding_provider = cls._build_provider(resolved_embedding_provider)
        return _CompositeLLMProvider(
            chat_provider=chat_provider,
            embedding_provider=embedding_provider,
        )

    @classmethod
    def _resolve_embedding_provider(cls, chat_provider_name: str, configured_name: str) -> str:
        if configured_name:
            return configured_name.strip().lower()
        if chat_provider_name != "anthropic":
            return chat_provider_name
        if settings.openai_api_key:
            return "openai"
        if settings.gemini_api_key:
            return "gemini"
        return "anthropic"

    @classmethod
    def _build_provider(cls, provider_name: str) -> BaseLLMProvider:
        normalized = provider_name.strip().lower()
        if normalized == "openai":
            return OpenAIProvider(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url,
                chat_model=settings.openai_chat_model,
                embedding_model=settings.openai_embedding_model,
                timeout_seconds=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
                retry_delay_seconds=settings.llm_retry_delay_seconds,
            )
        if normalized == "anthropic":
            return AnthropicProvider(
                api_key=settings.anthropic_api_key,
                base_url=settings.anthropic_base_url,
                chat_model=settings.anthropic_chat_model,
                timeout_seconds=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
                retry_delay_seconds=settings.llm_retry_delay_seconds,
            )
        if normalized == "gemini":
            return GeminiProvider(
                api_key=settings.gemini_api_key,
                base_url=settings.gemini_base_url,
                chat_model=settings.gemini_chat_model,
                embedding_model=settings.gemini_embedding_model,
                timeout_seconds=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
                retry_delay_seconds=settings.llm_retry_delay_seconds,
            )
        raise LLMProviderError(f"unsupported llm provider: {provider_name}")
