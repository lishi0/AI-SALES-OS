from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from core.config import settings
from rag.embeddings import EmbeddingService


@dataclass(slots=True)
class VectorRecord:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RetrievalResult:
    id: str
    text: str
    metadata: dict[str, Any]
    score: float
    semantic_score: float = 0.0
    keyword_score: float = 0.0


class FAISSVectorStore:
    """FAISS 向量库实现，支持落盘持久化与混合检索基础能力。"""

    def __init__(
        self,
        *,
        index_name: str | None = None,
        storage_dir: str | Path | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.index_name = (index_name or settings.rag_index_name).strip()
        self.storage_dir = Path(storage_dir or settings.knowledge_base_dir)
        self.embedding_service = embedding_service or EmbeddingService()
        self.index_path = self.storage_dir / f"{self.index_name}.faiss"
        self.metadata_path = self.storage_dir / f"{self.index_name}.json"
        self._index: faiss.IndexFlatIP | None = None
        self._records: list[VectorRecord] = []
        self._loaded = False
        self._lock = asyncio.Lock()

    async def ensure_loaded(self) -> None:
        if self._loaded:
            return
        async with self._lock:
            if self._loaded:
                return
            await asyncio.to_thread(self._load_from_disk)
            self._loaded = True

    async def add_texts(
        self,
        texts: list[str],
        *,
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        await self.ensure_loaded()

        normalized_entries = [
            {
                "text": text.strip(),
                "metadata": (metadatas[index] if metadatas and index < len(metadatas) else {}),
                "id": (ids[index] if ids and index < len(ids) else str(uuid.uuid4())),
            }
            for index, text in enumerate(texts)
            if text.strip()
        ]
        if not normalized_entries:
            return []

        vectors = await self.embedding_service.embed_texts([entry["text"] for entry in normalized_entries])
        records = [
            VectorRecord(id=str(entry["id"]), text=str(entry["text"]), metadata=dict(entry["metadata"]))
            for entry in normalized_entries
        ]

        async with self._lock:
            await asyncio.to_thread(self._add_vectors, records, vectors)
        return [record.id for record in records]

    async def similarity_search(self, query: str, *, top_k: int | None = None) -> list[RetrievalResult]:
        await self.ensure_loaded()
        if self._index is None or not self._records:
            return []

        limit = top_k or settings.rag_top_k
        query_vector = await self.embedding_service.embed_query(query)
        return await asyncio.to_thread(self._semantic_search_sync, query_vector, limit)

    async def keyword_search(self, query: str, *, top_k: int | None = None) -> list[RetrievalResult]:
        await self.ensure_loaded()
        if not self._records:
            return []

        limit = top_k or settings.rag_top_k
        return await asyncio.to_thread(self._keyword_search_sync, query, limit)

    async def persist(self) -> None:
        await self.ensure_loaded()
        async with self._lock:
            await asyncio.to_thread(self._persist_sync)

    async def list_records(self) -> list[VectorRecord]:
        await self.ensure_loaded()
        return [VectorRecord(id=record.id, text=record.text, metadata=dict(record.metadata)) for record in self._records]

    async def delete_by_document_id(self, document_id: str) -> int:
        await self.ensure_loaded()
        normalized_document_id = document_id.strip()
        if not normalized_document_id:
            return 0

        async with self._lock:
            removed_records = [
                record
                for record in self._records
                if str(record.metadata.get("document_id", "")).strip() == normalized_document_id
            ]
            if not removed_records:
                return 0

            remaining_records = [
                record
                for record in self._records
                if str(record.metadata.get("document_id", "")).strip() != normalized_document_id
            ]
            remaining_vectors: list[list[float]] = []
            if remaining_records:
                remaining_vectors = await self.embedding_service.embed_texts([record.text for record in remaining_records])
            await asyncio.to_thread(self._replace_records, remaining_records, remaining_vectors)
            return len(removed_records)

    def _load_from_disk(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        if not self.metadata_path.exists():
            self._records = []
            self._index = None
            return

        payload = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self._records = [VectorRecord(**item) for item in payload.get("records", [])]
        if self.index_path.exists():
            self._index = faiss.read_index(str(self.index_path))
        else:
            self._index = None

    def _persist_sync(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        payload = {"records": [asdict(record) for record in self._records]}
        self.metadata_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        if self._index is not None:
            faiss.write_index(self._index, str(self.index_path))
        elif self.index_path.exists():
            self.index_path.unlink()

    def _add_vectors(self, records: list[VectorRecord], vectors: list[list[float]]) -> None:
        if not records:
            return

        array = np.asarray(vectors, dtype="float32")
        faiss.normalize_L2(array)

        if self._index is None:
            self._index = faiss.IndexFlatIP(array.shape[1])

        self._index.add(array)
        self._records.extend(records)
        self._persist_sync()

    def _replace_records(self, records: list[VectorRecord], vectors: list[list[float]]) -> None:
        self._records = list(records)
        if not records:
            self._index = None
            self._persist_sync()
            return

        array = np.asarray(vectors, dtype="float32")
        faiss.normalize_L2(array)
        index = faiss.IndexFlatIP(array.shape[1])
        index.add(array)
        self._index = index
        self._persist_sync()

    def _semantic_search_sync(self, query_vector: list[float], top_k: int) -> list[RetrievalResult]:
        if self._index is None:
            return []

        query = np.asarray([query_vector], dtype="float32")
        faiss.normalize_L2(query)
        scores, indices = self._index.search(query, min(top_k, len(self._records)))

        results: list[RetrievalResult] = []
        for score, index in zip(scores[0], indices[0], strict=False):
            if index < 0:
                continue
            record = self._records[index]
            results.append(
                RetrievalResult(
                    id=record.id,
                    text=record.text,
                    metadata=record.metadata,
                    score=float(score),
                    semantic_score=float(score),
                ),
            )
        return results

    def _keyword_search_sync(self, query: str, top_k: int) -> list[RetrievalResult]:
        tokens = self._tokenize(query)
        if not tokens:
            return []

        results: list[RetrievalResult] = []
        for record in self._records:
            text_tokens = self._tokenize(record.text)
            if not text_tokens:
                continue

            overlap = sum(text_tokens.count(token) for token in tokens)
            coverage = sum(1 for token in set(tokens) if token in text_tokens)
            if overlap <= 0:
                continue

            score = overlap + (coverage / max(1, len(set(tokens))))
            results.append(
                RetrievalResult(
                    id=record.id,
                    text=record.text,
                    metadata=record.metadata,
                    score=float(score),
                    keyword_score=float(score),
                ),
            )

        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]

    def _tokenize(self, text: str) -> list[str]:
        normalized = "".join(char.lower() if char.isalnum() else " " for char in text)
        return [token for token in normalized.split() if token]
