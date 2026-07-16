"""用户/角色/权限 业务逻辑"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from core.security import hash_password, verify_password, create_access_token
from modules.accounts.models import User


async def authenticate(db: AsyncSession, username: str, password: str) -> dict | None:
    """用户登录认证"""
    result = await db.execute(select(User).where(User.username == username, User.is_active == 1))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        return None

    token = create_access_token({"sub": str(user.id), "username": user.username, "role": user.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user.to_dict(),
    }


async def seed_users(db: AsyncSession):
    """预置用户（仅首次启动）"""
    from sqlalchemy import func
    result = await db.execute(select(func.count(User.id)))
    if result.scalar() > 0:
        return

    default_users = [
        {"username": "wendy", "password": "wendy123", "display_name": "Wendy", "role": "wendy"},
        {"username": "principal", "password": "principal123", "display_name": "校長", "role": "principal"},
        {"username": "admin", "password": "admin123", "display_name": "系統管理員", "role": "admin"},
    ]
    for u in default_users:
        user = User(
            username=u["username"],
            password_hash=hash_password(u["password"]),
            display_name=u["display_name"],
            role=u["role"],
        )
        db.add(user)
    await db.commit()
