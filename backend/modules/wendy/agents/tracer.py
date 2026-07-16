"""Agent 执行追踪器

职责：
  1. 记录 AgentRun（开始/完成/失败）
  2. 缓冲 AgentStep 信息（节点级别）
  3. Run 完成后批量写入 DB + 写 audit_log

设计原则：
  - record_step() 是同步的（O(1) 内存追加），不阻塞节点执行
  - end_run() 是异步的，批量写入所有 steps
  - 不存储全量 state（只存 key 列表），避免 DB 记录过大
"""

import json
import logging
import time
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.wendy.agents.models import AgentRun, AgentStep
from modules.audit.service import log as audit_log

logger = logging.getLogger(__name__)


class AgentTracer:
    """Agent 执行追踪器 — 内存缓冲 + 批量写入"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._steps: list[dict[str, Any]] = []
        self._run_id: int | None = None
        self._trace_id: str = ""
        self._agent_name: str = ""
        self._start_time: float = 0.0

    # ── 生命周期 ────────────────────────────────

    async def start_run(
        self,
        trace_id: str,
        agent_name: str,
        input_data: dict | None = None,
        thread_id: str = "",
    ) -> int:
        """记录 AgentRun 开始

        Args:
            trace_id: 全局追踪 ID
            agent_name: 如 "NoticeAgent"
            input_data: 调用参数快照
            thread_id: LangGraph thread_id（用于 HITL resume）

        Returns:
            run_id: AgentRun 表主键
        """
        self._trace_id = trace_id
        self._agent_name = agent_name
        self._start_time = time.time()
        self._steps = []

        run = AgentRun(
            trace_id=trace_id,
            agent_name=agent_name,
            status="running",
            input_data=json.dumps(input_data, ensure_ascii=False) if input_data else None,
            thread_id=thread_id,
        )
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        self._run_id = run.id
        return run.id

    def record_step(
        self,
        node_name: str,
        input_keys: list[str],
        output_keys: list[str],
        duration_ms: float,
        error: str | None = None,
    ) -> None:
        """记录单节点执行（同步，仅内存追加）"""
        if self._run_id is None:
            return
        self._steps.append({
            "run_id": self._run_id,
            "trace_id": self._trace_id,
            "node_name": node_name,
            "status": "failed" if error else "completed",
            "input_keys": json.dumps(input_keys, ensure_ascii=False),
            "output_keys": json.dumps(output_keys, ensure_ascii=False),
            "duration_ms": int(duration_ms),
            "error": error,
        })

    async def end_run(
        self,
        output_data: dict | None = None,
        error: str | None = None,
    ) -> None:
        """记录 AgentRun 结束 — 批量写入 steps + 更新 run + 写 audit"""
        total_duration = int((time.time() - self._start_time) * 1000)

        try:
            # 1. 批量写入 steps
            if self._steps:
                self.db.add_all([AgentStep(**s) for s in self._steps])

            # 2. 更新 run 记录
            run = await self.db.get(AgentRun, self._run_id)
            if run:
                run.status = "failed" if error else "completed"
                run.output_data = (
                    json.dumps(output_data, ensure_ascii=False)
                    if output_data else None
                )
                run.total_duration_ms = total_duration
                run.error = error
                run.completed_at = datetime.now()

            await self.db.commit()

            # 3. 写 audit_log
            await audit_log(
                self.db,
                self._trace_id[:32],  # user_id 字段用 trace_id 前缀
                "agent.run",
                self._agent_name,
                self._run_id,
                {
                    "status": "failed" if error else "completed",
                    "duration_ms": total_duration,
                    "step_count": len(self._steps),
                },
            )
            await self.db.commit()

        except Exception as e:
            logger.error("Failed to flush tracer data: %s", e)
            # 不抛异常 — 追踪不应该影响主流程
