"""审计日志 ORM 模型"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from db.session import Base


class AuditLog(Base):
    """审计日志"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100), nullable=False, comment="操作用户")
    action = Column(String(100), nullable=False, comment="操作类型: create/update/delete/approve/export/...")
    entity_type = Column(String(100), nullable=False, comment="实体类型: notice/substitute/...")
    entity_id = Column(Integer, nullable=True)
    detail = Column(Text, nullable=True, comment="操作详情 JSON")
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "detail": self.detail,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
