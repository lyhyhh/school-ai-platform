"""RBAC 权限校验"""

from functools import wraps
from typing import Optional
from fastapi import Depends, HTTPException
from core.security import get_current_user


async def require_role(role: str, user: Optional[dict] = Depends(get_current_user)):
    """要求特定角色"""
    if user is None:
        raise HTTPException(status_code=401, detail="未登录")
    if user.get("role") != role and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="无权限")
    return user


async def require_permission(permission: str, user: Optional[dict] = Depends(get_current_user)):
    """要求特定权限（预留）"""
    if user is None:
        raise HTTPException(status_code=401, detail="未登录")
    # TODO: 从数据库加载用户权限进行校验
    return user
