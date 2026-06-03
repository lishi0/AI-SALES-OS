from __future__ import annotations

from rag.vector_store import RetrievalResult


class SimpleReranker:
    """简单重排器，综合语义分、关键词分和短语匹配分。"""

    async def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        *,
        top_k: int,
    ) -> list[RetrievalResult]:
        normalized_query = query.strip().lower()
        query_terms = set(self._tokenize(query))

        for item in candidates:
            phrase_boost = 0.15 if normalized_query and normalized_query in item.text.lower() else 0.0
            coverage = 0.0
            if query_terms:
                text_terms = set(self._tokenize(item.text))
                coverage = len(query_terms & text_terms) / len(query_terms)
            item.score = item.score + phrase_boost + (coverage * 0.1)

        candidates.sort(key=lambda record: record.score, reverse=True)
        return candidates[:top_k]

    def _tokenize(self, text: str) -> list[str]:
        normalized = "".join(char.lower() if char.isalnum() else " " for char in text)
        return [token for token in normalized.split() if token]
