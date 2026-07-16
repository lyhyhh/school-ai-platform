"""用户/角色/权限 ORM 模型"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Table, ForeignKey
from db.session import Base


class User(Base):
    """用户"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, comment="登录名")
    password_hash = Column(String(200), nullable=False, comment="密码哈希")
    display_name = Column(String(100), nullable=False, comment="显示名称")
    email = Column(String(200), nullable=True)
    role = Column(String(50), nullable=False, default="staff", comment="admin / principal / wendy / staff")
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Role(Base):
    """角色"""
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(200))
    permissions = Column(Text, default="[]", comment="权限列表 JSON")
    created_at = Column(DateTime, default=datetime.now)
