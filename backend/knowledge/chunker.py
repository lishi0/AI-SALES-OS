from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.config import settings
from knowledge.parser import ParsedDocument


@dataclass(slots=True)
class KnowledgeChunk:
    chunk_id: str
    document_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class DocumentChunker:
    """文档分片器，按段落优先并带重叠窗口。"""

    def __init__(self, *, chunk_size: int | None = None, chunk_overlap: int | None = None) -> None:
        self.chunk_size = chunk_size or settings.rag_chunk_size
        self.chunk_overlap = chunk_overlap or settings.rag_chunk_overlap

    async def chunk_document(self, document: ParsedDocument) -> list[KnowledgeChunk]:
        chunks = self._split_text(document.text)
        results: list[KnowledgeChunk] = []
        total_chunks = len(chunks)

        for index, text in enumerate(chunks):
            metadata = {
                **document.metadata,
                "document_id": document.document_id,
                "chunk_index": index,
                "total_chunks": total_chunks,
            }
            results.append(
                KnowledgeChunk(
                    chunk_id=f"{document.document_id}_chunk_{index}",
                    document_id=document.document_id,
                    text=text,
                    metadata=metadata,
                ),
            )
        return results

    def _split_text(self, text: str) -> list[str]:
        paragraphs = [paragraph.strip() for paragraph in text.split("\n") if paragraph.strip()]
        chunks: list[str] = []
        current = ""

        for paragraph in paragraphs:
            candidate = f"{current}\n{paragraph}".strip() if current else paragraph
            if len(candidate) <= self.chunk_size:
                current = candidate
                continue

            if current:
                chunks.append(current)
            current = self._with_overlap(chunks[-1] if chunks else "", paragraph)

            while len(current) > self.chunk_size:
                chunks.append(current[: self.chunk_size].strip())
                current = self._tail_overlap(current)

        if current:
            chunks.append(current.strip())
        return [chunk for chunk in chunks if chunk]

    def _with_overlap(self, previous_chunk: str, next_paragraph: str) -> str:
        if not previous_chunk:
            return next_paragraph
        overlap = previous_chunk[-self.chunk_overlap :] if self.chunk_overlap > 0 else ""
        return f"{overlap}\n{next_paragraph}".strip()

    def _tail_overlap(self, text: str) -> str:
        start = max(0, self.chunk_size - self.chunk_overlap)
        return text[start:].strip()
