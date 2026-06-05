from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile

from schemas.common import BatchOperationResponse, ResponseModel
from schemas.knowledge import (
    KnowledgeBatchDeleteRequest,
    KnowledgeDocumentListResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSearchResult,
    KnowledgeUploadResponse,
)
from services import KnowledgeService


router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def get_knowledge_service() -> KnowledgeService:
    return KnowledgeService()


@router.post("/upload", response_model=ResponseModel[KnowledgeUploadResponse])
async def upload_knowledge_document(
    file: Annotated[UploadFile, File(...)],
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
    source: Annotated[str | None, Form()] = None,
) -> ResponseModel[KnowledgeUploadResponse]:
    content = await file.read()
    result = await service.upload_document(
        file_name=file.filename or "document",
        content=content,
        metadata={"source": source or "upload"},
    )
    data = KnowledgeUploadResponse(
        document_id=result.document_id,
        file_name=result.file_name,
        file_type=result.file_type,
        chunk_count=result.chunk_count,
        chunk_ids=result.chunk_ids,
        metadata=result.metadata,
    )
    return ResponseModel.ok(data)


@router.post("/search", response_model=ResponseModel[KnowledgeSearchResponse])
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> ResponseModel[KnowledgeSearchResponse]:
    results = await service.search(payload)
    data = KnowledgeSearchResponse(
        query=payload.query,
        total=len(results),
        items=[KnowledgeSearchResult.model_validate(item) for item in results],
    )
    return ResponseModel.ok(data)


@router.get("/documents", response_model=ResponseModel[KnowledgeDocumentListResponse])
async def list_knowledge_documents(
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> ResponseModel[KnowledgeDocumentListResponse]:
    items = await service.list_documents()
    data = KnowledgeDocumentListResponse(total=len(items), items=items)
    return ResponseModel.ok(data)


@router.post("/documents/batch-delete", response_model=ResponseModel[BatchOperationResponse])
async def batch_delete_knowledge_documents(
    payload: KnowledgeBatchDeleteRequest,
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> ResponseModel[BatchOperationResponse]:
    result = await service.batch_delete_documents(payload.document_ids)
    return ResponseModel.ok(result)


@router.delete("/documents/{document_id}", response_model=ResponseModel[dict[str, object]])
async def delete_knowledge_document(
    document_id: str,
    service: Annotated[KnowledgeService, Depends(get_knowledge_service)],
) -> ResponseModel[dict[str, object]]:
    deleted_chunks = await service.delete_document(document_id)
    return ResponseModel.ok({"document_id": document_id, "deleted_chunks": deleted_chunks})
