from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorDetail(BaseModel):
    message: str
    detail: str | None = None
    details: list[Any] | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class DataResponse[T](BaseModel):
    data: T
    message: str = "Success"


class PaginatedResponse[T](BaseModel):
    data: list[T]
    total: int
    has_next: bool
    message: str = "Success"
