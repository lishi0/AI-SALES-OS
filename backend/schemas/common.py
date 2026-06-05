from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel


T = TypeVar("T")


class ResponseModel(BaseModel, Generic[T]):
    code: int = 200
    data: T
    message: str = "success"

    @classmethod
    def ok(cls, data: T, message: str = "success") -> "ResponseModel[T]":
        return cls(code=200, data=data, message=message)

    @classmethod
    def empty_ok(cls, message: str = "success") -> "ResponseModel[dict[str, Any]]":
        return cls(code=200, data={}, message=message)


class BatchItemResult(BaseModel):
    item_id: str
    success: bool
    message: str = ""


class BatchOperationResponse(BaseModel):
    total: int
    success_count: int
    failure_count: int
    items: list[BatchItemResult]

    @classmethod
    def from_results(cls, items: list[BatchItemResult]) -> "BatchOperationResponse":
        success_count = sum(1 for item in items if item.success)
        return cls(
            total=len(items),
            success_count=success_count,
            failure_count=len(items) - success_count,
            items=items,
        )
