"""Wendy 通告 + 代课模块 ORM 模型"""

import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, ForeignKey, UniqueConstraint
from db.session import Base


class NoticeTemplate(Base):
    """通告范本"""
    __tablename__ = "notice_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False, comment="范本名称")
    category = Column(String(50), nullable=False, comment="分类")
    content = Column(Text, nullable=False, comment="范本内容，含 {{变量}} 占位符")
    variables = Column(Text, nullable=False, default="[]", comment="变量定义 JSON")
    language = Column(String(10), default="zh")
    version = Column(Integer, default=1)
    is_active = Column(Integer, default=1)
    usage_count = Column(Integer, default=0, comment="使用次数")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "content": self.content,
            "variables": json.loads(self.variables) if isinstance(self.variables, str) else self.variables,
            "language": self.language,
            "version": self.version,
            "is_active": self.is_active,
            "usage_count": self.usage_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Notice(Base):
    """通告记录"""
    __tablename__ = "notices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(Integer, ForeignKey("notice_templates.id"), nullable=True)
    title = Column(String(200), nullable=False, comment="通告标题")
    content_zh = Column(Text, nullable=False, comment="中文内容")
    content_en = Column(Text, nullable=True, comment="英文内容")
    category = Column(String(50), default="other", comment="通告分类")
    target_grade = Column(String(100), default="", comment="目标年级")
    status = Column(String(20), default="draft", comment="draft/pending_review/pending_principal/approved/rejected/sent")
    current_version = Column(Integer, default=1)
    approver_reviewer = Column(String(100), nullable=True, comment="上级审批人")
    approver_principal = Column(String(100), nullable=True, comment="校长审批人")
    approve_comment = Column(Text, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    created_by = Column(String(100), default="Wendy")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "template_id": self.template_id,
            "title": self.title,
            "content_zh": self.content_zh,
            "content_en": self.content_en,
            "category": self.category,
            "target_grade": self.target_grade,
            "status": self.status,
            "current_version": self.current_version,
            "approver_reviewer": self.approver_reviewer,
            "approver_principal": self.approver_principal,
            "approve_comment": self.approve_comment,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ─── 代课模块 模型 ─────────────────────────────


class Teacher(Base):
    """教师信息"""
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="教师姓名")
    email = Column(String(200), nullable=True)
    subjects = Column(Text, nullable=False, default="[]", comment="任教科目 JSON")
    periods_per_week = Column(Integer, default=0, comment="每周教担")
    is_active = Column(Integer, default=1)
    priority = Column(Integer, default=0, comment="代课优先标记 +/回避 -")
    note = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "subjects": json.loads(self.subjects) if isinstance(self.subjects, str) else self.subjects,
            "periods_per_week": self.periods_per_week,
            "is_active": self.is_active,
            "priority": self.priority,
            "note": self.note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Timetable(Base):
    """课表"""
    __tablename__ = "timetables"

    id = Column(Integer, primary_key=True, autoincrement=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    day_of_week = Column(Integer, nullable=False, comment="1=周一…5=周五")
    period = Column(Integer, nullable=False, comment="1~8节")
    class_name = Column(String(50), nullable=False, comment="班级")
    subject = Column(String(50), nullable=False, comment="科目")
    __table_args__ = (UniqueConstraint("teacher_id", "day_of_week", "period", name="uq_timetable"),)

    def to_dict(self):
        return {
            "id": self.id,
            "teacher_id": self.teacher_id,
            "day_of_week": self.day_of_week,
            "period": self.period,
            "class_name": self.class_name,
            "subject": self.subject,
        }


class Leave(Base):
    """请假记录"""
    __tablename__ = "leaves"

    id = Column(Integer, primary_key=True, autoincrement=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(String(100), default="公假", comment="公假/病假/事假")
    status = Column(String(20), default="approved")
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "teacher_id": self.teacher_id,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "reason": self.reason,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Substitute(Base):
    """代课安排"""
    __tablename__ = "substitutes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    leave_id = Column(Integer, ForeignKey("leaves.id"), nullable=True)
    date = Column(Date, nullable=False)
    period = Column(Integer, nullable=False, comment="第几节")
    absent_teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    substitute_teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=True)
    subject = Column(String(50), nullable=False)
    class_name = Column(String(50), nullable=False)
    status = Column(String(20), default="pending", comment="pending/assigned/confirmed/completed/cancelled")
    manual_reason = Column(Text, nullable=True, comment="人工改派原因")
    score = Column(Integer, nullable=True, comment="匹配评分")
    confirmed_by = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "leave_id": self.leave_id,
            "date": self.date.isoformat() if self.date else None,
            "period": self.period,
            "absent_teacher_id": self.absent_teacher_id,
            "substitute_teacher_id": self.substitute_teacher_id,
            "subject": self.subject,
            "class_name": self.class_name,
            "status": self.status,
            "manual_reason": self.manual_reason,
            "score": self.score,
            "confirmed_by": self.confirmed_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
