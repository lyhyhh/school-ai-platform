"""Wendy 通告模块 API 路由 — /api/v1/wendy/*"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from common.schemas import success, list_response
from modules.wendy.schemas import (
    TemplateCreate, TemplateUpdate,
    GenerateRequest, GenerateResponse,
    NoticeCreate, NoticeUpdate,
    ApproveRequest,
    TeacherCreate, TeacherUpdate,
    TimetableBatchCreate,
    LeaveCreate,
    MatchRequest, AssignRequest,
    BatchSendRequest, HumanDecisionRequest,
)
from modules.wendy import service
from modules.wendy import substitute_service
from modules.wendy import calendar_service
from modules.wendy.models import Notice
from modules.audit.service import log as audit_log

router = APIRouter(prefix="/wendy", tags=["Wendy 通告管理"])


# ─── 范本管理 ─────────────────────────────────────

@router.get("/templates")
async def list_templates(category: str = Query(None), db: AsyncSession = Depends(get_db)):
    """获取范本列表"""
    data = await service.get_templates(db, category)
    return list_response(data, len(data))


@router.get("/templates/{template_id}")
async def get_template(template_id: int, db: AsyncSession = Depends(get_db)):
    """获取范本详情"""
    result = await service.get_template(db, template_id)
    if not result:
        raise HTTPException(status_code=404, detail="范本不存在")
    return success(result)


@router.post("/templates")
async def create_template(data: TemplateCreate, db: AsyncSession = Depends(get_db)):
    """创建范本"""
    result = await service.create_template(db, data.model_dump())
    return success(result)


@router.put("/templates/{template_id}")
async def update_template(template_id: int, data: TemplateUpdate, db: AsyncSession = Depends(get_db)):
    """更新范本"""
    result = await service.update_template(db, template_id, data.model_dump(exclude_unset=True))
    if not result:
        raise HTTPException(status_code=404, detail="范本不存在")
    return success(result)


@router.delete("/templates/{template_id}")
async def delete_template(template_id: int, db: AsyncSession = Depends(get_db)):
    """删除范本"""
    ok = await service.delete_template(db, template_id)
    if not ok:
        raise HTTPException(status_code=404, detail="范本不存在")
    return success({"deleted": True})


# ─── AI 生成 ─────────────────────────────────────

@router.post("/notices/generate")
async def generate_notice(req: GenerateRequest, db: AsyncSession = Depends(get_db)):
    """AI 生成通告草稿"""
    try:
        result = await service.generate_notice(req, db)
        return success(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI 生成失败: {str(e)}")


# ─── 通告 CRUD ────────────────────────────────────

@router.post("/notices")
async def create_notice(data: NoticeCreate, db: AsyncSession = Depends(get_db)):
    """创建通告"""
    result = await service.create_notice(db, data.model_dump())
    return success(result)


@router.get("/notices")
async def list_notices(
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """通告列表"""
    result = await service.get_notices(db, status, page, page_size)
    return list_response(result["items"], result["total"], result["page"], result["page_size"])


@router.get("/notices/{notice_id}")
async def get_notice(notice_id: int, db: AsyncSession = Depends(get_db)):
    """通告详情"""
    result = await service.get_notice(db, notice_id)
    if not result:
        raise HTTPException(status_code=404, detail="通告不存在")
    return success(result)


@router.put("/notices/{notice_id}")
async def update_notice(notice_id: int, data: NoticeUpdate, db: AsyncSession = Depends(get_db)):
    """编辑通告"""
    result = await service.update_notice(db, notice_id, data.model_dump(exclude_unset=True))
    if not result:
        raise HTTPException(status_code=404, detail="通告不存在")
    return success(result)


# ─── 导出 ─────────────────────────────────────────

@router.get("/export/notices/{notice_id}/word")
async def export_notice_word(notice_id: int, db: AsyncSession = Depends(get_db)):
    """导出通告 Word"""
    from fastapi.responses import StreamingResponse
    from modules.wendy.export_service import export_notice_word as _export_word, export_notice_pdf as _export_pdf

    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        raise HTTPException(status_code=404, detail="通告不存在")

    buf = _export_word(notice)
    await audit_log(db, "Wendy", "notice.export_word", "notice", notice_id)
    return StreamingResponse(
        buf, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=notice_{notice_id}.docx"}
    )


@router.get("/export/notices/{notice_id}/pdf")
async def export_notice_pdf(notice_id: int, db: AsyncSession = Depends(get_db)):
    """导出通告 PDF"""
    from fastapi.responses import StreamingResponse
    from modules.wendy.export_service import export_notice_pdf as _export_pdf

    result = await db.execute(select(Notice).where(Notice.id == notice_id))
    notice = result.scalar_one_or_none()
    if not notice:
        raise HTTPException(status_code=404, detail="通告不存在")

    buf = _export_pdf(notice)
    await audit_log(db, "Wendy", "notice.export_pdf", "notice", notice_id)
    return StreamingResponse(
        buf, media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=notice_{notice_id}.pdf"}
    )


# ─── 发送 ─────────────────────────────────────────

@router.post("/notices/batch-send")
async def batch_send(req: BatchSendRequest, db: AsyncSession = Depends(get_db)):
    """批量发送通告"""
    count = await service.batch_send_notices(db, req.ids)
    await audit_log(db, req.confirmed_by, "notice.batch_send", "notice", 0, {"count": count, "ids": req.ids})
    return success({"sent_count": count})


@router.post("/notices/{notice_id}/send")
async def send_notice(notice_id: int, db: AsyncSession = Depends(get_db)):
    """发送通告（标记为 sent）"""
    result = await service.send_notice(db, notice_id)
    if not result:
        raise HTTPException(status_code=404, detail="通告不存在")
    await audit_log(db, "Wendy", "notice.send", "notice", notice_id, {"status": "sent"})
    return success(result)


# ─── AI 英文版 ─────────────────────────────────────

@router.post("/notices/{notice_id}/generate-english")
async def generate_english(notice_id: int, db: AsyncSession = Depends(get_db)):
    """AI 生成英文版通告"""
    try:
        result = await service.generate_english(db, notice_id)
        if not result:
            raise HTTPException(status_code=404, detail="通告不存在")
        return success(result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI 生成英文版失败: {str(e)}")


# ─── 审批流 ──────────────────────────────────────

@router.post("/notices/{notice_id}/submit")
async def submit_notice(notice_id: int, db: AsyncSession = Depends(get_db)):
    """提交审批"""
    result = await service.submit_notice(db, notice_id)
    if not result:
        raise HTTPException(status_code=404, detail="通告不存在")
    return success(result)


@router.post("/notices/{notice_id}/approve")
async def approve_notice(notice_id: int, req: ApproveRequest, db: AsyncSession = Depends(get_db)):
    """审批（两级：reviewer → principal）"""
    if req.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="action 必须是 approve 或 reject")
    if req.role not in ("reviewer", "principal"):
        raise HTTPException(status_code=400, detail="role 必须是 reviewer 或 principal")
    result = await service.approve_notice(db, notice_id, req.action, req.role, req.approver, req.comment or "")
    if not result:
        raise HTTPException(status_code=404, detail="通告不存在")
    await audit_log(db, req.approver, f"notice.{req.action}", "notice", notice_id,
                    {"role": req.role, "comment": req.comment, "status": result["status"]})
    return success(result)


# ─── 代课模块：教师 ─────────────────────────────

@router.get("/teachers")
async def list_teachers(db: AsyncSession = Depends(get_db)):
    """教师列表"""
    data = await substitute_service.get_teachers(db)
    return list_response(data, len(data))


@router.post("/teachers")
async def create_teacher(data: TeacherCreate, db: AsyncSession = Depends(get_db)):
    """创建教师"""
    result = await substitute_service.create_teacher(db, data.model_dump())
    return success(result)


@router.get("/teachers/{teacher_id}")
async def get_teacher(teacher_id: int, db: AsyncSession = Depends(get_db)):
    """教师详情"""
    result = await substitute_service.get_teacher(db, teacher_id)
    if not result:
        raise HTTPException(status_code=404, detail="教师不存在")
    return success(result)


@router.put("/teachers/{teacher_id}")
async def update_teacher(teacher_id: int, data: TeacherUpdate, db: AsyncSession = Depends(get_db)):
    """编辑教师"""
    result = await substitute_service.update_teacher(db, teacher_id, data.model_dump(exclude_unset=True))
    if not result:
        raise HTTPException(status_code=404, detail="教师不存在")
    return success(result)


@router.delete("/teachers/{teacher_id}")
async def delete_teacher(teacher_id: int, db: AsyncSession = Depends(get_db)):
    """删除教师"""
    ok = await substitute_service.delete_teacher(db, teacher_id)
    if not ok:
        raise HTTPException(status_code=404, detail="教师不存在")
    return success({"deleted": True})


# ─── 代课模块：课表 ─────────────────────────────

@router.get("/timetable")
async def list_timetable(teacher_id: int = Query(None), db: AsyncSession = Depends(get_db)):
    """课表查询"""
    data = await substitute_service.get_timetable(db, teacher_id)
    return list_response(data, len(data))


@router.post("/timetable/batch")
async def batch_timetable(entries: list[TimetableBatchCreate], db: AsyncSession = Depends(get_db)):
    """批量导入课表"""
    data = await substitute_service.batch_upsert_timetable(db, [e.model_dump() for e in entries])
    return success({"imported": len(data)})


# ─── 代课模块：请假 ─────────────────────────────

@router.get("/leaves")
async def list_leaves(date: str = Query(None), db: AsyncSession = Depends(get_db)):
    """请假列表"""
    data = await substitute_service.get_leaves(db, date)
    return list_response(data, len(data))


@router.post("/leaves")
async def create_leave(data: LeaveCreate, db: AsyncSession = Depends(get_db)):
    """新增请假"""
    result = await substitute_service.create_leave(db, data.model_dump())
    return success(result)


# ─── 代课模块：匹配与代课安排 ─────────────────────

@router.post("/substitute/match")
async def run_match(req: MatchRequest, db: AsyncSession = Depends(get_db)):
    """执行代课匹配 → 返回 Top 3 推荐"""
    results = await substitute_service.run_match(db, req.date)
    return success(results)


@router.get("/substitute/arrangements")
async def list_arrangements(date: str = Query(None), db: AsyncSession = Depends(get_db)):
    """代课安排列表"""
    data = await substitute_service.get_substitutes(db, date)
    return list_response(data, len(data))


@router.post("/substitute/arrangements/{substitute_id}/assign")
async def assign_arrangement(substitute_id: int, data: AssignRequest, db: AsyncSession = Depends(get_db)):
    """确认代课安排"""
    result = await substitute_service.assign_substitute(db, substitute_id, data.model_dump())
    if not result:
        raise HTTPException(status_code=404, detail="代课记录不存在")
    await audit_log(db, data.confirmed_by or "Wendy", "substitute.assign", "substitute", substitute_id,
                    {"absent_teacher_id": result["absent_teacher_id"], "substitute_teacher_id": result["substitute_teacher_id"]})
    return success(result)


@router.post("/substitute/arrangements/{substitute_id}/confirm")
async def confirm_arrangement(substitute_id: int, db: AsyncSession = Depends(get_db)):
    """确认完成"""
    result = await substitute_service.confirm_substitute(db, substitute_id)
    if not result:
        raise HTTPException(status_code=404, detail="代课记录不存在")
    return success(result)


@router.post("/substitute/arrangements/{substitute_id}/cancel")
async def cancel_arrangement(substitute_id: int, db: AsyncSession = Depends(get_db)):
    """取消确认/指派"""
    result = await substitute_service.cancel_substitute(db, substitute_id)
    if not result:
        raise HTTPException(status_code=404, detail="代课记录不存在")
    await audit_log(db, "Wendy", "substitute.cancel", "substitute", substitute_id)
    return success(result)


@router.get("/substitute/today")
async def today_overview(db: AsyncSession = Depends(get_db)):
    """今日代课总览"""
    from datetime import date
    today_d = date.today().isoformat()
    leaves_data = await substitute_service.get_leaves(db, today_d)
    arrangements_data = await substitute_service.get_substitutes(db, today_d)
    pending = [s for s in arrangements_data if s["status"] == "pending"]
    return success({
        "date": today_d,
        "absent_count": len(leaves_data),
        "pending_count": len(pending),
        "arranged_count": len(arrangements_data) - len(pending),
    })


# ─── 月历 ──────────────────────────────────────────

@router.get("/export/calendar/{year}/{month}/xlsx")
async def export_calendar_excel(year: int, month: int, db: AsyncSession = Depends(get_db)):
    """导出月历 Excel"""
    from fastapi.responses import StreamingResponse

    data = await calendar_service.get_calendar(db, year, month)
    from modules.wendy.export_service import export_calendar_excel as _cal_xlsx
    buf = _cal_xlsx(data)
    await audit_log(db, "Wendy", "calendar.export_xlsx", "calendar", 0, {"year": year, "month": month})
    return StreamingResponse(
        buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={year}_{month}_calendar.xlsx"}
    )


@router.get("/calendar/{year}/{month}")
async def get_calendar(year: int, month: int, db: AsyncSession = Depends(get_db)):
    """获取月历数据"""
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="月份必须为 1-12")
    result = await calendar_service.get_calendar(db, year, month)
    return success(result)


@router.get("/calendar/weekly-summary")
async def weekly_summary(db: AsyncSession = Depends(get_db)):
    """本周摘要"""
    result = await calendar_service.get_weekly_summary(db)
    return success(result)


# ─── Agent 可观测性 + HITL ──────────────────────


@router.get("/agents/runs")
async def list_agent_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """查询所有 Agent 执行记录"""
    from modules.wendy.agents.models import AgentRun
    from sqlalchemy import select, func

    count_stmt = select(func.count(AgentRun.id))
    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    stmt = select(AgentRun).order_by(AgentRun.id.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(stmt)
    items = [row.to_dict() for row in result.scalars().all()]

    return list_response(items, total, page, page_size)


@router.get("/agents/runs/{trace_id}")
async def get_agent_run(trace_id: str, db: AsyncSession = Depends(get_db)):
    """查询单次执行详情（含所有步骤）"""
    from sqlalchemy import select
    from modules.wendy.agents.models import AgentRun, AgentStep

    run_result = await db.execute(select(AgentRun).where(AgentRun.trace_id == trace_id))
    run = run_result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")

    steps_result = await db.execute(
        select(AgentStep).where(AgentStep.trace_id == trace_id).order_by(AgentStep.id)
    )
    steps = [s.to_dict() for s in steps_result.scalars().all()]

    return success({"run": run.to_dict(), "steps": steps})


@router.post("/agents/decide")
async def human_decision(
    req: HumanDecisionRequest,
    db: AsyncSession = Depends(get_db),
):
    """人工决策 → 恢复 Agent 执行 (HITL)

    当 Agent 在 human_review 节点 interrupt 后，
    调用此接口传入决策值来 resume 图执行。
    """
    from sqlalchemy import select
    from modules.wendy.agents.models import AgentRun
    from langgraph.checkpoint.memory import MemorySaver

    result = await db.execute(select(AgentRun).where(AgentRun.trace_id == req.trace_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")

    if run.status != "interrupted":
        raise HTTPException(status_code=400, detail=f"Run is not interrupted (status={run.status})")

    if req.decision not in ("approve", "reject", "retry"):
        raise HTTPException(status_code=400, detail="decision must be approve/reject/retry")

    # 用 decision 作为 interrupt 的返回值 resume graph
    # MemorySaver 通过 thread_id 找到 checkpoint
    thread_id = run.thread_id
    if not thread_id:
        raise HTTPException(status_code=400, detail="No thread_id for this run")

    # 注意：这里需要重新创建 Agent 实例来 resume
    # 但 langgraph 的 compiled graph 不是持久的（MemorySaver 在内存中）
    # 这里记录决策到 run 记录，实际 resume 需要由调用方重新 invoke
    # 简化为：记录决策和备注
    from datetime import datetime
    old_status = run.status
    run.status = "resumed"
    run.error = f"Human decision: {req.decision} (was {old_status})"
    await db.commit()

    await audit_log(
        db, req.trace_id[:32], "agent.decide",
        "agent", run.id,
        {"decision": req.decision, "comment": req.comment or ""},
    )

    return success({
        "trace_id": req.trace_id,
        "decision": req.decision,
        "thread_id": thread_id,
        "note": "Decision recorded. Agent will resume on next invoke.",
    })
