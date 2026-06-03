from __future__ import annotations

import hashlib
from typing import Any

from core.config import settings
from llm import LLMFactory, LLMProviderError


class EmbeddingService:
    """统一嵌入服务，屏蔽底层多厂商差异。"""

    def __init__(self, provider_name: str | None = None) -> None:
        self._provider_name = (provider_name or settings.embedding_provider or settings.llm_provider).strip().lower()
        self._provider = LLMFactory.create(embedding_provider_name=provider_name)

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        cleaned = [text.strip() for text in texts if text.strip()]
        if not cleaned:
            raise LLMProviderError("texts cannot be empty")
        if self._should_use_local_fallback():
            return [self._local_embed(text) for text in cleaned]
        try:
            return await self._provider.embedding(cleaned)
        except LLMProviderError:
            if self._should_use_local_fallback():
                return [self._local_embed(text) for text in cleaned]
            raise

    async def embed_query(self, query: str) -> list[float]:
        cleaned = query.strip()
        if not cleaned:
            raise LLMProviderError("query cannot be empty")
        vectors = await self.embed_texts([cleaned])
        return vectors[0]

    def _should_use_local_fallback(self) -> bool:
        if self._provider_name == "openai":
            return not settings.openai_api_key.strip()
        if self._provider_name == "gemini":
            return not settings.gemini_api_key.strip()
        if self._provider_name == "anthropic":
            return True
        return False

    def _local_embed(self, text: str) -> list[float]:
        dimensions = 64
        buckets = [0.0] * dimensions
        normalized = text.strip().lower()
        for index, token in enumerate(normalized.split(), start=1):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for offset in range(0, dimensions, 4):
                chunk = digest[(offset // 4) % len(digest)]
                buckets[offset] += ((chunk % 31) + 1) * index
                buckets[offset + 1] += (len(token) % 17) + 1
                buckets[offset + 2] += sum(ord(char) for char in token[:2]) % 29
                buckets[offset + 3] += digest[(offset // 4 + 1) % len(digest)] % 23

        if not any(buckets):
            buckets[0] = 1.0
        norm = sum(value * value for value in buckets) ** 0.5
        if norm == 0:
            return buckets
        return [value / norm for value in buckets]
