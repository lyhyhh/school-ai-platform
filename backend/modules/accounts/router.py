"""用户/角色/权限 API 路由"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from modules.accounts.schemas import LoginRequest, LoginResponse
from modules.accounts.service import authenticate as auth_service

router = APIRouter(tags=["用户认证"])


@router.post("/accounts/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    result = await auth_service(db, req.username, req.password)
    if not result:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return result


@router.get("/accounts/me")
async def get_me(db: AsyncSession = Depends(get_db)):
    """获取当前用户信息（Phase 1 暂返回默认用户）"""
    from modules.accounts.models import User
    from sqlalchemy import select
    result = await db.execute(select(User).where(User.username == "wendy"))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user.to_dict()
