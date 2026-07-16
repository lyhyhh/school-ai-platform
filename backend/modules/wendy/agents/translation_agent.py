"""翻译 Agent — LangGraph StateGraph + 可观测性

Graph:
  build_prompt ─→ call_llm ─→ parse_response ─→ [条件边]
                                                    │
                                            ┌───────┴───────┐
                                            │ pass          │ fallback
                                            ▼               ▼
                                      format_output      fallback
                                            │               │
                                            └───────┬───────┘
                                                    ▼
                                              format_output ─→ END

调用方式（由 service.py 调用）:
  agent = TranslationAgent(db=db, llm=chat_completion)
  result = await agent.run(content_zh="...")
"""

import logging
import time
import uuid
from typing import Callable, Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from modules.wendy.agents.base import BaseAgent
from modules.wendy.agents.schemas import TranslationState
from modules.wendy.agents.tools import (
    LlmParseError,
    build_translation_prompt,
    call_llm,
    parse_llm_json,
)
from modules.wendy.agents.tracer import AgentTracer

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = "You are a bilingual administrative assistant. Return JSON only."


class TranslationAgent(BaseAgent):
    """翻译 Agent — LangGraph StateGraph"""

    def __init__(self, db, llm):
        super().__init__(db, llm)
        self.tracer = AgentTracer(db)
        self._graph = self._build_graph()

    # ── 公开接口 ────────────────────────────────

    async def run(self, content_zh: str) -> dict:
        """执行翻译工作流

        Args:
            content_zh: 中文通告全文

        Returns:
            {"content_en": str}
        """
        trace_id = uuid.uuid4().hex[:12]
        thread_id = f"trans-{trace_id}"

        await self.tracer.start_run(
            trace_id=trace_id,
            agent_name="TranslationAgent",
            input_data={"content_length": len(content_zh)},
            thread_id=thread_id,
        )

        initial_state = TranslationState(
            source_text=content_zh,
            trace_id=trace_id,
        )

        try:
            final_state = await self._graph.ainvoke(
                initial_state,
                config={"configurable": {"thread_id": thread_id}},
            )
            if isinstance(final_state, TranslationState):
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
        """包装节点，自动记录执行信息"""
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
        workflow = StateGraph(TranslationState)

        workflow.add_node("build_prompt", self._traced("build_prompt", self._node_build_prompt))
        workflow.add_node("call_llm", self._traced("call_llm", self._node_call_llm))
        workflow.add_node("parse_response", self._traced("parse_response", self._node_parse_response))
        workflow.add_node("fallback", self._traced("fallback", self._node_fallback))
        workflow.add_node("format_output", self._traced("format_output", self._node_format_output))

        workflow.set_entry_point("build_prompt")
        workflow.add_edge("build_prompt", "call_llm")
        workflow.add_edge("call_llm", "parse_response")

        workflow.add_conditional_edges(
            "parse_response",
            self._result_router,
            {"pass": "format_output", "fallback": "fallback"},
        )

        workflow.add_edge("fallback", "format_output")
        workflow.add_edge("format_output", END)

        return workflow.compile(checkpointer=MemorySaver())

    # ── 节点 ────────────────────────────────────

    @staticmethod
    async def _node_build_prompt(state: TranslationState) -> dict:
        return {"prompt": build_translation_prompt(state.source_text)}

    async def _node_call_llm(self, state: TranslationState) -> dict:
        try:
            raw = await call_llm(self.llm, _SYSTEM_PROMPT, state.prompt, temperature=0.3)
            return {"raw_output": raw, "error": None, "error_type": None, "retry_count": state.retry_count + 1}
        except Exception as e:
            logger.error("Translation LLM failed (trace=%s): %s", state.trace_id, e)
            return {"error": str(e), "error_type": "unknown", "retry_count": state.retry_count + 1}

    @staticmethod
    async def _node_parse_response(state: TranslationState) -> dict:
        if not state.raw_output:
            return {}
        try:
            parsed = parse_llm_json(state.raw_output)
            if parsed and "content_en" in parsed:
                return {"translated": parsed["content_en"]}
            return {"error": "Missing content_en in translation", "error_type": "quality"}
        except LlmParseError as e:
            return {"error": str(e), "error_type": "quality"}

    @staticmethod
    async def _node_fallback(state: TranslationState) -> dict:
        fallback_text = f"[Translation unavailable] {state.source_text[:100]}..."
        logger.info("Translation fallback (trace=%s)", state.trace_id)
        return {"translated": fallback_text}

    @staticmethod
    async def _node_format_output(state: TranslationState) -> dict:
        return {"final": state.translated or ""}

    # ── 路由器 ──────────────────────────────────

    @staticmethod
    def _result_router(state: TranslationState) -> Literal["pass", "fallback"]:
        if state.translated:
            return "pass"
        return "fallback"

    # ── 输出 ────────────────────────────────────

    @staticmethod
    def _build_result(state: dict) -> dict:
        translated = state.get("final") or state.get("translated") or ""
        return {"content_en": translated}
