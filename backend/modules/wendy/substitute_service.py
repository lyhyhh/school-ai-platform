"""代课模块业务逻辑 — 教师/课表/请假/代课 CRUD + 匹配"""

import json
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from modules.wendy.models import Teacher, Timetable, Leave, Substitute
from modules.wendy.matching_engine import match_for_date


# ─── 教师 CRUD ─────────────────────────────────

async def get_teachers(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(Teacher).where(Teacher.is_active == 1).order_by(Teacher.name))
    return [t.to_dict() for t in result.scalars().all()]


async def get_teacher(db: AsyncSession, teacher_id: int) -> dict | None:
    result = await db.execute(select(Teacher).where(Teacher.id == teacher_id))
    t = result.scalar_one_or_none()
    return t.to_dict() if t else None


async def create_teacher(db: AsyncSession, data: dict) -> dict:
    subjects = data.get("subjects", [])
    teacher = Teacher(
        name=data["name"],
        email=data.get("email"),
        subjects=json.dumps(subjects, ensure_ascii=False),
        periods_per_week=data.get("periods_per_week", 0),
        priority=data.get("priority", 0),
        note=data.get("note"),
    )
    db.add(teacher)
    await db.commit()
    await db.refresh(teacher)
    return teacher.to_dict()


async def update_teacher(db: AsyncSession, teacher_id: int, data: dict) -> dict | None:
    result = await db.execute(select(Teacher).where(Teacher.id == teacher_id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        return None
    for key in ("name", "email", "periods_per_week", "priority", "note"):
        if key in data:
            setattr(teacher, key, data[key])
    if "subjects" in data:
        teacher.subjects = json.dumps(data["subjects"], ensure_ascii=False)
    teacher.updated_at = datetime.now()
    await db.commit()
    await db.refresh(teacher)
    return teacher.to_dict()


async def delete_teacher(db: AsyncSession, teacher_id: int) -> bool:
    result = await db.execute(select(Teacher).where(Teacher.id == teacher_id))
    teacher = result.scalar_one_or_none()
    if not teacher:
        return False
    teacher.is_active = 0
    await db.commit()
    return True


# ─── 课表 CRUD ─────────────────────────────────

async def get_timetable(db: AsyncSession, teacher_id: int | None = None) -> list[dict]:
    stmt = select(Timetable).order_by(Timetable.day_of_week, Timetable.period)
    if teacher_id:
        stmt = stmt.where(Timetable.teacher_id == teacher_id)
    result = await db.execute(stmt)
    return [t.to_dict() for t in result.scalars().all()]


async def batch_upsert_timetable(db: AsyncSession, entries: list[dict]) -> list[dict]:
    """批量导入课表（先删后插）"""
    if not entries:
        return []
    teacher_id = entries[0].get("teacher_id")
    if teacher_id:
        await db.execute(Timetable.__table__.delete().where(Timetable.teacher_id == teacher_id))

    results = []
    for entry in entries:
        tt = Timetable(
            teacher_id=entry["teacher_id"],
            day_of_week=entry["day_of_week"],
            period=entry["period"],
            class_name=entry["class_name"],
            subject=entry["subject"],
        )
        db.add(tt)
        results.append(tt)
    await db.commit()
    for tt in results:
        await db.refresh(tt)
    return [t.to_dict() for t in results]


# ─── 请假 CRUD ─────────────────────────────────

async def get_leaves(db: AsyncSession, date: str | None = None) -> list[dict]:
    stmt = select(Leave).order_by(Leave.start_date.desc())
    if date:
        stmt = stmt.where(Leave.start_date <= date, Leave.end_date >= date)
    result = await db.execute(stmt)
    return [l.to_dict() for l in result.scalars().all()]


async def create_leave(db: AsyncSession, data: dict) -> dict:
    leave = Leave(
        teacher_id=data["teacher_id"],
        start_date=data["start_date"],
        end_date=data["end_date"],
        reason=data.get("reason", "公假"),
        status=data.get("status", "approved"),
    )
    db.add(leave)
    await db.commit()
    await db.refresh(leave)
    return leave.to_dict()


# ─── 代课 CRUD ─────────────────────────────────

async def get_substitutes(db: AsyncSession, date: str | None = None) -> list[dict]:
    stmt = select(Substitute).order_by(Substitute.date.desc(), Substitute.period)
    if date:
        stmt = stmt.where(Substitute.date == date)
    result = await db.execute(stmt)
    return [s.to_dict() for s in result.scalars().all()]


async def assign_substitute(db: AsyncSession, substitute_id: int, data: dict) -> dict | None:
    """确认代课安排"""
    result = await db.execute(select(Substitute).where(Substitute.id == substitute_id))
    sub = result.scalar_one_or_none()
    if not sub:
        return None
    sub.substitute_teacher_id = data["substitute_teacher_id"]
    sub.status = "assigned"
    sub.confirmed_by = data.get("confirmed_by", "Wendy")
    sub.manual_reason = data.get("manual_reason")
    sub.updated_at = datetime.now()
    await db.commit()
    await db.refresh(sub)
    return sub.to_dict()


async def confirm_substitute(db: AsyncSession, substitute_id: int) -> dict | None:
    """确认完成"""
    result = await db.execute(select(Substitute).where(Substitute.id == substitute_id))
    sub = result.scalar_one_or_none()
    if not sub:
        return None
    sub.status = "confirmed"
    sub.updated_at = datetime.now()
    await db.commit()
    await db.refresh(sub)
    return sub.to_dict()


async def cancel_substitute(db: AsyncSession, substitute_id: int, reason: str = "") -> dict | None:
    """取消确认/指派，恢复到待处理状态"""
    result = await db.execute(select(Substitute).where(Substitute.id == substitute_id))
    sub = result.scalar_one_or_none()
    if not sub:
        return None
    sub.status = "pending"
    sub.substitute_teacher_id = None
    sub.confirmed_by = None
    sub.manual_reason = reason or "已取消"
    sub.updated_at = datetime.now()
    await db.commit()
    await db.refresh(sub)
    return sub.to_dict()


# ─── 匹配引擎 ─────────────────────────────────

async def run_match(db: AsyncSession, date_str: str) -> list[dict]:
    """运行匹配，并自动创建 Substitute 记录"""
    results = await match_for_date(db, date_str)

    # 清除已有待处理记录，为每个匹配结果创建新的待处理记录
    for r in results:
        # 删除尚未确认的旧记录（pending/assigned），保留已确认的
        existing = await db.execute(
            select(Substitute).where(
                Substitute.date == date_str,
                Substitute.period == r["period"],
                Substitute.absent_teacher_id == r["absent_teacher_id"],
            )
        )
        old = existing.scalar_one_or_none()
        if old:
            if old.status in ("confirmed", "completed", "cancelled"):
                continue  # 已确认的不动
            await db.delete(old)  # 删除旧记录，重新创建

        sub = Substitute(
            date=datetime.strptime(date_str, "%Y-%m-%d").date(),
            period=r["period"],
            absent_teacher_id=r["absent_teacher_id"],
            subject=r["subject"],
            class_name=r["class_name"],
            status="pending",
        )
        db.add(sub)

    await db.commit()
    return results


# ─── 种子数据 ─────────────────────────────────

SEED_TEACHERS = [
    {"name": "張國強", "subjects": ["数学", "附加数学"], "periods_per_week": 15},
    {"name": "李小敏", "subjects": ["数学", "科学"], "periods_per_week": 16},
    {"name": "王佩琪", "subjects": ["英文", "英国文学"], "periods_per_week": 12},
    {"name": "陳秀雯", "subjects": ["中文", "中国历史", "普通话"], "periods_per_week": 14},
    {"name": "趙志剛", "subjects": ["物理", "科学"], "periods_per_week": 13},
    {"name": "黃美玲", "subjects": ["化学", "生物", "科学"], "periods_per_week": 14},
    {"name": "劉偉明", "subjects": ["体育"], "periods_per_week": 18},
    {"name": "何淑儀", "subjects": ["音乐"], "periods_per_week": 16},
]

SEED_TIMETABLE = [
    # 張國強 (id=1) - 周三 1,3节
    {"teacher_name": "張國強", "day_of_week": 3, "period": 1, "class_name": "S3A", "subject": "数学"},
    {"teacher_name": "張國強", "day_of_week": 3, "period": 3, "class_name": "S2B", "subject": "附加数学"},
    {"teacher_name": "張國強", "day_of_week": 4, "period": 2, "class_name": "S3A", "subject": "数学"},
    {"teacher_name": "張國強", "day_of_week": 4, "period": 5, "class_name": "S2B", "subject": "物理"},
    # 李小敏 (id=2) - 周三 1,2节
    {"teacher_name": "李小敏", "day_of_week": 3, "period": 1, "class_name": "S3B", "subject": "科学"},
    {"teacher_name": "李小敏", "day_of_week": 3, "period": 2, "class_name": "S3A", "subject": "数学"},
    {"teacher_name": "李小敏", "day_of_week": 4, "period": 3, "class_name": "S3B", "subject": "科学"},
    {"teacher_name": "李小敏", "day_of_week": 4, "period": 4, "class_name": "S2A", "subject": "数学"},
    # 王佩琪 (id=3) - 周三 1,4节
    {"teacher_name": "王佩琪", "day_of_week": 3, "period": 1, "class_name": "S1A", "subject": "英文"},
    {"teacher_name": "王佩琪", "day_of_week": 3, "period": 4, "class_name": "S2A", "subject": "英国文学"},
    {"teacher_name": "王佩琪", "day_of_week": 4, "period": 1, "class_name": "S1A", "subject": "英文"},
    {"teacher_name": "王佩琪", "day_of_week": 4, "period": 6, "class_name": "S2C", "subject": "英国文学"},
    # 陳秀雯 (id=4)
    {"teacher_name": "陳秀雯", "day_of_week": 3, "period": 2, "class_name": "S1A", "subject": "中文"},
    {"teacher_name": "陳秀雯", "day_of_week": 4, "period": 3, "class_name": "S2B", "subject": "中国历史"},
    # 趙志剛 (id=5)
    {"teacher_name": "趙志剛", "day_of_week": 3, "period": 5, "class_name": "S3A", "subject": "物理"},
    {"teacher_name": "趙志剛", "day_of_week": 4, "period": 2, "class_name": "S3B", "subject": "科学"},
    # 黃美玲 (id=6)
    {"teacher_name": "黃美玲", "day_of_week": 3, "period": 6, "class_name": "S3A", "subject": "化学"},
    {"teacher_name": "黃美玲", "day_of_week": 4, "period": 1, "class_name": "S2B", "subject": "生物"},
    # 劉偉明 (id=7)
    {"teacher_name": "劉偉明", "day_of_week": 3, "period": 4, "class_name": "S1A", "subject": "体育"},
    {"teacher_name": "劉偉明", "day_of_week": 4, "period": 5, "class_name": "S3A", "subject": "体育"},
    # 何淑儀 (id=8)
    {"teacher_name": "何淑儀", "day_of_week": 3, "period": 5, "class_name": "S2A", "subject": "音乐"},
    {"teacher_name": "何淑儀", "day_of_week": 4, "period": 6, "class_name": "S1B", "subject": "音乐"},
    # ── 周一 (1) ──
    {"teacher_name": "張國強", "day_of_week": 1, "period": 2, "class_name": "S2A", "subject": "数学"},
    {"teacher_name": "李小敏", "day_of_week": 1, "period": 3, "class_name": "S1B", "subject": "科学"},
    {"teacher_name": "王佩琪", "day_of_week": 1, "period": 5, "class_name": "S3B", "subject": "英文"},
    {"teacher_name": "陳秀雯", "day_of_week": 1, "period": 1, "class_name": "S2A", "subject": "中文"},
    {"teacher_name": "趙志剛", "day_of_week": 1, "period": 4, "class_name": "S1A", "subject": "物理"},
    {"teacher_name": "黃美玲", "day_of_week": 1, "period": 6, "class_name": "S3B", "subject": "化学"},
    # ── 周二 (2) ──
    {"teacher_name": "張國強", "day_of_week": 2, "period": 4, "class_name": "S1B", "subject": "数学"},
    {"teacher_name": "李小敏", "day_of_week": 2, "period": 1, "class_name": "S2B", "subject": "数学"},
    {"teacher_name": "王佩琪", "day_of_week": 2, "period": 3, "class_name": "S3A", "subject": "英国文学"},
    {"teacher_name": "陳秀雯", "day_of_week": 2, "period": 5, "class_name": "S1B", "subject": "普通话"},
    {"teacher_name": "趙志剛", "day_of_week": 2, "period": 6, "class_name": "S2A", "subject": "科学"},
    {"teacher_name": "劉偉明", "day_of_week": 2, "period": 2, "class_name": "S3B", "subject": "体育"},
    # ── 周五 (5) ──
    {"teacher_name": "張國強", "day_of_week": 5, "period": 3, "class_name": "S2B", "subject": "附加数学"},
    {"teacher_name": "李小敏", "day_of_week": 5, "period": 2, "class_name": "S3A", "subject": "数学"},
    {"teacher_name": "王佩琪", "day_of_week": 5, "period": 1, "class_name": "S2C", "subject": "英文"},
    {"teacher_name": "陳秀雯", "day_of_week": 5, "period": 4, "class_name": "S3A", "subject": "中国历史"},
    {"teacher_name": "黃美玲", "day_of_week": 5, "period": 5, "class_name": "S1A", "subject": "生物"},
    {"teacher_name": "何淑儀", "day_of_week": 5, "period": 6, "class_name": "S2A", "subject": "音乐"},
]


async def seed_substitute_data(db: AsyncSession):
    """预置教师/课表/请假数据"""
    from sqlalchemy import func
    result = await db.execute(select(func.count(Teacher.id)))
    if result.scalar() > 0:
        return

    # 创建教师
    name_id_map = {}
    for item in SEED_TEACHERS:
        t = Teacher(
            name=item["name"],
            subjects=json.dumps(item["subjects"], ensure_ascii=False),
            periods_per_week=item["periods_per_week"],
        )
        db.add(t)
        await db.flush()
        name_id_map[item["name"]] = t.id

    # 创建课表
    for item in SEED_TIMETABLE:
        tid = name_id_map.get(item["teacher_name"])
        if tid:
            tt = Timetable(
                teacher_id=tid,
                day_of_week=item["day_of_week"],
                period=item["period"],
                class_name=item["class_name"],
                subject=item["subject"],
            )
            db.add(tt)

    # 创建请假（张老师今天请假）
    from datetime import date, timedelta
    today = date.today()
    leave = Leave(
        teacher_id=name_id_map["張國強"],
        start_date=today,
        end_date=today,
        reason="公假",
    )
    db.add(leave)

    await db.commit()
