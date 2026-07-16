"""Wendy 模块 Pydantic Schema"""

from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel


# ─── 范本 ────────────────────────────────────

class VariableDefine(BaseModel):
    name: str
    label: str
    type: str  # date / text / textarea / select
    options: list[str] | None = None


class TemplateCreate(BaseModel):
    title: str
    category: str
    content: str
    variables: list[VariableDefine] = []
    language: str = "zh"


class TemplateUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None
    variables: Optional[list[VariableDefine]] = None
    language: Optional[str] = None


class TemplateResponse(BaseModel):
    id: int
    title: str
    category: str
    content: str
    variables: list[VariableDefine]
    language: str
    version: int
    is_active: int
    usage_count: int
    created_at: str | None = None
    updated_at: str | None = None


# ─── AI 生成 ────────────────────────────────

class GenerateRequest(BaseModel):
    template_id: int
    variables: dict[str, str]


class GenerateResponse(BaseModel):
    content_zh: str
    content_en: str | None = None
    summary: str | None = None


# ─── 通告 ────────────────────────────────────

class NoticeCreate(BaseModel):
    template_id: int | None = None
    title: str
    content_zh: str
    content_en: str | None = None
    category: str = "other"
    target_grade: str = ""


class NoticeUpdate(BaseModel):
    title: Optional[str] = None
    content_zh: Optional[str] = None
    content_en: Optional[str] = None
    category: Optional[str] = None
    target_grade: Optional[str] = None


class NoticeResponse(BaseModel):
    id: int
    template_id: int | None = None
    title: str
    content_zh: str
    content_en: str | None = None
    category: str
    target_grade: str
    status: str
    current_version: int
    approver_reviewer: str | None = None
    approver_principal: str | None = None
    approve_comment: str | None = None
    approved_at: str | None = None
    created_by: str
    created_at: str | None = None
    updated_at: str | None = None


class ApproveRequest(BaseModel):
    action: str  # approve / reject
    role: str = "reviewer"  # reviewer / principal
    comment: str | None = None
    approver: str = "审批人"


class NoticeListResponse(BaseModel):
    items: list[NoticeResponse]
    total: int
    page: int
    page_size: int


class BatchSendRequest(BaseModel):
    ids: list[int]
    confirmed_by: str = "Wendy"


# ─── 代课模块 ──────────────────────────────────

class TeacherCreate(BaseModel):
    name: str
    email: Optional[str] = None
    subjects: list[str] = []
    periods_per_week: int = 0
    priority: int = 0
    note: Optional[str] = None


class TeacherUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    subjects: Optional[list[str]] = None
    periods_per_week: Optional[int] = None
    priority: Optional[int] = None
    note: Optional[str] = None


class TeacherResponse(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    subjects: list[str]
    periods_per_week: int
    is_active: int
    priority: int
    note: Optional[str] = None
    created_at: Optional[str] = None


class TimetableBatchCreate(BaseModel):
    """批量录入课表"""
    teacher_id: int
    day_of_week: int
    period: int
    class_name: str
    subject: str


class TimetableResponse(BaseModel):
    id: int
    teacher_id: int
    day_of_week: int
    period: int
    class_name: str
    subject: str


class LeaveCreate(BaseModel):
    teacher_id: int
    start_date: date
    end_date: date
    reason: str = "公假"
    status: str = "approved"


class LeaveResponse(BaseModel):
    id: int
    teacher_id: int
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    reason: str
    status: str
    created_at: Optional[str] = None


class SubstituteResponse(BaseModel):
    id: int
    leave_id: Optional[int] = None
    date: Optional[str] = None
    period: int
    absent_teacher_id: int
    substitute_teacher_id: Optional[int] = None
    subject: str
    class_name: str
    status: str
    manual_reason: Optional[str] = None
    score: Optional[int] = None
    confirmed_by: Optional[str] = None
    created_at: Optional[str] = None


class MatchCandidate(BaseModel):
    """匹配候选教师"""
    teacher_id: int
    teacher_name: str
    score: float
    details: dict
    reason: str


class MatchResult(BaseModel):
    """匹配结果"""
    period: int
    period_label: str
    subject: str
    class_name: str
    absent_teacher: str
    absent_teacher_id: int
    candidates: list[MatchCandidate]


class MatchRequest(BaseModel):
    date: str  # YYYY-MM-DD


class AssignRequest(BaseModel):
    substitute_teacher_id: int
    confirmed_by: str = "Wendy"
    manual_reason: Optional[str] = None


# ─── Agent 可观测性 ──────────────────────────────


class HumanDecisionRequest(BaseModel):
    """HITL 人工决策请求"""
    trace_id: str
    decision: str  # "approve" | "reject" | "retry"
    comment: Optional[str] = None
