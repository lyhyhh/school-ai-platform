"""月历服务 — 聚合请假 + 代课数据生成月历"""

from datetime import date, timedelta
from calendar import monthrange
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from modules.wendy.models import Teacher, Leave, Substitute


async def get_calendar(db: AsyncSession, year: int, month: int) -> dict:
    """获取指定年月的月历数据"""
    # 当月天数
    _, days_in_month = monthrange(year, month)
    month_start = date(year, month, 1)
    month_end = date(year, month, days_in_month)

    # 当月请假数据
    leaves_result = await db.execute(
        select(Leave, Teacher.name).join(Teacher, Leave.teacher_id == Teacher.id)
        .where(Leave.start_date <= month_end, Leave.end_date >= month_start)
        .order_by(Leave.start_date)
    )
    leaves_data = []
    leave_teacher_map = {}
    for l, tname in leaves_result.all():
        leaves_data.append({
            "id": l.id,
            "teacher_id": l.teacher_id,
            "teacher_name": tname,
            "start_date": l.start_date.isoformat() if l.start_date else None,
            "end_date": l.end_date.isoformat() if l.end_date else None,
            "reason": l.reason,
            "type": get_leave_type(l.reason),
        })
        leave_teacher_map[l.teacher_id] = tname

    # 当月代课数据
    subs_result = await db.execute(
        select(Substitute, Teacher.name).join(Teacher, Substitute.substitute_teacher_id == Teacher.id, isouter=True)
        .where(Substitute.date >= month_start, Substitute.date <= month_end)
        .order_by(Substitute.date, Substitute.period)
    )
    subs_data = []
    sub_count_map: dict[int, int] = {}  # teacher_id -> 代课节数
    for s, tname in subs_result.all():
        entry = {
            "id": s.id,
            "date": s.date.isoformat() if s.date else None,
            "period": s.period,
            "absent_teacher_id": s.absent_teacher_id,
            "absent_teacher_name": leave_teacher_map.get(s.absent_teacher_id, "未知"),
            "substitute_teacher_id": s.substitute_teacher_id,
            "substitute_teacher_name": tname or "未知",
            "subject": s.subject,
            "class_name": s.class_name,
            "status": s.status,
        }
        subs_data.append(entry)
        if s.substitute_teacher_id:
            sub_count_map[s.substitute_teacher_id] = sub_count_map.get(s.substitute_teacher_id, 0) + 1

    # 教师代课排名
    teachers_result = await db.execute(select(Teacher).where(Teacher.is_active == 1))
    teacher_names = {t.id: t.name for t in teachers_result.scalars().all()}
    sub_ranking = [
        {"teacher_id": tid, "teacher_name": teacher_names.get(tid, "未知"), "count": cnt}
        for tid, cnt in sorted(sub_count_map.items(), key=lambda x: -x[1])
    ]

    # 构建日历天数据
    days = []
    leave_types_count = {"公假": 0, "病假": 0, "事假": 0, "代课": 0}
    for d in range(1, days_in_month + 1):
        current = date(year, month, d)
        day_leaves = [l for l in leaves_data if l["start_date"] <= current.isoformat() <= l["end_date"]]
        day_subs = [s for s in subs_data if s["date"] == current.isoformat()]

        for l in day_leaves:
            t = l["type"]
            if t in leave_types_count:
                leave_types_count[t] += 1
            else:
                leave_types_count[t] = 1
        if day_subs:
            leave_types_count["代课"] += len(day_subs)

        days.append({
            "day": d,
            "is_today": current == date.today(),
            "is_weekend": current.weekday() >= 5,
            "leaves": day_leaves,
            "substitutes": day_subs,
            "has_event": len(day_leaves) > 0 or len(day_subs) > 0,
        })

    teachers_result = await db.execute(select(Teacher).where(Teacher.is_active == 1))
    teachers_list = [{"id": t.id, "name": t.name} for t in teachers_result.scalars().all()]

    return {
        "year": year,
        "month": month,
        "days_in_month": days_in_month,
        "days": days,
        "statistics": {
            "leave_days": leave_types_count,
            "sub_count": len(subs_data),
            "sub_ranking": sub_ranking,
            "absent_teachers": len(set(l["teacher_id"] for l in leaves_data)),
        },
        "teachers": teachers_list,
    }


async def get_weekly_summary(db: AsyncSession) -> dict:
    """获取本周摘要"""
    today = date.today()
    # 本周一
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)

    result = await db.execute(
        select(Substitute, Teacher.name).join(Teacher, Substitute.substitute_teacher_id == Teacher.id, isouter=True)
        .where(Substitute.date >= monday, Substitute.date <= sunday)
        .order_by(Substitute.date, Substitute.period)
    )
    items = []
    sub_set = set()
    for s, tname in result.all():
        items.append({
            "date": s.date.isoformat() if s.date else None,
            "period": s.period,
            "subject": s.subject,
            "class_name": s.class_name,
            "substitute_teacher_name": tname or "未知",
        })
        if s.substitute_teacher_id:
            sub_set.add(s.substitute_teacher_id)

    return {
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "total_subs": len(items),
        "sub_teachers_count": len(sub_set),
        "items": items,
    }


def get_leave_type(reason: str) -> str:
    """根据请假原因返回类型"""
    if "病" in reason:
        return "病假"
    if "事" in reason:
        return "事假"
    if "公" in reason or reason == "公假":
        return "公假"
    return "其他"
