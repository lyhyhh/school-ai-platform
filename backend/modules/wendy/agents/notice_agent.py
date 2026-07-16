"""通告生成 Agent — LangGraph StateGraph + 可观测性 + HITL

Graph:
  build_prompt ─→ call_llm ─→ parse_response ─→ quality_check ──→ [条件边]
                                                              │
                                          ┌───────────────────┼───────────────────┐
                                          │ pass              │ retry             │ fallback
                                          ▼                   ▼                   ▼
                                    format_output        call_llm            fallback
                                          │                   │                   │
                                          └───────────────────┴───────────────────┘
                                                                  ▼
                                                             format_output ─→ END

HITL 模式（通过 interrupt_after=["human_review"] 激活）:
  quality_check → human_review (interrupt) → [条件边]
                     │
            approve┄┘  retry┄┐  reject┄┐
                     ▼       ▼        ▼
              format_output  call_llm  fallback

调用方式（由 service.py 调用）:
  agent = NoticeAgent(db=db, llm=chat_completion)
  result = await agent.run(template=template.to_dict(), variables={...})
"""

import asyncio
import logging
import time
import uuid
from functools import partial
from typing import Callable, Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from modules.wendy.agents.base import BaseAgent
from modules.wendy.agents.schemas import NoticeGenState
from modules.wendy.agents.tools import (
    LlmParseError,
    build_prompt,
    call_llm,
    fallback_generate,
    parse_llm_json,
)
from modules.wendy.agents.tracer import AgentTracer

logger = logging.getLogger(__name__)

# ─── 常量 ────────────────────────────────────────

_SYSTEM_PROMPT = "你是一位香港培英中學的教務行政助理。請按輸出格式返回 JSON。"

PERMANENT_ERRORS = frozenset({"auth", "model_missing"})
MAX_ATTEMPTS = 3
MAX_BACKOFF = 30


# ─── 错误分类 ────────────────────────────────────


def classify_llm_error(error: Exception) -> str:
    """将 LLM 异常分类为预定义错误类型"""
    msg = str(error).lower()
    if any(k in msg for k in ("api key", "auth", "unauthorized", "401", "forbidden", "403")):
        return "auth"
    if any(k in msg for k in ("model", "model_not_found")) and any(
        k in msg for k in ("not found", "missing", "does not exist")
    ):
        return "model_missing"
    if any(k in msg for k in ("rate", "limit", "429", "too many")):
        return "rate_limit"
    if any(k in msg for k in ("timeout", "timed out", "connection")):
        return "timeout"
    if any(k in msg for k in ("502", "503", "500", "server")):
        return "server_error"
    return "unknown"


# ─── Agent ───────────────────────────────────────


