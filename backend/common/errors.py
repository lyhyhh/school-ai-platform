"""统一错误处理"""

from fastapi import HTTPException
from common.schemas import ErrorResponse


class AppException(HTTPException):
    """业务异常基类"""
    def __init__(self, code: int, message: str, detail: Any = None):
        self.code = code
        self.detail = detail
        super().__init__(status_code=code, detail=ErrorResponse(code=code, message=message, detail=detail).model_dump())


class NotFound(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(404, message)


class BadRequest(AppException):
    def __init__(self, message: str = "请求参数错误"):
        super().__init__(400, message)


class PermissionDenied(AppException):
    def __init__(self, message: str = "无权限"):
        super().__init__(403, message)


class Unauthorized(AppException):
    def __init__(self, message: str = "未登录或登录已过期"):
        super().__init__(401, message)


class AIError(AppException):
    def __init__(self, message: str = "AI 服务异常"):
        super().__init__(502, message)
