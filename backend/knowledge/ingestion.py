from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from knowledge.chunker import DocumentChunker, KnowledgeChunk
from knowledge.parser import DocumentParser, ParsedDocument
from rag.vector_store import FAISSVectorStore


@dataclass(slots=True)
class IngestionResult:
    document_id: str
    file_name: str
    file_type: str
    chunk_count: int
    chunk_ids: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class KnowledgeIngestionService:
    """文档导入服务，打通解析、分片、嵌入和存储全流程。"""

    def __init__(
        self,
        *,
        parser: DocumentParser | None = None,
        chunker: DocumentChunker | None = None,
        vector_store: FAISSVectorStore | None = None,
    ) -> None:
        self.parser = parser or DocumentParser()
        self.chunker = chunker or DocumentChunker()
        self.vector_store = vector_store or FAISSVectorStore()

    async def ingest_document(
        self,
        *,
        file_name: str,
        content: bytes,
        metadata: dict[str, Any] | None = None,
    ) -> IngestionResult:
        parsed = await self.parser.parse(file_name=file_name, content=content, metadata=metadata)
        chunks = await self.chunker.chunk_document(parsed)
        chunk_ids = await self._store_chunks(parsed, chunks)

        return IngestionResult(
            document_id=parsed.document_id,
            file_name=parsed.file_name,
            file_type=parsed.file_type,
            chunk_count=len(chunks),
            chunk_ids=chunk_ids,
            metadata=parsed.metadata,
        )

    async def ingest_path(
        self,
        file_path: str | Path,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> IngestionResult:
        path = Path(file_path)
        content = await asyncio.to_thread(path.read_bytes)
        return await self.ingest_document(file_name=path.name, content=content, metadata=metadata)

    async def _store_chunks(self, parsed: ParsedDocument, chunks: list[KnowledgeChunk]) -> list[str]:
        texts = [chunk.text for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]
        ids = [chunk.chunk_id for chunk in chunks]
        stored_ids = await self.vector_store.add_texts(texts, metadatas=metadatas, ids=ids)
        await self.vector_store.persist()
        return stored_ids
