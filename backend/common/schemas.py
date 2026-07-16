"""统一响应格式"""

from typing import Any, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel):
    """成功响应"""
    code: int = 0
    data: Any = None
    message: str = "ok"


class ListResponse(BaseModel):
    """列表响应"""
    code: int = 0
    data: list = []
    total: int = 0
    page: int = 1
    page_size: int = 20
    message: str = "ok"


class ErrorResponse(BaseModel):
    """错误响应"""
    code: int
    message: str
    detail: Any = None


def success(data: Any = None, message: str = "ok") -> SuccessResponse:
    return SuccessResponse(data=data, message=message)


def list_response(
    data: list, total: int, page: int = 1, page_size: int = 20
) -> ListResponse:
    return ListResponse(data=data, total=total, page=page, page_size=page_size)
