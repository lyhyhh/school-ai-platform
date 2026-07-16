"""审计日志业务逻辑"""

import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from modules.audit.models import AuditLog


async def log(
    db: AsyncSession,
    user_id: str,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    detail: dict | None = None,
    ip_address: str | None = None,
):
    """写审计日志"""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        detail=json.dumps(detail, ensure_ascii=False) if detail else None,
        ip_address=ip_address,
    )
    db.add(entry)
    await db.commit()


async def get_logs(
    db: AsyncSession,
    entity_type: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """查询审计日志"""
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)

    count_stmt = select(AuditLog.id)
    if entity_type:
        count_stmt = count_stmt.where(AuditLog.entity_type == entity_type)
    total_result = await db.execute(count_stmt)
    total = len(total_result.scalars().all())

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    result = await db.execute(stmt)
    items = [row.to_dict() for row in result.scalars().all()]

    return {"items": items, "total": total, "page": page, "page_size": page_size}
