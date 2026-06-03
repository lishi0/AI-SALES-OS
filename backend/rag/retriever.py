from __future__ import annotations

from core.config import settings
from rag.reranker import SimpleReranker
from rag.vector_store import FAISSVectorStore, RetrievalResult


class HybridRetriever:
    """混合检索器，支持关键词检索与语义检索融合。"""

    def __init__(
        self,
        *,
        vector_store: FAISSVectorStore | None = None,
        reranker: SimpleReranker | None = None,
    ) -> None:
        self.vector_store = vector_store or FAISSVectorStore()
        self.reranker = reranker or SimpleReranker()

    async def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        semantic_weight: float | None = None,
        keyword_weight: float | None = None,
    ) -> list[RetrievalResult]:
        limit = top_k or settings.rag_top_k
        resolved_semantic_weight = semantic_weight if semantic_weight is not None else settings.rag_semantic_weight
        resolved_keyword_weight = keyword_weight if keyword_weight is not None else settings.rag_keyword_weight

        semantic_candidates = await self.vector_store.similarity_search(query, top_k=max(limit * 3, limit))
        keyword_candidates = await self.vector_store.keyword_search(query, top_k=max(limit * 3, limit))

        merged: dict[str, RetrievalResult] = {}
        for candidate in semantic_candidates:
            candidate.score = candidate.semantic_score * resolved_semantic_weight
            merged[candidate.id] = candidate

        for candidate in keyword_candidates:
            existing = merged.get(candidate.id)
            weighted_keyword_score = candidate.keyword_score * resolved_keyword_weight
            if existing is None:
                candidate.score = weighted_keyword_score
                merged[candidate.id] = candidate
                continue

            existing.keyword_score = candidate.keyword_score
            existing.score = existing.score + weighted_keyword_score

        reranked = await self.reranker.rerank(query, list(merged.values()), top_k=limit)
        return reranked
