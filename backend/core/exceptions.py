from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


@dataclass(frozen=True)
class AppException(Exception):
    status_code: int
    message: str
    code: int | None = None
    data: dict[str, Any] | None = None

    def to_response(self) -> JSONResponse:
        payload = {
            "code": self.code if self.code is not None else self.status_code,
            "data": self.data or {},
            "message": self.message,
        }
        return JSONResponse(status_code=self.status_code, content=payload)


class NotFoundError(AppException):
    def __init__(self, message: str = "not found") -> None:
        super().__init__(status_code=404, message=message)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "unauthorized") -> None:
        super().__init__(status_code=401, message=message)


class ForbiddenError(AppException):
    def __init__(self, message: str = "forbidden") -> None:
        super().__init__(status_code=403, message=message)


class BadRequestError(AppException):
    def __init__(self, message: str = "bad request") -> None:
        super().__init__(status_code=400, message=message)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def _app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        return exc.to_response()

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "data": {}, "message": exc.detail},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "code": 422,
                "data": {"errors": jsonable_encoder(exc.errors(), custom_encoder={ValueError: str})},
                "message": "validation error",
            },
        )

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"code": 500, "data": {}, "message": "internal server error"},
        )
