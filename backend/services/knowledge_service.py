from __future__ import annotations

from typing import Any

from core.exceptions import BadRequestError, NotFoundError
from knowledge.ingestion import IngestionResult, KnowledgeIngestionService
from rag.retriever import HybridRetriever
from rag.vector_store import RetrievalResult, VectorRecord
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.knowledge import KnowledgeDocumentItem, KnowledgeSearchRequest


class KnowledgeService:
    """知识库服务，封装文档导入与混合检索能力。"""

    def __init__(
        self,
        *,
        ingestion_service: KnowledgeIngestionService | None = None,
        retriever: HybridRetriever | None = None,
    ) -> None:
        self.ingestion_service = ingestion_service or KnowledgeIngestionService()
        self.retriever = retriever or HybridRetriever(vector_store=self.ingestion_service.vector_store)

    async def upload_document(
        self,
        *,
        file_name: str,
        content: bytes,
        metadata: dict[str, Any] | None = None,
    ) -> IngestionResult:
        if not file_name.strip():
            raise BadRequestError("file name is required")
        if not content:
            raise BadRequestError("file content is required")
        return await self.ingestion_service.ingest_document(
            file_name=file_name,
            content=content,
            metadata=metadata,
        )

    async def search(self, payload: KnowledgeSearchRequest) -> list[RetrievalResult]:
        return await self.retriever.retrieve(payload.query, top_k=payload.top_k)

    async def list_documents(self) -> list[KnowledgeDocumentItem]:
        records = await self.ingestion_service.vector_store.list_records()
        grouped = self._group_records_by_document(records)
        return sorted(grouped.values(), key=lambda item: item.document_id)

    async def delete_document(self, document_id: str) -> int:
        normalized_document_id = document_id.strip()
        if not normalized_document_id:
            raise BadRequestError("document id is required")

        deleted_count = await self.ingestion_service.vector_store.delete_by_document_id(normalized_document_id)
        if deleted_count <= 0:
            raise NotFoundError("document not found")
        return deleted_count

    async def batch_delete_documents(self, document_ids: list[str]) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for document_id in document_ids:
            try:
                await self.delete_document(document_id)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=document_id, success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=document_id, success=True, message="document deleted"))
        return BatchOperationResponse.from_results(items)

    def _group_records_by_document(self, records: list[VectorRecord]) -> dict[str, KnowledgeDocumentItem]:
        grouped: dict[str, KnowledgeDocumentItem] = {}
        for record in records:
            metadata = dict(record.metadata)
            document_id = str(metadata.get("document_id", "")).strip()
            if not document_id:
                continue
            item = grouped.get(document_id)
            if item is None:
                grouped[document_id] = KnowledgeDocumentItem(
                    document_id=document_id,
                    file_name=str(metadata.get("source_file_name", document_id)),
                    file_type=str(metadata.get("file_type", "unknown")),
                    chunk_count=1,
                    metadata=metadata,
                )
                continue
            item.chunk_count += 1
        return grouped
