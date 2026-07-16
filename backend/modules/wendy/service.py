"""Wendy 通告模块 业务逻辑"""

import json
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from modules.wendy.models import NoticeTemplate, Notice
from modules.wendy.schemas import GenerateRequest
from modules.ai.llm_client import chat_completion
from modules.wendy.agents.notice_agent import NoticeAgent
from modules.wendy.agents.translation_agent import TranslationAgent


# ─── 范本管理 ─────────────────────────────────────

async def get_templates(db: AsyncSession, category: str = None) -> list[dict]:
    stmt = select(NoticeTemplate).where(NoticeTemplate.is_active == 1)
    if category:
        stmt = stmt.where(NoticeTemplate.category == category)
    stmt = stmt.order_by(NoticeTemplate.category, NoticeTemplate.id)
    result = await db.execute(stmt)
    return [row.to_dict() for row in result.scalars().all()]


async def get_template(db: AsyncSession, template_id: int) -> dict | None:
    result = await db.execute(select(NoticeTemplate).where(NoticeTemplate.id == template_id))
    row = result.scalar_one_or_none()
    return row.to_dict() if row else None


async def create_template(db: AsyncSession, data: dict) -> dict:
    template = NoticeTemplate(
        title=data["title"],
        category=data["category"],
        content=data["content"],
        variables=json.dumps([v.model_dump() for v in data.get("variables", [])], ensure_ascii=False),
        language=data.get("language", "zh"),
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template.to_dict()


async def update_template(db: AsyncSession, template_id: int, data: dict) -> dict | None:
    result = await db.execute(select(NoticeTemplate).where(NoticeTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        return None
    for key in ("title", "category", "content", "language"):
        if key in data:
            setattr(template, key, data[key])
    if "variables" in data:
        template.variables = json.dumps([v.model_dump() for v in data["variables"]], ensure_ascii=False)
    template.updated_at = datetime.now()
    await db.commit()
    await db.refresh(template)
    return template.to_dict()


async def delete_template(db: AsyncSession, template_id: int) -> bool:
    result = await db.execute(select(NoticeTemplate).where(NoticeTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        return False
    template.is_active = 0
    template.updated_at = datetime.now()
    await db.commit()
    return True


# ─── AI 通告生成 ──────────────────────────────────

async def generate_notice(req: GenerateRequest, db: AsyncSession) -> dict:
    """AI 生成通告草稿 → 委托 NoticeAgent"""
    result = await db.execute(select(NoticeTemplate).where(NoticeTemplate.id == req.template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise ValueError(f"范本不存在: {req.template_id}")

    agent = NoticeAgent(db=db, llm=chat_completion)
    result = await agent.run(
        template=template.to_dict(),
        variables=dict(req.variables),
    )

    # 更新范本使用次数（DB 操作保留在 Service 层）
    template.usage_count = (template.usage_count or 0) + 1
    await db.commit()

    return result


# ─── AI 生成英文版 ──────────────────────────────

async def generate_english(db: AsyncSession, notice_id: int) -> dict | None:
    """AI 生成英文版通告 → 委托 TranslationAgent"""
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return None
    if not notice.content_zh:
        raise ValueError("通告中文内容为空")

    agent = TranslationAgent(db=db, llm=chat_completion)
    trans_result = await agent.run(content_zh=notice.content_zh)

    notice.content_en = trans_result.get("content_en")
    notice.updated_at = datetime.now()
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


# ─── 通告 CRUD ────────────────────────────────────

async def create_notice(db: AsyncSession, data: dict) -> dict:
    notice = Notice(
        template_id=data.get("template_id"),
        title=data["title"],
        content_zh=data["content_zh"],
        content_en=data.get("content_en"),
        category=data.get("category", "other"),
        target_grade=data.get("target_grade", ""),
        created_by=data.get("created_by", "Wendy"),
    )
    db.add(notice)
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


async def get_notices(db: AsyncSession, status: str = None, page: int = 1, page_size: int = 20) -> dict:
    stmt = select(Notice).order_by(Notice.created_at.desc())
    count_stmt = select(func.count(Notice.id))
    if status:
        stmt = stmt.where(Notice.status == status)
        count_stmt = count_stmt.where(Notice.status == status)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    result = await db.execute(stmt)
    items = [row.to_dict() for row in result.scalars().all()]

    return {"items": items, "total": total, "page": page, "page_size": page_size}


async def get_notice(db: AsyncSession, notice_id: int) -> dict | None:
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    row = result.scalar_one_or_none()
    return row.to_dict() if row else None


async def update_notice(db: AsyncSession, notice_id: int, data: dict) -> dict | None:
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return None
    for key in ("title", "content_zh", "content_en", "category", "target_grade"):
        if key in data:
            setattr(notice, key, data[key])
    notice.current_version += 1
    notice.updated_at = datetime.now()
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


# ─── 审批流（两级）──────────────────────────────

async def submit_notice(db: AsyncSession, notice_id: int) -> dict | None:
    """提交审批 → pending_review"""
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return None
    notice.status = "pending_review"  # 等待上级审批
    notice.updated_at = datetime.now()
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


async def approve_notice(
    db: AsyncSession,
    notice_id: int,
    action: str,
    role: str = "reviewer",
    approver: str = "审批人",
    comment: str = "",
) -> dict | None:
    """两级审批：reviewer → principal"""
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return None

    if action == "reject":
        notice.status = "rejected"
        notice.approve_comment = comment
        if role == "reviewer":
            notice.approver_reviewer = approver
        else:
            notice.approver_principal = approver
    elif role == "reviewer":
        # 上级审批通过 → 进校长审批
        notice.status = "pending_principal"
        notice.approver_reviewer = approver
        notice.approve_comment = comment
    elif role == "principal":
        # 校长审批通过
        notice.status = "approved"
        notice.approver_principal = approver
        notice.approve_comment = comment
        notice.approved_at = datetime.now()

    notice.updated_at = datetime.now()
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


async def batch_send_notices(db: AsyncSession, ids: list[int]) -> int:
    """批量发送通告"""
    from sqlalchemy import update as sql_update
    result = await db.execute(
        sql_update(Notice).where(Notice.id.in_(ids), Notice.status == "approved")
        .values(status="sent", updated_at=datetime.now())
    )
    await db.commit()
    return result.rowcount


async def send_notice(db: AsyncSession, notice_id: int) -> dict | None:
    """发送通告 → sent"""
    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        return None
    notice.status = "sent"
    notice.updated_at = datetime.now()
    await db.commit()
    await db.refresh(notice)
    return notice.to_dict()


# ─── 预置范本数据 ─────────────────────────────

SEED_TEMPLATES = [
    {
        "title": "考试安排通知",
        "category": "考试安排",
        "content": "致各位家长：\n\n本校将于 {{date}} 举行 {{exam_name}}，现将有关安排通知如下：\n\n一、考试日期：{{date}}\n二、考试科目：{{subjects}}\n三、考试时间：{{start_time}} - {{end_time}}\n四、考试地点：{{location}}\n\n请家长督促贵子弟认真备考，准时出席。如有疑问，请与班主任联系。\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "date","label": "考试日期","type": "date"},{"name": "exam_name","label": "考试名称","type": "text"},{"name": "subjects","label": "考试科目","type": "text"},{"name": "start_time","label": "开始时间","type": "text"},{"name": "end_time","label": "结束时间","type": "text"},{"name": "location","label": "考试地点","type": "text"}],
    },
    {
        "title": "假期安排通知",
        "category": "假期通知",
        "content": "致各位家长：\n\n根据学校校历安排，现将 {{holiday_name}} 放假事宜通知如下：\n\n一、放假时间：{{start_date}} 至 {{end_date}}\n二、返校日期：{{return_date}}\n三、假期注意事项：\n1. 请家长督促子女完成假期作业\n2. 注意假期安全，避免前往危险场所\n3. {{extra_notes}}\n\n祝假期愉快！\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "holiday_name","label": "假期名称","type": "text"},{"name": "start_date","label": "开始日期","type": "date"},{"name": "end_date","label": "结束日期","type": "date"},{"name": "return_date","label": "返校日期","type": "date"},{"name": "extra_notes","label": "补充事项","type": "text"}],
    },
    {
        "title": "家长会邀请函",
        "category": "家长会",
        "content": "致各位家长：\n\n为了加强家校沟通，让您更好地了解贵子弟在校学习情况，本校定于 {{date}} 召开 {{level}} 家长会。\n\n具体安排如下：\n\n一、日期：{{date}}\n二、时间：{{time}}\n三、地点：{{location}}\n四、会议内容：\n1. {{agenda_item_1}}\n2. {{agenda_item_2}}\n3. 个别交流\n\n敬请各位家长准时出席。\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "date","label": "家长会日期","type": "date"},{"name": "time","label": "会议时间","type": "text"},{"name": "location","label": "地点","type": "text"},{"name": "level","label": "年级","type": "select","options": ["全校","中一","中二","中三"]},{"name": "agenda_item_1","label": "议程一","type": "text"},{"name": "agenda_item_2","label": "议程二","type": "text"}],
    },
    {
        "title": "缴费提醒",
        "category": "缴费提醒",
        "content": "致各位家长：\n\n有关 {{fee_name}} 缴费事宜，请留意以下信息：\n\n一、缴费项目：{{fee_name}}\n二、缴费金额：HK${{amount}}\n三、缴费截止日期：{{deadline}}\n四、缴费方式：{{payment_method}}\n\n请家长于截止日期前完成缴费。逾期未缴者，将按学校规定处理。\n\n如有疑问，请与校务处联系。\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "fee_name","label": "缴费项目","type": "text"},{"name": "amount","label": "金额","type": "text"},{"name": "deadline","label": "截止日期","type": "date"},{"name": "payment_method","label": "缴费方式","type": "text"}],
    },
    {
        "title": "恶劣天气安排",
        "category": "天气",
        "content": "致各位家长：\n\n根据香港天文台最新预报，{{weather_type}} 即将影响本港。现就相关安排通知如下：\n\n一、{{weather_type}} 期间，学校将根据教育局指引作出相应安排\n二、如天文台发出 {{signal_level}} 信号，学校将停课\n三、请家长留意天文台最新消息及学校通知\n四、{{extra_notes}}\n\n请各位家长做好防范措施，确保子女安全。\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "weather_type","label": "天气类型","type": "select","options": ["台风","暴雨","极端天气"]},{"name": "signal_level","label": "信号级别","type": "text"},{"name": "extra_notes","label": "补充说明","type": "text"}],
    },
    {
        "title": "一般通告",
        "category": "其他",
        "content": "致各位家长：\n\n本校谨定于 {{date}} 进行 {{event}}，现将有关事项通知如下：\n\n{{details}}\n\n敬请各位家长垂注。\n\n此致\n贵家长\n\n{{signature}}\n{{school_name}}\n{{current_date}}",
        "variables": [{"name": "date","label": "日期","type": "date"},{"name": "event","label": "事项","type": "text"},{"name": "details","label": "详细内容","type": "textarea"}],
    },
]


async def seed_templates(db: AsyncSession):
    from sqlalchemy import func
    result = await db.execute(select(func.count(NoticeTemplate.id)))
    if result.scalar() > 0:
        return
    for item in SEED_TEMPLATES:
        template = NoticeTemplate(
            title=item["title"],
            category=item["category"],
            content=item["content"],
            variables=json.dumps(item["variables"], ensure_ascii=False),
            language="zh",
        )
        db.add(template)
    await db.commit()