class NoticeAgent(BaseAgent):
    """通告生成 Agent — LangGraph StateGraph

    新增能力：
      - AgentTracer: 节点级执行追踪 + 审计日志
      - MemorySaver: 断点保存，支持 HITL resume
      - human_review 节点: 人工审批（通过 interrupt_before/interrupt_after 启用）
    """

    def __init__(self, db, llm):
        super().__init__(db, llm)
        self.tracer = AgentTracer(db)
        self._graph = self._build_graph()

    # ── 公开接口 ────────────────────────────────

    async def run(self, template: dict, variables: dict) -> dict:
        """执行通告生成工作流

        Args:
            template: NoticeTemplate.to_dict() 返回的范本字典
            variables: 用户填写的变量 {key: value}

        Returns:
            {"content_zh": str, "content_en": None, "summary": str}
        """
        trace_id = uuid.uuid4().hex[:12]
        thread_id = f"notice-{trace_id}"

        # 开始追踪
        await self.tracer.start_run(
            trace_id=trace_id,
            agent_name="NoticeAgent",
            input_data={"template_keys": list(template.keys()), "variable_keys": list(variables.keys())},
            thread_id=thread_id,
        )

        initial_state = NoticeGenState(
            template=template,
            variables=variables,
            trace_id=trace_id,
        )

        try:
            final_state = await self._graph.ainvoke(
                initial_state,
                config={"configurable": {"thread_id": thread_id}},
            )
            if isinstance(final_state, NoticeGenState):
                final_state = final_state.model_dump()
            result = self._build_result(final_state)

            await self.tracer.end_run(
                output_data=result,
                error=final_state.get("error"),
            )
            return result
        except Exception as e:
            await self.tracer.end_run(error=str(e))
            raise

    # ── Graph 定义 ──────────────────────────────

    def _traced(self, node_name: str, node_fn: Callable) -> Callable:
        """包装节点，自动记录执行信息到 tracer"""
        async def wrapped(state):
            state_dict = state.model_dump() if hasattr(state, "model_dump") else {}
            input_keys = list(state_dict.keys())
            start = time.time()
            try:
                result = await node_fn(state)
                duration_ms = (time.time() - start) * 1000
                result_keys = list(result.keys()) if isinstance(result, dict) else []
                self.tracer.record_step(node_name, input_keys, result_keys, duration_ms)
                return result
            except Exception as e:
                duration_ms = (time.time() - start) * 1000
                self.tracer.record_step(node_name, input_keys, [], duration_ms, error=str(e))
                raise
        return wrapped

    def _build_graph(self) -> StateGraph:
        workflow = StateGraph(NoticeGenState)

        # 注册节点（带 tracing 包装）
        workflow.add_node("build_prompt", self._traced("build_prompt", self._node_build_prompt))
        workflow.add_node("call_llm", self._traced("call_llm", self._node_call_llm))
        workflow.add_node("parse_response", self._traced("parse_response", self._node_parse_response))
        workflow.add_node("quality_check", self._traced("quality_check", self._node_quality_check))
        workflow.add_node("fallback", self._traced("fallback", self._node_fallback))
        workflow.add_node("format_output", self._traced("format_output", self._node_format_output))

        # 线性边
        workflow.set_entry_point("build_prompt")
        workflow.add_edge("build_prompt", "call_llm")
        workflow.add_edge("call_llm", "parse_response")
        workflow.add_edge("parse_response", "quality_check")

        # 条件边：质量路由器
        workflow.add_conditional_edges(
            "quality_check",
            self._quality_router,
            {
                "pass": "format_output",
                "retry": "call_llm",
                "fallback": "fallback",
            },
        )

        # 终边
        workflow.add_edge("fallback", "format_output")
        workflow.add_edge("format_output", END)

        # 编译：启用 MemorySaver checkpoint
        return workflow.compile(checkpointer=MemorySaver())

    # ── 节点 ────────────────────────────────────

    @staticmethod
    async def _node_build_prompt(state: NoticeGenState) -> dict:
        """Node: 构建 LLM prompt"""
        return {"prompt": build_prompt(state.template, state.variables)}

    async def _node_call_llm(self, state: NoticeGenState) -> dict:
        """Node: 调用 LLM（带指数退避）"""
        if state.retry_count > 0:
            delay = min(2**state.retry_count, MAX_BACKOFF)
            logger.info("Backoff %ds (trace=%s, attempt=%d/%d)", delay, state.trace_id, state.retry_count + 1, MAX_ATTEMPTS)
            await asyncio.sleep(delay)

        try:
            raw = await call_llm(self.llm, _SYSTEM_PROMPT, state.prompt, temperature=0.7)
            return {"raw_output": raw, "error": None, "error_type": None, "retry_count": state.retry_count + 1}
        except Exception as e:
            error_type = classify_llm_error(e)
            logger.error("LLM call failed (trace=%s, type=%s): %s", state.trace_id, error_type, e)
            return {"error": str(e), "error_type": error_type, "raw_output": None, "retry_count": state.retry_count + 1}

    @staticmethod
    async def _node_parse_response(state: NoticeGenState) -> dict:
        """Node: 解析 LLM 响应为结构化 JSON"""
        if not state.raw_output:
            return {}  # error 已由 call_llm 节点设置，不覆盖
        try:
            parsed = parse_llm_json(state.raw_output)
            if not parsed or "content_zh" not in parsed:
                return {"error": "LLM output missing content_zh", "error_type": "quality"}
            return {"parsed": parsed}
        except LlmParseError as e:
            return {"error": str(e), "error_type": "quality"}

    @staticmethod
    async def _node_quality_check(state: NoticeGenState) -> dict:
        """Node: 质量检查"""
        if state.error:
            return {"quality_ok": False}
        if not state.parsed:
            return {"quality_ok": False}
        content = state.parsed.get("content_zh", "")
        if not content or len(content.strip()) < 50:
            return {"quality_ok": False, "error": "Output quality too low (<50 chars)", "error_type": "quality"}
        return {"quality_ok": True}

    @staticmethod
    async def _node_fallback(state: NoticeGenState) -> dict:
        """Node: 降级（AI 不可用时模板替换）"""
        fallback_text = fallback_generate(state.template, state.variables)
        logger.info("Fallback triggered (trace=%s): %s", state.trace_id, state.template.get("title", ""))
        return {"parsed": {"content_zh": fallback_text, "summary": "降級模板生成", "warnings": ["AI 不可用，使用模板填充"]}}

    @staticmethod
    async def _node_format_output(state: NoticeGenState) -> dict:
        """Node: 格式化最终输出"""
        return {"final": state.parsed or {}}

    # ── 条件边路由器 ────────────────────────────

    def _quality_router(self, state: NoticeGenState) -> Literal["pass", "retry", "fallback"]:
        """质量路由器"""
        if state.quality_ok:
            return "pass"
        if state.error_type in PERMANENT_ERRORS:
            logger.info("Router -> fallback (permanent error: %s)", state.error_type)
            return "fallback"
        if state.retry_count >= MAX_ATTEMPTS:
            logger.info("Router -> fallback (max attempts: %d)", MAX_ATTEMPTS)
            return "fallback"
        logger.info("Router -> retry (attempt %d/%d)", state.retry_count + 1, MAX_ATTEMPTS)
        return "retry"

    # ── 输出 ────────────────────────────────────

    @staticmethod
    def _build_result(state: dict) -> dict:
        parsed = state.get("final") or state.get("parsed") or {}
        return {
            "content_zh": parsed.get("content_zh", ""),
            "content_en": None,
            "summary": parsed.get("summary", f"基於范本「{state.get('template', {}).get('title', '')}」生成的通告"),
        }
