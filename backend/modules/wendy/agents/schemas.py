"""Agent Workflow State 定义 — Pydantic BaseModel

LangGraph StateGraph 要求 State 可以是 TypedDict 或 Pydantic BaseModel。
使用 BaseModel 获得运行时校验、序列化、LangGraph Studio 兼容性。
"""

from typing import Optional
from pydantic import BaseModel, Field


class NoticeGenState(BaseModel):
    """通告生成 Agent 的 LangGraph State

    覆盖整个工作流生命周期：
      Input:    template, variables
      Workflow: prompt, raw_output, parsed
      Quality:  error, error_type, quality_ok, retry_count
      Tracing:  trace_id
      Output:   final
    """

    # ── Input ──
    template: dict = Field(default_factory=dict)
    variables: dict = Field(default_factory=dict)

    # ── Workflow ──
    prompt: Optional[str] = None
    raw_output: Optional[str] = None
    parsed: Optional[dict] = None

    # ── Error ──
    error: Optional[str] = None
    error_type: Optional[str] = None
    """auth | model_missing | rate_limit | timeout | server_error | quality | unknown"""

    # ── Quality & Retry ──
    quality_ok: bool = True
    retry_count: int = 0

    # ── Tracing ──
    trace_id: str = ""

    # ── Output ──
    final: Optional[dict] = None


class TranslationState(BaseModel):
    """翻译 Agent 的 LangGraph State"""

    source_text: str = ""
    prompt: Optional[str] = None
    raw_output: Optional[str] = None
    translated: Optional[str] = None
    error: Optional[str] = None
    error_type: Optional[str] = None
    retry_count: int = 0
    trace_id: str = ""
    final: Optional[str] = None
