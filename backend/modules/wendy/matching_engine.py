"""代课匹配引擎 — 确定性规则引擎（非 LLM）

相同输入 + 相同规则版本 → 相同输出，结果可解释可审计。
"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from modules.wendy.models import Teacher, Timetable, Leave, Substitute

# 权重配置（可配置化）
WEIGHTS = {
    "subject_match": 30,     # 科目匹配度
    "workload": 25,          # 近30日代课均衡
    "teaching_load": 20,     # 教担均衡
    "continuity": 15,        # 连续性加分
    "manual_bonus": 10,      # 人工优先/回避标记
}

# 科目关联映射
RELATED_SUBJECTS = {
    "数学": ["附加数学", "物理", "科学"],
    "英文": ["英国文学"],
    "中文": ["中国历史", "中国文学", "普通话"],
    "物理": ["数学", "科学", "化学"],
    "化学": ["生物", "科学", "物理"],
    "生物": ["化学", "科学"],
}


def get_related_subjects(subject: str) -> list[str]:
    """获取关联科目"""
    return RELATED_SUBJECTS.get(subject, [])


async def match_for_date(db: AsyncSession, date_str: str) -> list[dict]:
    """为指定日期执行代课匹配，返回所有缺勤课节的匹配结果"""
    from datetime import datetime
    target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    day_of_week = target_date.isoweekday()  # 1=周一...7=周日

    if day_of_week > 5:
        return []  # 周末不上课

    # 1. 获取当天请假教师
    leaves_result = await db.execute(
        select(Leave).where(
            Leave.start_date <= target_date,
            Leave.end_date >= target_date,
            Leave.status == "approved",
        )
    )
    leaves = leaves_result.scalars().all()
    absent_teacher_ids = [l.teacher_id for l in leaves]

    if not absent_teacher_ids:
        return []

    # 2. 获取这些教师当天的课节
    timetable_result = await db.execute(
        select(Timetable).where(
            Timetable.teacher_id.in_(absent_teacher_ids),
            Timetable.day_of_week == day_of_week,
        ).order_by(Timetable.period)
    )
    absent_lessons = timetable_result.scalars().all()

    if not absent_lessons:
        return []

    # 3. 获取所有活跃教师
    teachers_result = await db.execute(
        select(Teacher).where(Teacher.is_active == 1)
    )
    all_teachers = {t.id: t for t in teachers_result.scalars().all()}

    # 4. 当天请假教师 ID 集合（谁不能代课）
    leave_tids = set(absent_teacher_ids)

    # 5. 获取当天所有课表（用以排除有课教师）
    all_timetable_result = await db.execute(
        select(Timetable).where(Timetable.day_of_week == day_of_week)
    )
    busy_periods: dict[int, set[int]] = {}  # teacher_id -> set of periods
    for tt in all_timetable_result.scalars().all():
        if tt.teacher_id not in busy_periods:
            busy_periods[tt.teacher_id] = set()
        busy_periods[tt.teacher_id].add(tt.period)

    # 6. 近30天代课统计
    from datetime import timedelta
    thirty_days_ago = target_date - timedelta(days=30)
    sub_count_result = await db.execute(
        select(Substitute.substitute_teacher_id, func.count(Substitute.id).label("cnt"))
        .where(Substitute.date >= thirty_days_ago, Substitute.date < target_date)
        .group_by(Substitute.substitute_teacher_id)
    )
    sub_counts: dict[int, int] = {row[0]: row[1] for row in sub_count_result}

    results = []
    for lesson in absent_lessons:
        candidates = []

        for tid, teacher in all_teachers.items():
            # 排除规则（一票否决）
            if tid == lesson.teacher_id:  # 缺勤教师本人
                continue
            if tid in leave_tids:  # 当天也请假的
                continue
            if tid in busy_periods and lesson.period in busy_periods[tid]:  # 有课
                continue

            teacher_subjects = json.loads(teacher.subjects) if isinstance(teacher.subjects, str) else (teacher.subjects or [])

            # 评分
            detail = {}
            score = 0.0

            # 科目匹配度 (30分)
            if lesson.subject in teacher_subjects:
                detail["subject_match"] = 30
            elif any(rs in teacher_subjects for rs in get_related_subjects(lesson.subject)):
                detail["subject_match"] = 15
            else:
                detail["subject_match"] = 0
            score += detail["subject_match"]

            # 近30日代课均衡 (25分)
            cnt = sub_counts.get(tid, 0)
            wl_score = max(0, 25 - cnt * 5)
            detail["workload"] = wl_score
            detail["month_sub_count"] = cnt
            score += wl_score

            # 教担均衡 (20分)
            tl_score = max(0, 20 - max(0, teacher.periods_per_week - 10) * 2)
            detail["teaching_load"] = tl_score
            detail["teaching_load_value"] = teacher.periods_per_week
            score += tl_score

            # 连续性加分 (15分) — 曾为该班代课过
            continuity_result = 0
            if False:  # 简化版先不做历史追踪
                continuity_result = 15
            detail["continuity"] = continuity_result
            score += continuity_result

            # 人工标记 (10分)
            manual = min(10, max(-10, teacher.priority))
            detail["manual_bonus"] = manual
            score += manual

            # 空堂标记
            detail["is_free"] = True

            candidates.append({
                "teacher_id": tid,
                "teacher_name": teacher.name,
                "score": round(score, 1),
                "details": detail,
                "reason": build_reason(lesson, teacher, detail),
            })

        # 排序：分数降序，同分按代课次数升序，再按教担升序
        candidates.sort(key=lambda c: (-c["score"], c["details"].get("month_sub_count", 0), c["details"].get("teaching_load_value", 0)))

        results.append({
            "period": lesson.period,
            "period_label": f"第{lesson.period}节",
            "subject": lesson.subject,
            "class_name": lesson.class_name,
            "absent_teacher": all_teachers[lesson.teacher_id].name if lesson.teacher_id in all_teachers else "未知",
            "absent_teacher_id": lesson.teacher_id,
            "candidates": candidates[:3],  # Top 3
        })

    return results


def build_reason(lesson, teacher: Teacher, detail: dict) -> str:
    """生成匹配理由"""
    parts = []
    if detail.get("subject_match", 0) >= 30:
        parts.append("同科目")
    elif detail.get("subject_match", 0) >= 15:
        parts.append("相关科目")
    if detail.get("is_free"):
        parts.append("空堂")
    if detail.get("manual_bonust", 0) > 0:
        parts.append("优先标记")
    if detail.get("month_sub_count", 0) == 0:
        parts.append("本月未代课")
    return "+".join(parts)


import json
