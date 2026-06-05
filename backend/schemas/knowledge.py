from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeUploadResponse(BaseModel):
    document_id: str
    file_name: str
    file_type: str
    chunk_count: int
    chunk_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeDocumentItem(BaseModel):
    document_id: str
    file_name: str
    file_type: str
    chunk_count: int
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeDocumentListResponse(BaseModel):
    total: int
    items: list[KnowledgeDocumentItem] = Field(default_factory=list)


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, description="检索关键词或问题")
    top_k: int = Field(default=5, ge=1, le=20, description="返回结果数量")


class KnowledgeSearchResult(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    score: float
    semantic_score: float = 0.0
    keyword_score: float = 0.0

    model_config = ConfigDict(from_attributes=True)


class KnowledgeSearchResponse(BaseModel):
    query: str
    total: int
    items: list[KnowledgeSearchResult] = Field(default_factory=list)


class KnowledgeBatchDeleteRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1, description="待删除文档ID列表")
