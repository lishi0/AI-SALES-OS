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

